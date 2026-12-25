#!/usr/bin/python3 -I
"""Perfil térmico do DCM3A-4. Só usa os dois estados medidos com Fn+F5 nesta placa."""

import hashlib
import os
from pathlib import Path
import re
import select
import sys
import time
from contextlib import contextmanager

STRONG, QUIET = 0x20, 0xA0
MODES = {STRONG: "Forte (básico)", QUIET: "Silencioso"}
TARGETS = {"forte": STRONG, "silencioso": QUIET}
HARDWARE = {
    "sys_vendor": "Daten Tecnologia Ltda",
    "product_name": "DCM3A-4",
    "board_name": "DAA4",
    "bios_version": "N.1.00DAT07",
    "ec_firmware_release": "1.0",
}
# Trecho AML com os métodos MMRW, ECRR e ECRW desta BIOS.
METHODS_SHA = "6dbfd314446216775c5ea57ae07a93c69abe8c1ee3055bd5951724a83812c794"
DBG = "/sys/kernel/debug/acpi/acpidbg"
READS = {0x43E, 0x464, 0x465, 0x740, 0x741, 0x751}
WRITES = {
    STRONG: b"evaluate \\_SB.INOU.ECRW 0x0751 0x20\n",
    QUIET: b"evaluate \\_SB.INOU.ECRW 0x0751 0xA0\n",
}


def require(condition, msg):
    if not condition:
        raise RuntimeError(msg)


def check_model():
    for key, value in HARDWARE.items():
        require(
            Path("/sys/class/dmi/id", key).read_text().strip() == value,
            "Placa, BIOS ou controlador diferente do validado. Operação cancelada.",
        )


def check_machine():
    check_model()
    aml = Path("/sys/firmware/acpi/tables/DSDT").read_bytes()
    start = aml.find(b"MMRW")
    require(
        start > 0
        and hashlib.sha256(aml[start : start + 301]).hexdigest() == METHODS_SHA,
        "Os métodos ACPI da BIOS mudaram. Controle bloqueado.",
    )
    device = Path("/sys/bus/acpi/devices/INOU0000:00/path")
    require(device.read_text().strip() == r"\_SB_.INOU", "Interface ACPI incompatível.")
    require(
        not Path("/sys/devices/platform/INOU0000:00/driver").exists()
        and not any(
            Path("/sys/module", n).exists()
            for n in ("tuxedo_io", "uniwill_wmi", "uniwill_laptop", "tuxedo_keyboard")
        ),
        "Já há um driver para o controlador do notebook. Operação cancelada.",
    )


