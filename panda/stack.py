"""Guess a repo's stack and its install, test and lint commands from its files.

The guess only pre-fills `.panda/config.yml`; Reiner reviews it in the onboarding PR.
Only the repo root is inspected, so monorepos need a manual touch.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class StackGuess:
    stack: list[str] = field(default_factory=list)
    install: list[str] = field(default_factory=list)
    test: list[str] = field(default_factory=list)
    lint: list[str] = field(default_factory=list)

    def as_placeholders(self) -> dict[str, str]:
        return {
            "STACK": " + ".join(self.stack),
            "INSTALL": " && ".join(self.install),
            "TEST": " && ".join(self.test),
            "LINT": " && ".join(self.lint),
        }


def detect_stack(repo: Path) -> StackGuess:
    guess = StackGuess()
    _detect_node(repo, guess)
    _detect_python(repo, guess)
    return guess


def _detect_node(repo: Path, guess: StackGuess) -> None:
    package_json = repo / "package.json"
    if not package_json.exists():
        return

    package = json.loads(package_json.read_text())
    deps = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
    scripts = package.get("scripts", {})

    if "@sveltejs/kit" in deps:
        name = "SvelteKit"
    elif "next" in deps:
        name = "Next.js"
    elif "react" in deps:
        name = "React"
    else:
        name = "Node.js"
    if "typescript" in deps:
        name += " + TypeScript"
    guess.stack.append(name)

    if (repo / "pnpm-lock.yaml").exists():
        runner, install = "pnpm", "pnpm install --frozen-lockfile"
    elif (repo / "yarn.lock").exists():
        runner, install = "yarn", "yarn install --frozen-lockfile"
    elif (repo / "package-lock.json").exists():
        runner, install = "npm", "npm ci"
    else:
        runner, install = "npm", "npm install"
    guess.install.append(install)

    # Without a real test suite, a successful build is the next best smoke test.
    if "test" in scripts:
        guess.test.append(f"{runner} test")
    elif "build" in scripts:
        guess.test.append(f"{runner} run build")

    # SvelteKit projects often have `check` (svelte-check) instead of a linter.
    if "lint" in scripts:
        guess.lint.append(f"{runner} run lint")
    elif "check" in scripts:
        guess.lint.append(f"{runner} run check")


def _detect_python(repo: Path, guess: StackGuess) -> None:
    pyproject = repo / "pyproject.toml"
    requirements = repo / "requirements.txt"
    if not (pyproject.exists() or requirements.exists()):
        return

    # Plain text search is good enough for a guess and needs no TOML parsing.
    text = "".join(p.read_text().lower() for p in (pyproject, requirements) if p.exists())
    guess.stack.append("FastAPI + Pydantic" if "fastapi" in text else "Python")

    if (repo / "uv.lock").exists():
        guess.install.append("uv sync")
        prefix = "uv run "
    elif requirements.exists():
        guess.install.append("pip install -r requirements.txt")
        prefix = ""
    else:
        guess.install.append("pip install -e .")
        prefix = ""

    if "pytest" in text or (repo / "tests").is_dir():
        guess.test.append(f"{prefix}pytest")
    if "ruff" in text:
        guess.lint.append(f"{prefix}ruff check .")
