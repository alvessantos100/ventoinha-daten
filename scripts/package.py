"""Empacota exclusivamente os arquivos distribuíveis, sem dados da máquina de build."""

import gzip
import hashlib
import json
import tarfile

from manage import FILES, ROOT, AUTOSTART


def main():
    version = json.loads((ROOT / "web/package.json").read_text())["version"]
    name = f"ventoinha-daten-{version}"
    target = ROOT / "release"
    target.mkdir(exist_ok=True)
    paths = set(FILES) | {
        "README.md",
        "CONTRIBUTING.md",
        "install.sh",
        "uninstall.sh",
        "scripts/manage.py",
        "docs/uso.md",
        "docs/desenvolvimento.md",
        "docs/compatibilidade.md",
        "packaging/desktop/" + AUTOSTART,
        "docs/img/capa.svg",
        "docs/img/janela.png",
        "docs/img/maximizada.png",
        "SECURITY.md",
        "CHANGELOG.md",
        "THIRD_PARTY.md",
        "web/shadcn.LICENSE",
    }
    archive = target / (name + ".tar.gz")
    with (
        archive.open("wb") as raw,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped,
        tarfile.open(fileobj=zipped, mode="w|") as output,
    ):
        for key in sorted(paths):
            path = ROOT / key
            if not path.is_file() or path.is_symlink():
                raise FileNotFoundError(key)
            info = tarfile.TarInfo(name + "/" + key)
            info.size = path.stat().st_size
            info.mode = 0o755 if key in ("install.sh", "uninstall.sh") else 0o644
            with path.open("rb") as handle:
                output.addfile(info, handle)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (target / "SHA256SUMS").write_text(f"{digest}  {archive.name}\n")
    print(f"{archive.name}  {digest}")


if __name__ == "__main__":
    main()
