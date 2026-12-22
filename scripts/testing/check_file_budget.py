#!/usr/bin/env python3
"""
FORGE File Budget Checker

Author:
-------
Ranjoy Sen

Purpose:
--------
Audit FORGE source files and identify files exceeding the configured
maximum file-size budget.

Responsibilities:
-----------------
- Scan modified, staged, and untracked files in the Git working tree.
- Scan source files across the complete FORGE project.
- Enforce a configurable maximum file size, defaulting to 10 KB.
- Exclude generated directories, virtual environments, and backup files.
- Report oversized files in descending order of size.
- Return a non-zero exit code when files exceed the configured budget.

Usage:
------
From the FORGE repository root:

    python scripts/testing/check_file_budget.py --worktree

    python scripts/testing/check_file_budget.py --project
    python scripts/testing/check_file_budget.py --worktree --path backend
    python scripts/testing/check_file_budget.py --project --path backend
    python scripts/testing/check_file_budget.py --project --path frontend
    python scripts/testing/check_file_budget.py --project --path backend/api/app
    python scripts/testing/check_file_budget.py --worktree --path backend/api/app
    python scripts/testing/check_file_budget.py --project --limit-kb 15

The --worktree and --project options are mutually exclusive.
The default maximum file size is 10 KB (10,240 bytes).

Exit codes:
-----------
0 - All scanned files meet the configured budget.
1 - One or more files exceed the configured budget.
2 - Git or execution error.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SOURCE_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".html",
    ".css",
    ".scss",
    ".sass",
    ".less",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".xml",
    ".sql",
    ".sh",
    ".bash",
    ".ps1",
    ".bat",
    ".md",
    ".ini",
    ".cfg",
}

EXCLUDED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "coverage",
    "__pycache__",
    ".angular",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".next",
    ".turbo",
}

EXCLUDED_FILE_MARKERS = (
    ".pre_",
    ".bak",
    ".backup",
)


def find_project_root() -> Path:
    """Resolve the Git repository root."""
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=True,
    )
    return Path(result.stdout.strip()).resolve()


def is_source_file(path: Path) -> bool:
    """Check whether a path represents an eligible source file."""
    if path.suffix.lower() not in SOURCE_EXTENSIONS:
        return False

    if any(part in EXCLUDED_DIRECTORIES for part in path.parts):
        return False

    if any(marker in path.name for marker in EXCLUDED_FILE_MARKERS):
        return False

    return path.is_file()


def get_worktree_files(root: Path) -> set[Path]:
    """Collect staged, unstaged, and untracked files."""
    changed = subprocess.run(
        [
            "git",
            "diff",
            "HEAD",
            "--name-only",
            "--diff-filter=ACMRTUXB",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()

    untracked = subprocess.run(
        [
            "git",
            "ls-files",
            "--others",
            "--exclude-standard",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()

    return {root / name for name in set(changed + untracked) if name}


def get_project_files(root: Path) -> set[Path]:
    """Collect eligible source files throughout the project."""
    files: set[Path] = set()

    for directory, subdirectories, filenames in os.walk(root):
        subdirectories[:] = [
            name for name in subdirectories if name not in EXCLUDED_DIRECTORIES
        ]

        current = Path(directory)

        for filename in filenames:
            path = current / filename

            if is_source_file(path):
                files.add(path)

    return files


def audit_files(
    root: Path,
    scan_root: Path,
    files: set[Path],
    limit: int,
) -> int:
    """Report files exceeding the configured byte limit."""
    oversized = []

    for path in files:
        try:
            size = path.stat().st_size
        except OSError as error:
            print(f"WARNING: Cannot inspect {path}: {error}")
            continue

        if size > limit:
            oversized.append((size, path))

    oversized.sort(reverse=True)

    print("\n" + "=" * 82)
    print("FORGE FILE SIZE AUDIT")
    print("=" * 82)
    print(f"Project:       {root}")
    print(f"Scan path:     {scan_root.relative_to(root) or '.'}")
    print(f"Files scanned: {len(files):,}")
    print(f"Maximum size:  {limit:,} bytes ({limit / 1024:g} KB)")
    print(f"Over budget:   {len(oversized):,}")
    print("-" * 82)

    if oversized:
        print(f"{'SIZE (KB)':>12}  {'SIZE (BYTES)':>14}  FILE")
        print("-" * 82)

        for size, path in oversized:
            relative = path.relative_to(root)
            print(f"{size / 1024:>12.2f}  " f"{size:>14,}  {relative}")

        print("\nRESULT: Files exceed the configured size budget.")
        return 1

    print("RESULT: All scanned source files meet the size budget.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit FORGE source files against a file-size budget.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/testing/check_file_budget.py --worktree\n"
            "  python scripts/testing/check_file_budget.py --project\n"
            "  python scripts/testing/check_file_budget.py "
            "--project --path backend\n"
            "  python scripts/testing/check_file_budget.py "
            "--project --path frontend\n"
            "  python scripts/testing/check_file_budget.py "
            "--project --limit-kb 15"
        ),
    )

    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--worktree",
        action="store_true",
        help="Scan staged, modified, and untracked source files.",
    )
    mode.add_argument(
        "--project",
        action="store_true",
        help="Scan all eligible source files in the project.",
    )

    parser.add_argument(
        "--path",
        type=Path,
        default=Path("."),
        help="Restrict scanning to a project folder (relative or absolute path).",
    )

    parser.add_argument(
        "--limit-kb",
        type=float,
        default=10,
        help="Maximum file size in KB (default: 10).",
    )

    args = parser.parse_args()

    if args.limit_kb <= 0:
        parser.error("--limit-kb must be greater than zero.")

    try:
        root = find_project_root()

        scan_root = args.path.expanduser()
        if not scan_root.is_absolute():
            scan_root = root / scan_root
        scan_root = scan_root.resolve(strict=True)

        if not scan_root.is_dir():
            parser.error(f"--path must identify a directory: {scan_root}")

        if not scan_root.is_relative_to(root):
            parser.error("--path must be inside the FORGE project directory.")

        if args.worktree:
            files = {
                path
                for path in get_worktree_files(root)
                if path.is_relative_to(scan_root)
            }
        else:
            files = get_project_files(scan_root)

        files = {path for path in files if is_source_file(path)}

        limit = int(args.limit_kb * 1024)
        return audit_files(root, scan_root, files, limit)

    except subprocess.CalledProcessError as error:
        print(f"ERROR: Git operation failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
