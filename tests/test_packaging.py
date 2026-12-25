"""O sistema de arquivos temporário substitui todas as pastas do sistema."""

from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch
from scripts import manage


class PackagingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.enterContext(
            patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.base / "user")})
        )

    def test_autostart_only_touches_the_application(self):
        manage.login(True)
        file = self.base / "user/autostart" / manage.AUTOSTART
        self.assertIn("--bandeja", file.read_text())
        manage.login(False)
        self.assertFalse(file.exists())
        file.write_text("Entrada de outro aplicativo")
        manage.login(True)
        manage.login(False)
        self.assertEqual(file.read_text(), "Entrada de outro aplicativo")

    def test_install_and_uninstall(self):
        state = self.base / "var/lib/daten-ventoinha"
        targets = {k: str(self.base / v.lstrip("/")) for k, v in manage.FILES.items()}
        assets = self.base / manage.ASSETS.lstrip("/")

        def simulate(*args):
            if args[:2] == (manage.CTL, "enable"):
                state.mkdir(parents=True)
                (state / "perfil").write_text("forte\n")

        with (
            patch.object(manage, "FILES", targets),
            patch.object(manage, "STATE", state),
            patch.object(manage, "ASSETS", str(assets)),
            patch.object(manage, "check_dir"),
            patch.object(manage, "run", side_effect=simulate),
            patch.object(manage.os, "umask"),
            patch.object(manage.subprocess, "run"),
        ):
            manage.install()
            for source, target in targets.items():
                self.assertEqual(
                    Path(target).read_bytes(), (manage.ROOT / source).read_bytes()
                )
            self.assertEqual(
                Path(targets["src/controller.py"]).stat().st_mode & 0o777, 0o755
            )
            with self.assertRaises(RuntimeError):
                manage.install()
            manage.uninstall()
            self.assertFalse(any(Path(t).exists() for t in targets.values()))
            self.assertFalse(state.exists())

    def test_unknown_file_is_not_overwritten(self):
        dest = self.base / manage.CONTROLLER.lstrip("/")
        dest.parent.mkdir(parents=True)
        dest.write_text("preservar")
        with self.assertRaises(RuntimeError):
            manage.copy_files(self.base)
        self.assertEqual(dest.read_text(), "preservar")
        self.assertFalse((self.base / "usr/local/bin/ventoinha-daten").exists())
