#!/usr/bin/env python3
"""
FORGE File Header Checker

Author:
-------
Ranjoy Sen

Purpose:
--------
Audits FORGE source files against the project's file comment and header
standard.

Responsibilities:
-----------------
- Scan modified, staged, and untracked files in the Git working tree.
- Scan eligible source files across the complete FORGE project.
- Validate language-specific header syntax and placement.
- Validate author, purpose, and responsibility sections.
- Exclude strict data formats, generated files, and vendored dependencies.
- Return a non-zero exit code when header violations are found.

Usage:
------
    python scripts/testing/check_file_headers.py --worktree
    python scripts/testing/check_file_headers.py --project
    python scripts/testing/check_file_headers.py --worktree --path backend/api/app
    python scripts/testing/check_file_headers.py --project --path frontend/src

The --worktree and --project options are mutually exclusive.

Exit codes:
-----------
0 - All scanned files have compliant headers.
1 - One or more header violations were found.
2 - Git, configuration, or execution error.
"""

from __future__ import annotations

import argparse
import ast
import io
import os
import re
import subprocess
import sys
import tokenize
from pathlib import Path


STANDARD_RELATIVE_PATH = Path(
    "docs/standards/file-comments/file-comments.md"
)

SOURCE_EXTENSIONS = {
    ".py",
    ".sh",
    ".bash",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".html",
    ".css",
    ".scss",
    ".sass",
    ".less",
    ".md",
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
    "generated",
    "vendor",
    "vendors",
    "third_party",
    "third-party",
    "bower_components",
}

EXCLUDED_FILE_MARKERS = (
    ".pre_",
    ".bak",
    ".backup",
    ".generated.",
    ".min.",
)

SECTION_NAMES = ("Author", "Purpose", "Responsibilities")

PROHIBITED_METADATA = (
    "Created",
    "Modified",
    "Version",
    "Last Updated",
    "Reviewed By",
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


def read_expected_author(standard_path: Path) -> str:
    """Read the required author attribution from the project standard."""
    content = standard_path.read_text(encoding="utf-8")

    section = re.search(
        r"(?ms)^##\s+2\.\s+Author Attribution\s*$"
        r"(.*?)(?=^##\s|\Z)",
        content,
    )
    if not section:
        raise ValueError(
            "Cannot locate Author Attribution in the file comment standard."
        )

    author = re.search(
        r"(?m)^\*\*(.+?)\*\*\s*$",
        section.group(1),
    )
    if not author:
        raise ValueError(
            "Cannot determine the required author from the file comment standard."
        )

    return author.group(1).strip()


def is_source_file(path: Path) -> bool:
    """Check whether a file type is covered by the header standard."""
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

    return {
        root / name
        for name in set(changed + untracked)
        if name
    }


def get_project_files(root: Path) -> set[Path]:
    """Collect eligible files throughout the selected project directory."""
    files: set[Path] = set()

    for directory, subdirectories, filenames in os.walk(root):
        subdirectories[:] = [
            name
            for name in subdirectories
            if name not in EXCLUDED_DIRECTORIES
        ]

        current = Path(directory)

        for filename in filenames:
            path = current / filename
            if is_source_file(path):
                files.add(path)

    return files


def clean_block_comment(content: str) -> str:
    """Remove conventional block-comment decoration."""
    cleaned = []

    for line in content.splitlines():
        line = re.sub(r"^\s*\*\s?", "", line)
        cleaned.append(line.rstrip())

    return "\n".join(cleaned).strip()


def extract_python_header(source: str) -> tuple[str | None, str | None]:
    """Extract the first Python module docstring."""
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)

        for token in tokens:
            if token.type in {
                tokenize.COMMENT,
                tokenize.NL,
                tokenize.NEWLINE,
                tokenize.INDENT,
                tokenize.DEDENT,
            }:
                continue

            if token.type == tokenize.ENDMARKER:
                break

            if token.type != tokenize.STRING:
                return None, "Python module docstring is missing or not first."

            try:
                value = ast.literal_eval(token.string)
            except (ValueError, SyntaxError):
                return None, "Python module docstring is invalid."

            if not isinstance(value, str):
                return None, "Python header must be a string module docstring."

            return value, None

    except (tokenize.TokenError, IndentationError) as error:
        return None, f"Cannot inspect Python module docstring: {error}"

    return None, "Python module docstring is missing."


