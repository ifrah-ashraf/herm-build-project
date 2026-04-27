from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import shutil

from input_prep.hashing import sha256_file, sha256_tree
from input_prep.manifest import InputHashes, Manifest, NodeProjectInfo, RepoInfo
from input_prep.metadata import read_node_project_metadata


@dataclass(frozen=True)
class InputPreparationResult:
    bundle_dir: Path
    manifest_path: Path
    manifest: Manifest


class InputPreparationError(RuntimeError):
    pass


def _copy_required_file(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise InputPreparationError(f"Required input file missing: {source}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def _copy_optional_dir(source: Path, destination: Path) -> bool:
    if not source.exists():
        return False

    if not source.is_dir():
        raise InputPreparationError(f"Expected directory but found non-directory: {source}")

    shutil.copytree(source, destination)
    return True


def prepare_input_bundle(
    repo_path: Path,
    bundle_dir: Path,
    run_id: str,
    repo_url: str,
    commit_sha: str,
) -> InputPreparationResult:
    """
    Prepare the v0 input bundle.

    v0 bundle contains:
    - package.json
    - package-lock.json
    - src/ if present
    - manifest.json

    v0 intentionally does NOT include node_modules.
    Later, when the enclave build is wired, we will add vendored npm tarballs
    because the enclave has no network.
    """

    repo_path = repo_path.resolve()
    bundle_dir = bundle_dir.resolve()

    if not repo_path.is_dir():
        raise InputPreparationError(f"Repo path is not a directory: {repo_path}")

    if bundle_dir.exists() and any(bundle_dir.iterdir()):
        raise InputPreparationError(f"Bundle directory is not empty: {bundle_dir}")

    bundle_dir.mkdir(parents=True, exist_ok=True)

    package_json_source = repo_path / "package.json"
    package_lock_source = repo_path / "package-lock.json"
    tsconfig_source = repo_path / "tsconfig.json"
    source_tree = repo_path / "src"

    _copy_required_file(package_json_source, bundle_dir / "package.json")
    _copy_required_file(package_lock_source, bundle_dir / "package-lock.json")
    _copy_required_file(tsconfig_source, bundle_dir / "tsconfig.json")
    source_tree_copied = _copy_optional_dir(source_tree, bundle_dir / "src")

    metadata = read_node_project_metadata(repo_path)

    package_json_sha256 = sha256_file(package_json_source)
    package_lock_sha256 = sha256_file(package_lock_source)
    source_tree_sha256 = sha256_tree(source_tree) if source_tree_copied else None

    # Hash the bundle before manifest.json is written.
    # This avoids a circular hash where the manifest contains a hash of itself.
    bundle_tree_sha256 = sha256_tree(bundle_dir)

    manifest = Manifest(
        schema_version="0.1",
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        run_id=run_id,
        repo=RepoInfo(
            url=repo_url,
            commit_sha=commit_sha,
        ),
        node_project=NodeProjectInfo(
            package_name=metadata.package_name,
            package_version=metadata.package_version,
            build_command=metadata.build_command,
            package_manager=metadata.package_manager,
            lockfile_version=metadata.lockfile_version,
            dependencies=metadata.dependencies,
            dev_dependencies=metadata.dev_dependencies,
        ),
        inputs=InputHashes(
            package_json_sha256=package_json_sha256,
            package_lock_sha256=package_lock_sha256,
            source_tree_sha256=source_tree_sha256,
            bundle_tree_sha256=bundle_tree_sha256,
        ),
    )

    manifest_path = bundle_dir / "manifest.json"
    manifest.write_json(manifest_path)

    return InputPreparationResult(
        bundle_dir=bundle_dir,
        manifest_path=manifest_path,
        manifest=manifest,
    )
