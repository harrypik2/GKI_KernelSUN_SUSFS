#!/usr/bin/env python3
"""Add the FinaSU fallback for an upstream SUSFS symbol mismatch."""

from pathlib import Path
import sys


DECLARATION = (
    "extern bool susfs_is_fuse_dirent_sus_path(struct super_block *sb, u64 ino);\n"
)
FALLBACK = (
    "/* Local fallback: uncached FUSE dirents have no inode, so there is no\n"
    " * SUSFS inode state to inspect. Treat the dirent as not hidden. */\n"
    "static bool susfs_is_fuse_dirent_sus_path(struct super_block *sb, u64 ino)\n"
    "{\n"
    "\t(void)sb;\n"
    "\t(void)ino;\n"
    "\treturn false;\n"
    "}\n"
)


def symbol_is_present(paths):
    return any(path.is_file() and "susfs_is_fuse_dirent_sus_path" in path.read_text(
        encoding="utf-8", errors="replace"
    ) for path in paths)


def main():
    if len(sys.argv) != 4:
        raise SystemExit(
            "usage: finasu_susfs_fuse_dirent_compat.py "
            "PATH_HIDE SUSFS_SOURCE SUSFS_HEADER"
        )

    path_hide = Path(sys.argv[1])
    susfs_source = Path(sys.argv[2])
    susfs_header = Path(sys.argv[3])

    if not path_hide.is_file():
        print("FinaSU path_hide.c not found; no compatibility patch needed")
        return

    text = path_hide.read_text(encoding="utf-8")
    if "static bool susfs_is_fuse_dirent_sus_path(" in text:
        print("FinaSU FUSE dirent fallback already present")
        return

    if symbol_is_present((susfs_source, susfs_header)):
        print("SUSFS exports susfs_is_fuse_dirent_sus_path; no fallback needed")
        return

    count = text.count(DECLARATION)
    if count == 0:
        print("FinaSU path_hide.c has no matching FUSE dirent declaration")
        return
    if count != 1:
        raise SystemExit(
            f"unexpected FinaSU path_hide.c layout: declaration count={count}"
        )

    path_hide.write_text(text.replace(DECLARATION, FALLBACK, 1), encoding="utf-8")
    print("Added FinaSU local static fallback for susfs_is_fuse_dirent_sus_path")


if __name__ == "__main__":
    main()
