from __future__ import annotations

from pathlib import Path
import hashlib
from collections.abc import Iterable


DEFAULT_EXCLUDED_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".turbo",
    "__pycache__",
}

DEFAULT_EXCLUDED_FILES = {
    ".DS_Store",
}


def sha256_file(path: Path) -> str:
    """
    Hash one file using SHA-256.
    """

    path = path.resolve()

    if not path.is_file():
        raise FileNotFoundError(f"Cannot hash missing file: {path}")

    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def iter_files_deterministically(
    root: Path,
    excluded_dirs: set[str] | None = None,
    excluded_files: set[str] | None = None,
) -> Iterable[Path]:
    """
    Yield files under root in deterministic order.

    Deterministic ordering matters because later we want hashes to be stable
    across machines and across TEE runs.
    """

    root = root.resolve()
    excluded_dirs = excluded_dirs or DEFAULT_EXCLUDED_DIRS
    excluded_files = excluded_files or DEFAULT_EXCLUDED_FILES

    if not root.exists():
        raise FileNotFoundError(f"Path does not exist: {root}")

    if root.is_file():
        yield root
        return

    all_files: list[Path] = []

    for path in root.rglob("*"):
        if path.is_dir():
            continue

        relative_parts = path.relative_to(root).parts

        if any(part in excluded_dirs for part in relative_parts):
            continue

        if path.name in excluded_files:
            continue

        all_files.append(path)

    yield from sorted(all_files, key=lambda item: item.relative_to(root).as_posix())


def sha256_tree(
    root: Path,
    excluded_dirs: set[str] | None = None,
    excluded_files: set[str] | None = None,
) -> str:
    """
    Hash a directory tree.

    The hash includes:
    - each relative file path
    - each file content hash

    Including the relative path prevents two different tree shapes with the
    same file contents from producing the same tree hash.
    """

    root = root.resolve()
    digest = hashlib.sha256()

    for file_path in iter_files_deterministically(
        root=root,
        excluded_dirs=excluded_dirs,
        excluded_files=excluded_files,
    ):
        relative_path = file_path.relative_to(root).as_posix()

        digest.update(relative_path.encode("utf-8"))
        digest.update(b"\0")
        digest.update(sha256_file(file_path).encode("utf-8"))
        digest.update(b"\0")

    return digest.hexdigest()
