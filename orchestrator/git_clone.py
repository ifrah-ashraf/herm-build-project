from __future__ import annotations

from pathlib import Path
import logging
import subprocess


class GitCommandError(RuntimeError):
    pass


def _run_git(args: list[str], cwd: Path | None = None) -> str:
    """
    Runs a git command and returns stdout.

    We use the git CLI instead of GitPython to keep v0 dependency-free.
    """

    command = ["git", *args]

    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd) if cwd else None,
            check=True,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise GitCommandError(
            "git executable was not found. Install git and try again."
        ) from exc
    except subprocess.CalledProcessError as exc:
        raise GitCommandError(
            "Git command failed.\n"
            f"Command: {' '.join(command)}\n"
            f"stdout: {exc.stdout}\n"
            f"stderr: {exc.stderr}"
        ) from exc

    return completed.stdout.strip()


def clone_repository(repo_url: str, destination: Path, logger: logging.Logger) -> str:
    """
    Clone a repository and return the checked-out commit SHA.

    Important:
    - We do not manually fetch repo files through GitHub HTTP APIs.
    - We use git clone because we need normal Git semantics:
      commits, branches, tags, object checks, and a real working tree.
    """

    destination = destination.resolve()

    if destination.exists() and any(destination.iterdir()):
        raise FileExistsError(f"Clone destination is not empty: {destination}")

    logger.info(
        "git_clone_started",
        extra={
            "phase": "clone",
            "repo_url": repo_url,
            "destination": str(destination),
        },
    )

    _run_git(["clone", repo_url, str(destination)])

    commit_sha = _run_git(["rev-parse", "HEAD"], cwd=destination)

    logger.info(
        "git_clone_completed",
        extra={
            "phase": "clone",
            "repo_url": repo_url,
            "destination": str(destination),
            "commit_sha": commit_sha,
        },
    )

    return commit_sha
