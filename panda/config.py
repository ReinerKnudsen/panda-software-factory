"""The `.panda/config.yml` file of an onboarded repo, as a Pydantic model.

The workflows read the same file with `yq` and fall back to the defaults below,
so the defaults here and in `.github/workflows/worker-*.yml` must match.
"""

from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    # A typo such as `max_turn:` should fail loudly instead of being ignored.
    model_config = ConfigDict(extra="forbid")


class Commands(StrictModel):
    install: str = ""
    test: str = ""
    lint: str = ""


class Worker(StrictModel):
    model: str
    max_turns: int = Field(gt=0, le=500)


class Workers(StrictModel):
    analyst: Worker = Worker(model="opus", max_turns=30)
    builder: Worker = Worker(model="sonnet", max_turns=80)


class Limits(StrictModel):
    timeout_minutes: int = Field(default=45, gt=0, le=360)


class PandaConfig(StrictModel):
    version: Literal[1] = 1
    auth: Literal["subscription", "api-key"] = "subscription"
    stack: str = ""
    commands: Commands = Commands()
    workers: Workers = Workers()
    limits: Limits = Limits()

    @property
    def secret_name(self) -> str:
        """The repository secret the workflows need for this auth mode."""
        return "CLAUDE_CODE_OAUTH_TOKEN" if self.auth == "subscription" else "ANTHROPIC_API_KEY"


def parse_config(text: str) -> PandaConfig:
    """Parse and validate the YAML text of a `.panda/config.yml` file."""
    data = yaml.safe_load(text) or {}
    return PandaConfig.model_validate(data)
