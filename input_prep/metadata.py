from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import json


@dataclass(frozen=True)
class NodeProjectMetadata:
    package_name: str | None
    package_version: str | None
    build_command: str | None
    package_manager: str
    lockfile_version: int | None
    dependencies: dict[str, str]
    dev_dependencies: dict[str, str]


class NodeMetadataError(RuntimeError):
    pass


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise NodeMetadataError(f"Required JSON file is missing: {path}")

    try:
        with path.open("r", encoding="utf-8") as file:
            value = json.load(file)
    except json.JSONDecodeError as exc:
        raise NodeMetadataError(f"Invalid JSON in file: {path}") from exc

    if not isinstance(value, dict):
        raise NodeMetadataError(f"Expected JSON object in file: {path}")

    return value


def read_node_project_metadata(repo_path: Path) -> NodeProjectMetadata:
    """
    Read Node.js project metadata from package.json and package-lock.json.

    v0 assumes npm because package-lock.json is npm's lockfile.
    Later we can add pnpm-lock.yaml and yarn.lock support.
    """

    repo_path = repo_path.resolve()

    package_json_path = repo_path / "package.json"
    package_lock_path = repo_path / "package-lock.json"

    package_json = _read_json(package_json_path)
    package_lock = _read_json(package_lock_path)

    scripts = package_json.get("scripts", {})
    if not isinstance(scripts, dict):
        scripts = {}

    dependencies = package_json.get("dependencies", {})
    if not isinstance(dependencies, dict):
        dependencies = {}

    dev_dependencies = package_json.get("devDependencies", {})
    if not isinstance(dev_dependencies, dict):
        dev_dependencies = {}

    build_script = scripts.get("build")
    build_command = "npm run build" if build_script else None

    package_manager = package_json.get("packageManager")
    if not isinstance(package_manager, str):
        package_manager = "npm"

    lockfile_version = package_lock.get("lockfileVersion")
    if not isinstance(lockfile_version, int):
        lockfile_version = None

    return NodeProjectMetadata(
        package_name=package_json.get("name") if isinstance(package_json.get("name"), str) else None,
        package_version=package_json.get("version") if isinstance(package_json.get("version"), str) else None,
        build_command=build_command,
        package_manager=package_manager,
        lockfile_version=lockfile_version,
        dependencies={str(key): str(value) for key, value in dependencies.items()},
        dev_dependencies={str(key): str(value) for key, value in dev_dependencies.items()},
    )