def extract_comment_block(
    source: str,
    start: str,
    end: str,
    prefix_length: int,
) -> tuple[str | None, str | None]:
    """Extract a leading block comment."""
    content = source.lstrip("\ufeff \t\r\n")

    if not content.startswith(start):
        return None, f"Expected a leading {start} comment."

    closing = content.find(end, prefix_length)
    if closing < 0:
        return None, f"Header comment is missing its closing {end}."

    return content[prefix_length:closing].strip(), None


def extract_shell_header(source: str) -> tuple[str | None, str | None]:
    """Extract shell comments immediately after the shebang."""
    lines = source.splitlines()

    if not lines or not lines[0].startswith("#!"):
        return None, "Shell script must begin with a shebang."

    if len(lines) < 2 or not lines[1].startswith("#"):
        return None, "Shell header must immediately follow the shebang."

    header_lines = []

    for line in lines[1:]:
        if not line.startswith("#"):
            break

        header_lines.append(line[1:].removeprefix(" "))

    return "\n".join(header_lines).strip(), None


def extract_header(path: Path, source: str) -> tuple[str | None, str | None]:
    """Extract a header using the syntax required by the file extension."""
    extension = path.suffix.lower()

    if extension == ".py":
        return extract_python_header(source)

    if extension in {".sh", ".bash"}:
        return extract_shell_header(source)

    if extension in {".ts", ".tsx", ".js", ".jsx"}:
        content, error = extract_comment_block(source, "/**", "*/", 3)
        return (
            clean_block_comment(content) if content is not None else None,
            error,
        )

    if extension in {".css", ".scss", ".sass", ".less"}:
        content, error = extract_comment_block(source, "/*", "*/", 2)
        return (
            clean_block_comment(content) if content is not None else None,
            error,
        )

    if extension in {".html", ".md"}:
        return extract_comment_block(source, "<!--", "-->", 4)

    return None, f"Unsupported file type: {extension}"


def validate_header(header: str, expected_author: str) -> list[str]:
    """Validate required sections and their content."""
    issues: list[str] = []
    lines = header.splitlines()

    if not any(line.strip() for line in lines):
        return ["Header is empty."]

    title = next(
        (line.strip() for line in lines if line.strip()),
        "",
    )

    if not title or (
        title.startswith("<") and title.endswith(">")
    ):
        issues.append("File or module title is missing or is a placeholder.")

    positions: dict[str, int] = {}

    for section in SECTION_NAMES:
        matches = [
            index
            for index, line in enumerate(lines)
            if line.strip().lower() == f"{section.lower()}:"
        ]

        if not matches:
            issues.append(f"Missing {section} section.")
            continue

        if len(matches) > 1:
            issues.append(f"Duplicate {section} section.")
            continue

        index = matches[0]
        positions[section] = index

        if index + 1 >= len(lines) or not re.fullmatch(
            r"-{3,}",
            lines[index + 1].strip(),
        ):
            issues.append(
                f"{section} section must have a dashed underline."
            )

    def section_content(name: str) -> list[str]:
        if name not in positions:
            return []

        start = positions[name] + 2
        later = [
            position
            for section, position in positions.items()
            if position > positions[name]
        ]
        end = min(later) if later else len(lines)

        return lines[start:end]

    author_lines = [
        line.strip()
        for line in section_content("Author")
        if line.strip()
    ]

    has_attribution_notice = bool(
        re.search(r"\b(copyright|SPDX-License-Identifier|licensed under)\b",
                  header, re.IGNORECASE)
    )

    if not author_lines:
        issues.append("Author attribution is empty.")
    elif (
        author_lines[0] != expected_author
        and not has_attribution_notice
    ):
        issues.append(
            f"Expected author '{expected_author}', found '{author_lines[0]}'."
        )

    purpose_lines = [
        line.strip()
        for line in section_content("Purpose")
        if line.strip()
    ]

    if not purpose_lines:
        issues.append("Purpose description is empty.")
    elif any(
        line.startswith("<") and line.endswith(">")
        for line in purpose_lines
    ):
        issues.append("Purpose contains placeholder text.")

    responsibility_lines = section_content("Responsibilities")
    bullets = [
        line.strip()[2:].strip()
        for line in responsibility_lines
        if re.match(r"^\s*-\s+\S", line)
    ]

    if not 3 <= len(bullets) <= 6:
        issues.append(
            f"Responsibilities must contain 3 to 6 bullets; found {len(bullets)}."
        )

    if any(
        bullet.startswith("<") and bullet.endswith(">")
        for bullet in bullets
    ):
        issues.append("Responsibilities contain placeholder text.")

    for field in PROHIBITED_METADATA:
        if re.search(
            rf"(?im)^\s*{re.escape(field)}\s*:",
            header,
        ):
            issues.append(f"Prohibited metadata field: {field}.")

    if r"\n" in header:
        issues.append("Header contains literal escaped newline sequences.")

    return issues


