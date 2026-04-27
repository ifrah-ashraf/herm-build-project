from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
import json


@dataclass(frozen=True)
class RepoInfo:
    url: str
    commit_sha: str


@dataclass(frozen=True)
class NodeProjectInfo:
    package_name: str | None
    package_version: str | None
    build_command: str | None
    package_manager: str
    lockfile_version: int | None
    dependencies: dict[str, str]
    dev_dependencies: dict[str, str]


@dataclass(frozen=True)
class InputHashes:
    package_json_sha256: str
    package_lock_sha256: str
    source_tree_sha256: str | None
    bundle_tree_sha256: str


@dataclass(frozen=True)
class Manifest:
    """
    Manifest is the contract between input_prep and the future enclave runner.

    Stage 1 produces it.
    Stage 2 must later verify it before building.
    """

    schema_version: str
    created_at_utc: str
    run_id: str
    repo: RepoInfo
    node_project: NodeProjectInfo
    inputs: InputHashes

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    def write_json(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_json() + "\n", encoding="utf-8")
