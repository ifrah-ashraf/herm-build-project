from __future__ import annotations

import argparse
import sys
from pathlib import Path

from orchestrator.logging_config import setup_logging
from orchestrator.orchestrator import Orchestrator
from orchestrator.run_context import create_run_context


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Hermetic build input pipeline v0: clone a Node.js repo and prepare an input bundle."
    )

    parser.add_argument(
        "--repo-url",
        required=True,
        help=(
            "Git repo URL to clone. Can be HTTPS, SSH, or local file URL. "
            "Example: file:///home/dell/Desktop/demo-node-app"
        ),
    )

    parser.add_argument(
        "--workdir",
        default="workdir",
        help="Directory where per-run outputs are stored. Default: workdir",
    )

    return parser.parse_args()


def main() -> int:
    args = parse_args()

    run_context = create_run_context(Path(args.workdir))
    logger = setup_logging(run_context)

    logger.info(
        "pipeline_started",
        extra={
            "phase": "main",
            "run_id": run_context.run_id,
            "repo_url": args.repo_url,
            "run_dir": str(run_context.run_dir),
        },
    )

    orchestrator = Orchestrator(run_context=run_context, logger=logger)

    try:
        result = orchestrator.run(repo_url=args.repo_url)
    except Exception:
        logger.exception(
            "pipeline_failed",
            extra={
                "phase": "main",
                "run_id": run_context.run_id,
            },
        )
        return 1

    logger.info(
        "pipeline_completed",
        extra={
            "phase": "main",
            "run_id": run_context.run_id,
            "commit_sha": result.commit_sha,
            "manifest_path": str(result.manifest_path),
            "bundle_dir": str(result.bundle_dir),
        },
    )

    print()
    print("Pipeline completed successfully.")
    print(f"Run ID:        {run_context.run_id}")
    print(f"Run dir:       {run_context.run_dir}")
    print(f"Repo dir:      {run_context.repo_dir}")
    print(f"Bundle dir:    {result.bundle_dir}")
    print(f"Manifest path: {result.manifest_path}")
    print(f"Commit SHA:    {result.commit_sha}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
