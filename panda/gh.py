"""Thin helpers around the `gh` and `git` command line tools.

Using the CLIs (instead of an HTTP client) means Panda reuses Reiner's existing
`gh auth login` and needs no token handling of its own. GitHub calls go through
`gh api` (REST), which works everywhere, including where GraphQL is blocked.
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
    try:
        gh("repo", "clone", repo, str(into), "--", "--depth=1")
    except CommandError:
        # `gh repo clone` needs GraphQL; plain git over HTTPS is the fallback.
        run("git", "clone", "--depth=1", f"https://github.com/{repo}.git", str(into))
    return into


def label_names(repo: str) -> set[str]:
    return set(gh_json("api", f"repos/{repo}/labels?per_page=100", "--jq", "[.[].name]"))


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
    return gh("api", f"repos/{repo}/pulls", "-f", f"title={title}", "-f", f"head={branch}",
              "-f", f"base={base}", "-f", f"body={body}", "--jq", ".html_url")


def find_open_pull_request(repo: str, branch: str) -> str | None:
    """URL of the open pull request from `branch` in `repo`, or None."""
    owner = repo.split("/")[0]
    urls = gh_json("api", f"repos/{repo}/pulls?state=open&head={owner}:{branch}",
                   "--jq", "[.[].html_url]")
    return urls[0] if urls else None


def create_issue(repo: str, title: str, body: str) -> str:
    return gh("api", f"repos/{repo}/issues", "-f", f"title={title}", "-f", f"body={body}",
              "--jq", ".html_url")
