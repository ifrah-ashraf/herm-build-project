from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import secrets


@dataclass(frozen=True)
class RunContext:
    """
    Holds all filesystem paths for one pipeline run.

    Everything produced by one run should live under:

        workdir/<run-id>/

    This keeps clone output, bundle output, and logs isolated.
    Later, when we run multiple TEEs, this run_id will become the anchor
    for grouping all enclave outputs together.
    """

    run_id: str
    workdir: Path
    run_dir: Path
    repo_dir: Path
    bundle_dir: Path
    log_path: Path

    def ensure_directories(self) -> None:
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.run_dir.mkdir(parents=True, exist_ok=False)
        self.repo_dir.parent.mkdir(parents=True, exist_ok=True)
        self.bundle_dir.parent.mkdir(parents=True, exist_ok=True)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)


def create_run_context(workdir: Path) -> RunContext:
    """
    Creates a new run context.

    Run ID format:
        YYYYMMDDTHHMMSSZ-<random-hex>
    """

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    random_suffix = secrets.token_hex(4)
    run_id = f"{timestamp}-{random_suffix}"

    workdir = workdir.resolve()
    run_dir = workdir / run_id

    context = RunContext(
        run_id=run_id,
        workdir=workdir,
        run_dir=run_dir,
        repo_dir=run_dir / "repo",
        bundle_dir=run_dir / "bundle",
        log_path=run_dir / "run.log",
    )
    context.ensure_directories()
    return context
