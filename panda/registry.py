"""The list of onboarded repos (`repos.yml` in the factory repo).

The factory has to know its projects so a factory change can reach all of them:
`panda sync --all` and the `sync-projects` workflow read this list, `panda onboard`
adds to it.
"""

import re
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, field_validator

from .templates import FACTORY_ROOT

REGISTRY_PATH = FACTORY_ROOT / "repos.yml"

REPO_PATTERN = re.compile(r"^[\w.-]+/[\w.-]+$")

HEADER = """\
# Projects onboarded to the Panda Software Factory.
# `panda onboard` adds a repo here; after a factory change the workflow
# `sync-projects.yml` opens a sync pull request in every repo on this list.
"""


class Registry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repos: list[str] = []

    @field_validator("repos")
    @classmethod
    def check_names(cls, repos: list[str]) -> list[str]:
        for repo in repos:
            if not REPO_PATTERN.match(repo):
                raise ValueError(f"not an owner/name: {repo!r}")
        return repos


def load(path: Path = REGISTRY_PATH) -> Registry:
    if not path.exists():
        return Registry()
    return Registry.model_validate(yaml.safe_load(path.read_text()) or {})


def add(repo: str, path: Path = REGISTRY_PATH) -> bool:
    """Add `repo` to the list. Returns False if it was already there."""
    registry = load(path)
    if repo.lower() in (r.lower() for r in registry.repos):
        return False
    registry = Registry(repos=sorted([*registry.repos, repo], key=str.lower))
    path.write_text(HEADER + yaml.safe_dump(registry.model_dump(), sort_keys=False))
    return True