def audit_files(
    root: Path,
    scan_root: Path,
    files: set[Path],
    standard_path: Path,
    expected_author: str,
) -> int:
    """Report files that do not comply with the header standard."""
    violations: list[tuple[Path, list[str]]] = []
    compliant = 0
    checked = 0

    for path in sorted(files):
        resolved = path.resolve()

        # The standard is the policy document used by this checker.
        if resolved == standard_path.resolve():
            continue

        if not is_source_file(path):
            continue

        checked += 1

        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            violations.append(
                (path, [f"Cannot read file: {error}"])
            )
            continue

        header, extraction_error = extract_header(path, source)

        if extraction_error:
            violations.append((path, [extraction_error]))
            continue

        assert header is not None
        issues = validate_header(header, expected_author)

        if issues:
            violations.append((path, issues))
        else:
            compliant += 1

    print("\n" + "=" * 82)
    print("FORGE FILE HEADER AUDIT")
    print("=" * 82)
    print(f"Project:       {root}")
    print(f"Scan path:     {scan_root.relative_to(root) or '.'}")
    print(f"Files scanned: {checked:,}")
    print(f"Compliant:     {compliant:,}")
    print(f"Violations:    {len(violations):,}")
    print("-" * 82)

    if violations:
        for path, issues in violations:
            print(f"\n{path.relative_to(root)}")

            for issue in issues:
                print(f"  - {issue}")

        print("\nRESULT: Files do not meet the header standard.")
        return 1

    print("RESULT: All scanned files meet the header standard.")
    return 0


def main() -> int:
    """Parse arguments and execute the header audit."""
    parser = argparse.ArgumentParser(
        description="Audit FORGE source files against the file header standard.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/testing/check_file_headers.py --worktree\n"
            "  python scripts/testing/check_file_headers.py --project\n"
            "  python scripts/testing/check_file_headers.py "
            "--worktree --path backend/api/app\n"
            "  python scripts/testing/check_file_headers.py "
            "--project --path frontend/src"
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
        help="Restrict scanning to a project folder.",
    )
    parser.add_argument(
        "--standard",
        type=Path,
        default=STANDARD_RELATIVE_PATH,
        help="Path to the file comment standard.",
    )

    args = parser.parse_args()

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

        standard_path = args.standard.expanduser()
        if not standard_path.is_absolute():
            standard_path = root / standard_path

        standard_path = standard_path.resolve(strict=True)

        if not standard_path.is_file():
            parser.error(
                f"File comment standard not found: {standard_path}"
            )

        expected_author = read_expected_author(standard_path)

        if args.worktree:
            files = {
                path
                for path in get_worktree_files(root)
                if path.is_relative_to(scan_root)
            }
        else:
            files = get_project_files(scan_root)

        files = {
            path
            for path in files
            if is_source_file(path)
        }

        return audit_files(
            root,
            scan_root,
            files,
            standard_path,
            expected_author,
        )

    except subprocess.CalledProcessError as error:
        print(f"ERROR: Git operation failed: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
