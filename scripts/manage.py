"""Instalação de primeira execução. Não sobrescreve uma instalação existente."""

from pathlib import Path
import os
import shutil
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
UNIT = "daten-ventoinha.service"
SLEEP = "daten-ventoinha-sono.service"
CTL = "/usr/bin/systemctl"
STATE = Path("/var/lib/daten-ventoinha")
AUTOSTART = "ventoinha-daten-painel.desktop"
CONTROLLER = "/usr/local/sbin/daten-ventoinha"
ASSETS = "/usr/local/share/ventoinha-daten"
FILES = {
    "src/app.py": "/usr/local/bin/ventoinha-daten",
    "src/controller.py": CONTROLLER,
    "packaging/desktop/ventoinha-daten.desktop": "/usr/local/share/applications/ventoinha-daten.desktop",
    "packaging/desktop/ventoinha-daten.svg": ASSETS + "/ventoinha-daten.svg",
    "dist/painel.html": ASSETS + "/painel.html",
    "dist/LICENCAS.txt": ASSETS + "/LICENCAS.txt",
    "LICENSE": ASSETS + "/LICENSE",
    **{
        "packaging/systemd/" + unit: "/etc/systemd/system/" + unit
        for unit in (UNIT, SLEEP)
    },
}


def run(*cmd):
    subprocess.run(cmd, check=True, timeout=40)


def check():
    # Lê apenas os identificadores de modelo e a versão do firmware.
    run("/usr/bin/python3", "-I", ROOT / "src/controller.py", "compatibilidade")
    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("WebKit2", "4.1")
    gi.require_version("AyatanaAppIndicator3", "0.1")
    for name in (CTL, "/usr/bin/pkexec", "/usr/bin/journalctl"):
        if not os.access(name, os.X_OK):
            raise RuntimeError(f"Dependência ausente: {name}")
    print(
        "Dependências encontradas. O acesso ACPI só é verificado com privilégio de administrador."
    )


def check_dir(folder):
    for p in (folder, *folder.parents):
        if os.path.lexists(p):
            info = p.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid or info.st_mode & 0o022:
                raise RuntimeError(
                    f"Diretório de sistema com permissões incompatíveis: {p}"
                )


def verify_sources():
    for key in FILES:
        src = ROOT / key
        if src.is_symlink() or not src.is_file():
            raise RuntimeError(f"Arquivo ausente ou inválido: {key}")


def copy_files(base):
    verify_sources()
    for dest in FILES.values():
        path = base / dest.lstrip("/")
        if base == Path("/"):
            check_dir(path.parent)
        if os.path.lexists(path):
            raise RuntimeError(
                f"Já existe uma instalação ou arquivo em {path}. Nada foi sobrescrito."
            )
    written = []
    try:
        for key, dest in FILES.items():
            path = base / dest.lstrip("/")
            path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            with path.open("xb") as out:
                written.append(path)
                with (ROOT / key).open("rb") as src:
                    shutil.copyfileobj(src, out)
                os.fchmod(out.fileno(), 0o755 if key.startswith("src/") else 0o644)
    except Exception:
        for path in reversed(written):
            path.unlink(missing_ok=True)
        raise
    return written


def install():
    os.umask(0o022)
    check_dir(STATE.parent)
    if os.path.lexists(STATE):
        raise RuntimeError(
            f"Há preferências em {STATE}. Verifique a instalação anterior."
        )
    written = copy_files(Path("/"))
    enabled = False
    try:
        run(CONTROLLER, "status")
        run(
            "/usr/bin/systemd-analyze",
            "verify",
            FILES["packaging/systemd/" + UNIT],
            FILES["packaging/systemd/" + SLEEP],
        )
        enabled = True
        run(CTL, "enable", "--now", UNIT)
        run(CTL, "is-active", UNIT)
        run(CTL, "is-enabled", SLEEP)
        if (STATE / "perfil").read_text().strip() not in ("forte", "silencioso"):
            raise RuntimeError("Não foi possível confirmar o perfil inicial.")
        (STATE / "instalado").write_text("ventoinha-daten-v1\n")
    except Exception:
        if enabled:
            subprocess.run([CTL, "disable", "--now", UNIT, SLEEP], timeout=40)
        for path in reversed(written):
            path.unlink(missing_ok=True)
        cleanup_state()
        run(CTL, "daemon-reload")
        raise


def cleanup_state():
    for name in ("perfil", "instalado"):
        (STATE / name).unlink(missing_ok=True)
    if STATE.is_dir() and not any(STATE.iterdir()):
        STATE.rmdir()


def uninstall():
    check_dir(STATE)
    marker = STATE / "instalado"
    if not marker.is_file() or marker.read_text() != "ventoinha-daten-v1\n":
        raise RuntimeError("Não encontrei uma instalação criada por este instalador.")
    for dest in FILES.values():
        check_dir(Path(dest).parent)
    run(CTL, "disable", "--now", UNIT, SLEEP)
    for dest in FILES.values():
        Path(dest).unlink(missing_ok=True)
    cleanup_state()
    if Path(ASSETS).is_dir() and not any(Path(ASSETS).iterdir()):
        Path(ASSETS).rmdir()
    run(CTL, "daemon-reload")


def login(enable):
    path = (
        Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
        / "autostart"
        / AUTOSTART
    )
    if enable:
        path.parent.mkdir(exist_ok=True, parents=True)
        if not os.path.lexists(path):
            with path.open("xb") as out:
                out.write((ROOT / "packaging/desktop" / AUTOSTART).read_bytes())
    elif (
        path.is_file()
        and not path.is_symlink()
        and "Exec=/usr/local/bin/ventoinha-daten --bandeja\n" in path.read_text()
    ):
        path.unlink()


def main(action):
    admin = action in ("install", "uninstall")
    if admin != (os.geteuid() == 0):
        raise RuntimeError(
            "Use ./install.sh ou ./uninstall.sh na sua sessão de usuário."
        )
    if action == "check":
        check()
    elif action == "install":
        install()
    elif action == "uninstall":
        uninstall()
    elif action in ("autostart", "remove-autostart"):
        login(action == "autostart")
    else:
        raise RuntimeError("Ação desconhecida.")


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) == 2 else "check")
    except (
        RuntimeError,
        ValueError,
        ImportError,
        subprocess.SubprocessError,
        OSError,
    ) as err:
        sys.exit(str(err))
