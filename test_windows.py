"""Platform-independent tests plus native NTFS checks when run on Windows."""
import hashlib
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import deploy
import windows_launcher as launcher


class WindowsLauncherTests(unittest.TestCase):
    def test_hash_locked_gpu_and_preview_packages(self):
        text = launcher.LOCK.read_text(encoding="utf8")
        before, after = text.split(launcher.GPU_MARKER)
        self.assertIn("aiohttp==", before)
        self.assertNotIn("torch==", before)
        self.assertIn("torch==2.11.0+cu128", after)
        for row in text.splitlines():
            if row and not row.startswith("#"):
                self.assertRegex(row, r"^[a-z0-9-]+==[^ ]+( --hash=sha256:[a-f0-9]{64})+$")
        args = launcher.dependency_args("uv", "py", "test.txt", gpu=True, dry=True)
        self.assertIn("--require-hashes", args)
        self.assertIn("--dry-run", args)
        self.assertIn("cu128", args)

    def test_hard_link_and_repeated_launch(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(deploy, "WINDOWS", True):
            root = Path(folder) / "本地 模型"
            root.mkdir()
            src = root / "weights.dat"
            dst = root / "linked" / "model.safetensors"
            src.write_bytes(b"fixture")
            deploy.link(src, dst)
            deploy.link(src, dst)
            self.assertTrue(os.path.samefile(src, dst))
            self.assertFalse(dst.is_symlink())
            other = root / "other"
            other.write_bytes(b"other")
            with self.assertRaises(ValueError):
                deploy.link(other, dst)
            self.assertEqual(dst.read_bytes(), b"fixture")

    def test_other_volume_never_copies(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(deploy, "WINDOWS", True):
            root = Path(folder)
            src = root / "source"
            src.write_bytes(b"x")
            with patch("os.link", side_effect=OSError("volume")), patch.object(
                    Path, "symlink_to", side_effect=PermissionError("denied")):
                with self.assertRaisesRegex(ValueError, "NTFS"):
                    deploy.link(src, root / "target")
            self.assertFalse((root / "target").exists())

    def test_public_scan_skipped_on_windows(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(deploy, "WINDOWS", True):
            root = Path(folder)
            src = root / "public"
            src.write_bytes(b"x")
            item = dict(name="example", folder="vae", public=str(src), size=1)
            self.assertIsNone(deploy.locate(item, root, {}))
            self.assertEqual(deploy.locate(item, root, {"example": str(src)}), src)

    def test_archive_integrity_and_update_safety(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            zpath, dst = root / "up.zip", root / "node"
            with zipfile.ZipFile(zpath, "w") as z:
                z.comment = b"revision"
                z.writestr("project/root.py", b"example")
            expected = hashlib.sha256(b"root.py\0" + hashlib.sha256(b"example").digest()).hexdigest()
            with self.assertRaises(ValueError):
                launcher.unpack(zpath, dst, "revision", "bad hash")
            self.assertFalse(dst.exists())
            launcher.unpack(zpath, dst, "revision", expected)
            self.assertEqual((dst / "root.py").read_bytes(), b"example")
            launcher.install_source("x", "revision", expected, dst, "root.py")
            with self.assertRaises(ValueError):
                launcher.install_source("x", "different", expected, dst, "root.py")

    def test_reject_unexpected_archive_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with zipfile.ZipFile(root / "bad.zip", "w") as z:
                z.comment = b"r"
                z.writestr("parent/../outside", b"x")
            with self.assertRaisesRegex(ValueError, "Unsafe"):
                launcher.unpack(root / "bad.zip", root / "staged", "r", "")
            self.assertFalse((root / "outside").exists())

    def test_windows_card_checks(self):
        ok = ["0", "NVIDIA GeForce RTX 4090", "24564", "595.12", "8.9"]
        self.assertEqual(launcher.inspect_card(ok)[2], 24564)
        for field, value in [(2, "8192"), (3, "570.11"), (4, "9.0")]:
            bad = ok.copy()
            bad[field] = value
            with self.assertRaises(ValueError):
                launcher.inspect_card(bad)

    def test_confirmation(self):
        for reply in ("", "Y", "no", "download"):
            self.assertFalse(launcher.confirm("mix", 400, lambda q: reply))
        self.assertTrue(launcher.confirm("mix", 400, lambda q: "DOWNLOAD"))

    def test_unattended_gpu_install_never_downloads_models(self):
        # Test preflight with an injected machine and incomplete model set.
        with tempfile.TemporaryDirectory() as td:
            fake = Path(td)
            with patch.object(launcher, "DATA", fake), patch.object(launcher, "STACK", fake), \
                    patch.object(launcher, "hardware"), patch.object(launcher, "check_ports"), \
                    patch.object(launcher, "space_check"), patch.object(launcher, "confirm", return_value=False), \
                    patch.object(launcher, "install_source") as checkout, \
                    patch.object(launcher.deploy, "plan", return_value=("mix", {"mix":None})), \
                    patch.object(launcher.deploy, "prepare") as prepare, \
                    patch.dict(os.environ, {"MAGI_LANG":"en"}):
                launcher.launch_gpu("auto", False, False, False)
            checkout.assert_not_called()
            prepare.assert_not_called()

    def test_bootstrap_portability(self):
        bat = (deploy.BASE / "Start-Windows.bat").read_text(encoding="ascii")
        self.assertIn("DisableDelayedExpansion", bat)
        self.assertEqual(len(re.findall(r'UV_(?:WHEEL|BINARY)_HASH=[0-9a-f]{64}',bat)),2)
        self.assertNotIn("ExecutionPolicy",bat)
        self.assertNotIn("setx ",bat.lower())
        self.assertIn("--preview", (deploy.BASE / "Preview-Windows.bat").read_text("ascii"))


if __name__ == "__main__":
    unittest.main()
