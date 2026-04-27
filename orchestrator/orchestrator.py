from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import logging

from input_prep.prepare import prepare_input_bundle
from orchestrator.git_clone import clone_repository
from orchestrator.run_context import RunContext


@dataclass(frozen=True)
class PipelineResult:
    commit_sha: str
    bundle_dir: Path
    manifest_path: Path


class Orchestrator:
    """
    Drives the local v0 pipeline.

    Current v0 flow:
        clone repo
        -> prepare input bundle
        -> stop

    Future flow:
        clone repo
        -> prepare input bundle
        -> invoke Nitro Enclave
        -> send bundle over vsock
        -> receive artifact + attestation
        -> analyze output
    """

    def __init__(self, run_context: RunContext, logger: logging.Logger) -> None:
        self.run_context = run_context
        self.logger = logger

    def run(self, repo_url: str) -> PipelineResult:
        self.logger.info(
            "orchestrator_run_started",
            extra={
                "phase": "orchestrator",
                "run_id": self.run_context.run_id,
                "repo_url": repo_url,
            },
        )

        commit_sha = clone_repository(
            repo_url=repo_url,
            destination=self.run_context.repo_dir,
            logger=self.logger,
        )

        preparation = prepare_input_bundle(
            repo_path=self.run_context.repo_dir,
            bundle_dir=self.run_context.bundle_dir,
            run_id=self.run_context.run_id,
            repo_url=repo_url,
            commit_sha=commit_sha,
        )

        self.logger.info(
            "input_bundle_ready",
            extra={
                "phase": "input_prep",
                "run_id": self.run_context.run_id,
                "bundle_dir": str(preparation.bundle_dir),
                "manifest_path": str(preparation.manifest_path),
                "bundle_tree_sha256": preparation.manifest.inputs.bundle_tree_sha256,
            },
        )

        # TEE is intentionally not implemented in v0.
        # This log keeps the future phase visible without mixing it into current code.
        self.logger.info(
            "tee_phase_skipped",
            extra={
                "phase": "tee",
                "run_id": self.run_context.run_id,
                "reason": "TEE invocation is out of scope for v0. It will consume manifest.json and the bundle later.",
            },
        )

        return PipelineResult(
            commit_sha=commit_sha,
            bundle_dir=preparation.bundle_dir,
            manifest_path=preparation.manifest_path,
        )
