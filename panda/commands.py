"""The CLI commands: onboard, sync (one repo or all) and doctor."""

import tempfile
from pathlib import Path

from pydantic import ValidationError

from . import gh, registry
from .config import parse_config
from .labels import LABELS
from .stack import detect_stack
from .templates import CONFIG_PATH, WORKFLOW_PATH, install_files

APP_INSTALL_URL = "https://github.com/apps/claude/installations/select_target"

LEARN_ISSUE_TITLE = "Panda: learn this repo (create CLAUDE.md)"
LEARN_ISSUE_BODY = """\
## Goal
Give every Panda run a short guide to this repo, so the analyst and builder follow its conventions.

## Acceptance criteria
- [ ] A `CLAUDE.md` in the repo root describes the project's purpose, folder structure,
      how to install, run, test and lint, and the code conventions found in the code.
- [ ] It stays under about 150 lines and only states what the code confirms.

Add the label `panda:analyze` once the Panda onboarding pull request is merged.
"""


def onboard(repo: str, factory: str, ref: str) -> None:
    print(f"Onboarding {repo} into the Panda factory ({factory}@{ref})")
    base = gh.default_branch(repo)

    ensure_labels(repo)

    with tempfile.TemporaryDirectory() as tmp:
        work = gh.clone(repo, Path(tmp) / "repo")
        guess = detect_stack(work)
        values = {"FACTORY_REPO": factory, "FACTORY_REF": ref, **guess.as_placeholders()}
        print(f"  Detected stack: {values['STACK'] or 'nothing (fill in .panda/config.yml)'}")

        changed = install_files(work, values)
        has_claude_md = (work / "CLAUDE.md").exists()
        pr = _commit_and_open_pr(
            work, repo, base, branch="panda/onboard", changed=changed,
            title="Onboard to the Panda Software Factory",
            body=_onboard_pr_body(changed),
        )

    if pr:
        print(f"  Pull request: {pr}")
    if registry.add(repo):
        print("  Added to repos.yml. Commit it, so factory changes reach this repo too.")
    if not has_claude_md:
        issue = gh.create_issue(repo, LEARN_ISSUE_TITLE, LEARN_ISSUE_BODY)
        print(f"  No CLAUDE.md yet. Created {issue}; label it panda:analyze after merging.")

    _print_next_steps(repo, factory)


def sync(repo: str, factory: str, ref: str) -> None:
    """Open (or update) one pull request in `repo` with the current factory files."""
    print(f"Syncing factory files into {repo} ({factory}@{ref})")
    base = gh.default_branch(repo)
    ensure_labels(repo)

    with tempfile.TemporaryDirectory() as tmp:
        work = gh.clone(repo, Path(tmp) / "repo")
        values = {"FACTORY_REPO": factory, "FACTORY_REF": ref}
        changed = install_files(work, values, managed_only=True)
        pr = _commit_and_open_pr(
            work, repo, base, branch="panda/sync", changed=changed,
            title="Update Panda Software Factory files",
            body=_sync_pr_body(changed),
        )
    print(f"  Pull request: {pr}" if pr else "  Already up to date.")


def sync_all(factory: str, ref: str) -> bool:
    """Sync every repo in repos.yml. One failing repo does not stop the others."""
    repos = registry.load().repos
    if not repos:
        print("repos.yml lists no repos; nothing to sync.")
        return True
    failed = []
    for repo in repos:
        try:
            sync(repo, factory, ref)
        except gh.CommandError as error:
            print(f"  ✗ {error}")
            failed.append(repo)
    if failed:
        print(f"Sync failed for: {', '.join(failed)}")
    return not failed


def doctor(repo: str) -> bool:
    """Check that a repo is ready for the factory. Returns True when all checks pass."""
    print(f"Checking {repo}")
    ok = True

    def check(passed: bool, message: str, fix: str = "") -> None:
        nonlocal ok
        ok = ok and passed
        print(f"  {'✓' if passed else '✗'} {message}")
        if not passed and fix:
            print(f"      fix: {fix}")

    missing = sorted({label.name for label in LABELS} - gh.label_names(repo))
    check(not missing, "panda:* labels exist", f"panda onboard {repo}  (missing: {', '.join(missing)})")

    workflow = gh.read_file(repo, WORKFLOW_PATH)
    check(workflow is not None, f"{WORKFLOW_PATH} is on the default branch",
          "merge the onboarding pull request")

    config_text = gh.read_file(repo, CONFIG_PATH)
    config = None
    if config_text is None:
        check(False, f"{CONFIG_PATH} exists", "merge the onboarding pull request")
    else:
        try:
            config = parse_config(config_text)
            check(True, f"{CONFIG_PATH} is valid (auth: {config.auth})")
        except ValidationError as error:
            check(False, f"{CONFIG_PATH} is valid", str(error))

    if config is not None:
        secret = config.secret_name
        try:
            check(secret in gh.secret_names(repo), f"secret {secret} is set",
                  f"gh secret set {secret} --repo {repo}")
        except gh.CommandError:
            # Listing secrets needs admin rights on the repo; don't fail the whole check.
            print(f"  ? could not read secrets; make sure {secret} is set")
        check(bool(config.commands.test), "a test command is configured",
              f"set commands.test in {CONFIG_PATH}")

    print(f"  · Make sure the Claude GitHub App can access this repo: {APP_INSTALL_URL}")
    return ok


def ensure_labels(repo: str) -> None:
    for label in LABELS:
        gh.create_label(repo, label.name, label.color, label.description)
    print(f"  Labels ready ({len(LABELS)})")


def _commit_and_open_pr(work: Path, repo: str, base: str, branch: str,
                        changed: list[str], title: str, body: str) -> str | None:
    if not changed:
        return None
    gh.git(work, "checkout", "-b", branch)
    gh.git(work, "add", *changed)
    gh.git(work, "commit", "-m", title)
    # The branch belongs to Panda and always starts fresh from the default branch,
    # so a plain force push is right. An open pull request just picks up the new commit.
    gh.git(work, "push", "--force", "-u", "origin", branch)
    existing = gh.find_open_pull_request(repo, branch)
    return existing or gh.open_pull_request(repo, branch, base, title, body)


def _onboard_pr_body(changed: list[str]) -> str:
    files = "\n".join(f"- `{path}`" for path in changed)
    return f"""\
This connects the repo to the Panda Software Factory.

{files}

Please check the stack and commands in `{CONFIG_PATH}` before merging.
After merging, add the label `panda:analyze` to an issue to start the analyst.
"""


def _sync_pr_body(changed: list[str]) -> str:
    files = "\n".join(f"- `{path}`" for path in changed)
    return f"Updates the files managed by the Panda Software Factory.\n\n{files}\n"


def _print_next_steps(repo: str, factory: str) -> None:
    print(f"""
Next steps (once per repo):
  1. Let the Claude GitHub App access {repo}: {APP_INSTALL_URL}
  2. Store your token:  claude setup-token  then  gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo {repo}
  3. Once for the factory: in {factory}, Settings > Actions > General > Access,
     allow access from repositories owned by you.
  4. Review and merge the onboarding pull request, then run:  panda doctor {repo}
""")
