import json
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from panda import registry
from panda.config import parse_config
from panda.stack import detect_stack
from panda.templates import CONFIG_PATH, WORKFLOW_PATH, install_files, render


# --- config -----------------------------------------------------------------

def test_empty_config_uses_defaults():
    config = parse_config("")
    assert config.auth == "subscription"
    assert config.workers.analyst.model == "opus"
    assert config.workers.builder.max_turns == 80
    assert config.secret_name == "CLAUDE_CODE_OAUTH_TOKEN"


def test_api_key_auth_needs_the_api_key_secret():
    assert parse_config("auth: api-key").secret_name == "ANTHROPIC_API_KEY"


def test_typo_in_config_is_rejected():
    with pytest.raises(ValidationError):
        parse_config("workers:\n  analyst:\n    model: opus\n    max_turn: 10\n")


def test_unknown_auth_is_rejected():
    with pytest.raises(ValidationError):
        parse_config("auth: password")


# --- stack detection --------------------------------------------------------

def test_detects_sveltekit_with_npm(tmp_path: Path):
    (tmp_path / "package.json").write_text(json.dumps({
        "scripts": {"test": "vitest", "lint": "eslint ."},
        "devDependencies": {"@sveltejs/kit": "^2", "typescript": "^5"},
    }))
    (tmp_path / "package-lock.json").write_text("{}")

    guess = detect_stack(tmp_path)

    assert guess.stack == ["SvelteKit + TypeScript"]
    assert guess.install == ["npm ci"]
    assert guess.test == ["npm test"]
    assert guess.lint == ["npm run lint"]


def test_falls_back_to_build_and_check_scripts(tmp_path: Path):
    (tmp_path / "package.json").write_text(json.dumps({
        "scripts": {"build": "vite build", "check": "svelte-check"},
        "devDependencies": {"@sveltejs/kit": "^2"},
    }))

    guess = detect_stack(tmp_path)

    assert guess.test == ["npm run build"]
    assert guess.lint == ["npm run check"]


def test_detects_fastapi_with_uv(tmp_path: Path):
    (tmp_path / "pyproject.toml").write_text('dependencies = ["fastapi", "pytest", "ruff"]')
    (tmp_path / "uv.lock").write_text("")

    guess = detect_stack(tmp_path)

    assert guess.stack == ["FastAPI + Pydantic"]
    assert guess.install == ["uv sync"]
    assert guess.test == ["uv run pytest"]
    assert guess.lint == ["uv run ruff check ."]


def test_empty_repo_detects_nothing(tmp_path: Path):
    assert detect_stack(tmp_path).as_placeholders() == {
        "STACK": "", "INSTALL": "", "TEST": "", "LINT": "",
    }


# --- templates --------------------------------------------------------------

VALUES = {
    "FACTORY_REPO": "acme/factory", "FACTORY_REF": "main",
    "STACK": "React", "INSTALL": "npm ci", "TEST": "npm test", "LINT": "",
}


def test_render_keeps_github_expressions():
    text = "uses: {{FACTORY_REPO}}@{{FACTORY_REF}} # ${{ github.event.issue.number }}"
    assert render(text, VALUES) == "uses: acme/factory@main # ${{ github.event.issue.number }}"


def test_install_files_writes_valid_yaml(tmp_path: Path):
    changed = install_files(tmp_path, VALUES)

    assert WORKFLOW_PATH in changed
    assert ".claude/skills/panda-analyst/SKILL.md" in changed
    assert ".claude/skills/panda-builder/SKILL.md" in changed

    workflow = yaml.safe_load((tmp_path / WORKFLOW_PATH).read_text())
    assert workflow["jobs"]["analyst"]["uses"] == (
        "acme/factory/.github/workflows/worker-analyst.yml@main"
    )
    config = parse_config((tmp_path / CONFIG_PATH).read_text())
    assert config.stack == "React"
    assert config.commands.test == "npm test"


def test_existing_config_is_never_overwritten(tmp_path: Path):
    (tmp_path / ".panda").mkdir()
    (tmp_path / CONFIG_PATH).write_text("auth: api-key\n")

    changed = install_files(tmp_path, VALUES)

    assert CONFIG_PATH not in changed
    assert (tmp_path / CONFIG_PATH).read_text() == "auth: api-key\n"


def test_second_install_changes_nothing(tmp_path: Path):
    install_files(tmp_path, VALUES)
    assert install_files(tmp_path, VALUES) == []


# --- registry (repos.yml) ---------------------------------------------------

def test_missing_registry_means_no_repos(tmp_path: Path):
    assert registry.load(tmp_path / "repos.yml").repos == []


def test_add_keeps_the_list_sorted_and_without_duplicates(tmp_path: Path):
    path = tmp_path / "repos.yml"

    assert registry.add("acme/zebra", path)
    assert registry.add("acme/apple", path)
    assert not registry.add("ACME/apple", path)

    assert registry.load(path).repos == ["acme/apple", "acme/zebra"]
    assert path.read_text().startswith("# Projects onboarded")


def test_registry_rejects_names_without_owner(tmp_path: Path):
    path = tmp_path / "repos.yml"
    path.write_text("repos:\n  - saxo-trainer\n")
    with pytest.raises(ValidationError):
        registry.load(path)


def test_factory_registry_is_valid():
    assert "ReinerKnudsen/saxo-trainer" in registry.load().repos
