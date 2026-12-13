"""Copy the factory's files into an onboarded repo.

Two kinds of files:
- managed files (thin workflow, issue form, worker skills) are always overwritten,
  so `panda sync` can roll out factory changes;
- the config file is written only once, because it belongs to the repo.
"""

from dataclasses import dataclass
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = FACTORY_ROOT / "templates" / "repo"
WORKERS = FACTORY_ROOT / "workers"

CONFIG_PATH = ".panda/config.yml"
WORKFLOW_PATH = ".github/workflows/panda.yml"


@dataclass(frozen=True)
class FileSpec:
    source: Path  # in the factory repo
    target: str  # path inside the onboarded repo
    managed: bool  # True: overwrite on every sync


def factory_files() -> list[FileSpec]:
    files = [
        FileSpec(TEMPLATES / WORKFLOW_PATH, WORKFLOW_PATH, managed=True),
        FileSpec(
            TEMPLATES / ".github/ISSUE_TEMPLATE/panda-requirement.yml",
            ".github/ISSUE_TEMPLATE/panda-requirement.yml",
            managed=True,
        ),
        FileSpec(TEMPLATES / CONFIG_PATH, CONFIG_PATH, managed=False),
    ]
    for worker in sorted(p.name for p in WORKERS.iterdir() if p.is_dir()):
        files.append(
            FileSpec(
                WORKERS / worker / "SKILL.md",
                f".claude/skills/panda-{worker}/SKILL.md",
                managed=True,
            )
        )
    return files


def render(text: str, values: dict[str, str]) -> str:
    """Replace `{{NAME}}` placeholders. GitHub's own `${{ ... }}` expressions stay untouched."""
    for name, value in values.items():
        text = text.replace("{{" + name + "}}", value.replace('"', '\\"'))
    return text


def install_files(repo: Path, values: dict[str, str], managed_only: bool = False) -> list[str]:
    """Write the factory files into `repo` and return the paths that changed."""
    changed = []
    for spec in factory_files():
        target = repo / spec.target
        if not spec.managed and (managed_only or target.exists()):
            continue
        content = render(spec.source.read_text(), values)
        if target.exists() and target.read_text() == content:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        changed.append(spec.target)
    return changed
