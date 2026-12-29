import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "finasu_susfs_fuse_dirent_compat.py"
DECLARATION = (
    "extern bool susfs_is_fuse_dirent_sus_path(struct super_block *sb, u64 ino);\n"
)


class FinaSUSUSFSCompatTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path_hide = self.root / "path_hide.c"
        self.susfs_source = self.root / "susfs.c"
        self.susfs_header = self.root / "susfs.h"
        self.susfs_source.write_text("", encoding="utf-8")
        self.susfs_header.write_text("", encoding="utf-8")

    def run_patch(self):
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                str(self.path_hide),
                str(self.susfs_source),
                str(self.susfs_header),
            ],
            capture_output=True,
            text=True,
        )

    def test_missing_symbol_gets_static_fallback(self):
        self.path_hide.write_text(DECLARATION, encoding="utf-8")
        result = self.run_patch()
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.path_hide.read_text(encoding="utf-8")
        self.assertIn("static bool susfs_is_fuse_dirent_sus_path", text)
        self.assertIn("\treturn false;", text)

    def test_existing_susfs_export_is_not_replaced(self):
        self.path_hide.write_text(DECLARATION, encoding="utf-8")
        self.susfs_source.write_text(
            "bool susfs_is_fuse_dirent_sus_path(struct super_block *sb, u64 ino) {}\n",
            encoding="utf-8",
        )
        result = self.run_patch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.path_hide.read_text(encoding="utf-8"), DECLARATION)

    def test_patch_is_idempotent(self):
        self.path_hide.write_text(DECLARATION, encoding="utf-8")
        first = self.run_patch()
        second = self.run_patch()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        text = self.path_hide.read_text(encoding="utf-8")
        self.assertEqual(text.count("susfs_is_fuse_dirent_sus_path"), 1)

    def test_duplicate_layout_fails_loudly(self):
        self.path_hide.write_text(DECLARATION + DECLARATION, encoding="utf-8")
        result = self.run_patch()
        self.assertEqual(result.returncode, 1)
        self.assertIn("declaration count=2", result.stderr)


if __name__ == "__main__":
    unittest.main()