class Board:
    def __init__(self, fd):
        self.fd = fd

    def response(self):
        deadline = time.monotonic() + 2.0
        data = bytearray()
        while not data.endswith(b"\n- "):
            left = deadline - time.monotonic()
            require(
                left > 0 and select.select([self.fd], [], [], max(0, left))[0],
                "Sem resposta do ACPI.",
            )
            part = os.read(self.fd, 4096)
            require(part and len(data) < 8192, "Resposta ACPI inesperada.")
            data.extend(part)
        return bytes(data)

    def transact(self, command):
        time.sleep(0.02)
        require(os.write(self.fd, command) == len(command), "Comando ACPI incompleto.")
        reply = self.response()
        require(
            b"failed" not in reply and b"AE_" not in reply, "O ACPI recusou a operação."
        )
        return reply

    def read(self, addr):
        require(addr in READS, "Leitura fora da lista permitida.")
        reply = self.transact(b"evaluate \\_SB.INOU.ECRR 0x%04X\n" % addr)
        matches = re.findall(rb"\[Integer\]\s*=\s*([0-9a-fA-F]+)\s*\n", reply)
        require(
            b"Evaluation of \\_SB.INOU.ECRR returned object" in reply
            and len(matches) == 1,
            "Não foi possível confirmar a leitura ACPI.",
        )
        value = int(matches[0], 16)
        require(0 <= value <= 255, "Valor ACPI fora do intervalo.")
        return value

    def profile(self):
        val = self.read(0x751)
        require(val in MODES, "Perfil desconhecido. Nenhum novo comando será enviado.")
        return val

    def sample(self):
        require(self.read(0x740) == 9, "Controlador diferente do esperado.")
        mode = self.profile()
        temp = self.read(0x43E)
        require(1 <= temp <= 110, "Leitura de temperatura inválida.")
        for _ in range(3):
            hi = self.read(0x464)
            lo = self.read(0x465)
            if self.read(0x464) == hi:
                break
        else:
            raise RuntimeError("Rotação instável. Tente novamente.")
        rpm = 256 * hi + lo
        require(rpm <= 12000, "Leitura de rotação inválida.")
        require(
            self.profile() == mode, "Perfil mudou durante a leitura. Tente novamente."
        )
        return mode, temp, rpm

    def change(self, target):
        require(target in WRITES, "Modo inválido.")
        mode, temp, rpm = self.sample()
        if mode == target:
            return mode, temp, rpm
        require(self.read(0x741) == 0, "Outro programa está controlando a placa.")
        require(self.profile() == mode, "O perfil mudou durante a operação.")
        reply = self.transact(WRITES[target])
        require(
            b"No object was returned from evaluation of \\_SB.INOU.ECRW" in reply
            or b"Evaluation of \\_SB.INOU.ECRW returned object" in reply,
            "Sem confirmação da operação. Consulte o perfil antes de tentar de novo.",
        )
        time.sleep(0.4)
        require(
            self.profile() == target, "O firmware não confirmou o perfil solicitado."
        )
        return self.sample()


@contextmanager
def connect():
    check_machine()
    fd = os.open(DBG, os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        board = Board(fd)
        board.response()
        yield board
    finally:
        try:
            os.write(fd, b"quit\n")
            time.sleep(0.08)
        except OSError:
            pass
        os.close(fd)


def display(sample):
    mode, temp, rpm = sample
    print(f"{MODES[mode]} | {temp} °C | {rpm} RPM", flush=True)


# A preferência não contém nenhum comando. Só aceitamos os dois nomes medidos.
STATE = Path("/var/lib/daten-ventoinha/perfil")


def save(mode):
    require(mode in MODES, "Modo desconhecido.")
    name = next(k for k, v in TARGETS.items() if v == mode) + "\n"
    if STATE.exists() and STATE.read_bytes() == name.encode("ascii"):
        return
    import tempfile

    with tempfile.NamedTemporaryFile(dir=STATE.parent, delete=False) as tmp:
        tmp.write(name.encode("ascii"))
        tmp.flush()
        os.fchmod(tmp.fileno(), 0o644)
        os.fsync(tmp.fileno())
    try:
        os.replace(tmp.name, STATE)
        directory = os.open(STATE.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def chosen():
    if not STATE.exists():
        return None
    name = STATE.read_bytes().strip()
    require(
        name in (b"forte", b"silencioso"),
        "Preferência inválida. Escolha um perfil pelo aplicativo.",
    )
    return TARGETS[name.decode("ascii")]


def main(action):
    if action == "compatibilidade":
        check_model()
        print(
            "Modelo, placa, BIOS e versão do controlador correspondem ao DCM3A-4 de referência."
        )
        return
    require(
        action in ("status", "memorizar", "restaurar") or action in TARGETS,
        "Use status, forte, silencioso, memorizar ou restaurar.",
    )
    with connect() as board:
        target = chosen() if action == "restaurar" else TARGETS.get(action)
        reading = board.sample() if target is None else board.change(target)
        if target is not None:
            require(reading[0] == target, "O perfil mudou durante a operação.")
        if action != "status":
            save(reading[0])
        display(reading)


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) == 2 else "status")
    except (OSError, RuntimeError) as error:
        print(f"Ventoinha Daten — {error}", file=sys.stderr)
        sys.exit(1)
