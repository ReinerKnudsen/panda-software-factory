"""Thin helpers around the `gh` and `git` command line tools.

Using the CLIs (instead of an HTTP client) means Panda reuses Reiner's existing
`gh auth login` and needs no token handling of its own.
"""

import base64
import json
import subprocess
from pathlib import Path


class CommandError(RuntimeError):
    pass


def run(*args: str, cwd: Path | None = None, input: str | None = None) -> str:
    result = subprocess.run(args, cwd=cwd, input=input, capture_output=True, text=True)
    if result.returncode != 0:
        raise CommandError(f"{' '.join(args)} failed:\n{result.stderr.strip()}")
    return result.stdout.strip()


def gh(*args: str, cwd: Path | None = None) -> str:
    return run("gh", *args, cwd=cwd)


def git(repo: Path, *args: str) -> str:
    return run("git", *args, cwd=repo)


def gh_json(*args: str):
    return json.loads(gh(*args) or "null")


def default_branch(repo: str) -> str:
    return gh("api", f"repos/{repo}", "--jq", ".default_branch")


def clone(repo: str, into: Path) -> Path:
    gh("repo", "clone", repo, str(into), "--", "--depth=1")
    return into


def label_names(repo: str) -> set[str]:
    labels = gh_json("label", "list", "--repo", repo, "--limit", "200", "--json", "name")
    return {label["name"] for label in labels}


def create_label(repo: str, name: str, color: str, description: str) -> None:
    # --force updates an existing label instead of failing, so onboarding can run twice.
    gh("label", "create", name, "--repo", repo, "--color", color,
       "--description", description, "--force")


def secret_names(repo: str) -> set[str]:
    secrets = gh_json("secret", "list", "--repo", repo, "--json", "name")
    return {secret["name"] for secret in secrets}


def read_file(repo: str, path: str) -> str | None:
    """Return a file from the repo's default branch, or None if it does not exist."""
    try:
        data = gh_json("api", f"repos/{repo}/contents/{path}")
    except CommandError:
        return None
    return base64.b64decode(data["content"]).decode()


def open_pull_request(repo: str, branch: str, base: str, title: str, body: str) -> str:
    return gh("pr", "create", "--repo", repo, "--head", branch, "--base", base,
              "--title", title, "--body", body)


def create_issue(repo: str, title: str, body: str) -> str:
    return gh("issue", "create", "--repo", repo, "--title", title, "--body", body)
