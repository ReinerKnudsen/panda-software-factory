# Panda Software Factory

A GitHub-native software factory powered by Claude, inspired by
[Warp Factories](https://docs.warp.dev/factories/) but built on tools you already have:
GitHub issues, labels and Actions, plus the official
[Claude Code GitHub Action](https://code.claude.com/docs/en/github-actions)
running on your Claude subscription or an API key.

Design doc: [Panda Software Factory: architecture proposal](https://claude.ai/artifact/GYKyGw4BadkYYMuPNpEbuC)

## How it works

An issue's `panda:*` label is its state. Two workers move it along, and you decide at two gates.

```
panda:analyze ──► Analyst ──► panda:spec-review ──(you)──► panda:approved ──► Builder ──► panda:pr-open ──(you merge)──► done
                     │
                     └──► panda:needs-info  (questions; answer, then re-add panda:analyze)
```

| Worker  | Starts on        | Does                                                     | Ends with                                |
| ------- | ---------------- | -------------------------------------------------------- | ---------------------------------------- |
| Analyst | `panda:analyze`  | Reads issue + code, writes a spec comment (read-only)    | `panda:spec-review` or `panda:needs-info` |
| Builder | `panda:approved` | Implements the latest spec on a `panda/...` branch, opens a PR with `Closes #n` | `panda:pr-open` |

Any crash or turn limit ends in `panda:failed` with a link to the run. Re-add the trigger label to retry.

**Example.** You open issue #12 "Export reports as CSV" and add `panda:analyze`.
The analyst comments a spec (goal, acceptance criteria, scope, technical plan, test plan)
and the label becomes `panda:spec-review`. You edit one criterion right in the comment and
add `panda:approved`. The builder opens PR #13 "Closes #12"; CI runs on it. You review and merge.

**Revisions.** Comment what to change and re-add `panda:analyze` (new spec version) or
`panda:approved` (rebuild). For small PR fixes, `@claude` in a PR comment also works.

## Repository layout

```
.github/workflows/worker-analyst.yml   reusable workflow: the analyst
.github/workflows/worker-builder.yml   reusable workflow: the builder
workers/<name>/SKILL.md                worker instructions (copied into each repo)
templates/repo/                        files copied into onboarded repos
panda/                                 the `panda` CLI (Python)
tests/                                 tests for the CLI
```

An onboarded repo gets:

```
.github/workflows/panda.yml              thin workflow that calls the workers here
.github/ISSUE_TEMPLATE/panda-requirement.yml
.claude/skills/panda-analyst/SKILL.md    managed by `panda sync`
.claude/skills/panda-builder/SKILL.md    managed by `panda sync`
.panda/config.yml                        yours: stack, commands, models, auth
```

## One-time setup

1. **Let product repos use the workers.** In this repo: Settings › Actions › General ›
   Access › "Accessible from repositories owned by the user".
2. **Install the CLI** (Python 3.11+, and `gh` logged in):

   ```bash
   pip install -e .          # or: uv tool install --editable .
   panda --help
   ```

## Onboard a repo

```bash
panda onboard ReinerKnudsen/my-app
```

This creates the `panda:*` labels, guesses the stack and commands, and opens a pull request
with the files above. If the repo has no `CLAUDE.md`, it also opens an issue
"Panda: learn this repo": after merging the onboarding PR, label it `panda:analyze`
and the factory writes its own `CLAUDE.md` through the normal flow.

Then, per repo:

1. Give the [Claude GitHub App](https://github.com/apps/claude/installations/select_target) access to the repo.
2. Add the auth secret:
   ```bash
   claude setup-token                                   # prints a long-lived token
   gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo ReinerKnudsen/my-app
   ```
3. Review the guessed commands in `.panda/config.yml`, merge the PR, and check:
   ```bash
   panda doctor ReinerKnudsen/my-app
   ```

After changing workers or templates here, roll them out with `panda sync <owner/repo>`.

## Config

`.panda/config.yml` in each repo (all keys optional; defaults shown):

```yaml
version: 1
auth: subscription      # subscription -> CLAUDE_CODE_OAUTH_TOKEN, api-key -> ANTHROPIC_API_KEY
stack: "SvelteKit + TypeScript"
commands:
  install: "npm ci"
  test: "npm test"
  lint: "npm run lint"
workers:
  analyst: { model: opus, max_turns: 30 }
  builder: { model: sonnet, max_turns: 80 }
limits:
  timeout_minutes: 45
```

### Subscription or API key?

| | Subscription (`CLAUDE_CODE_OAUTH_TOKEN`) | API key (`ANTHROPIC_API_KEY`) |
| --- | --- | --- |
| Cost | Included in your Claude plan | Pay per token |
| Limits | Shared with your own Claude usage | Separate Console rate limits |
| Best for | Solo use, a few issues a day | Many runs, shared repos |

Switch with one line: `auth: api-key`. GitHub Actions minutes are billed by GitHub either way.

## Good to know

- **Panda never merges.** Branch protection and your review decide what lands.
- **Labels move without loops.** Workflows change labels with the default `GITHUB_TOKEN`,
  which never triggers another workflow. Only labels *you* add start a worker.
- **CI runs on factory PRs** because Claude pushes and opens PRs as the Claude GitHub App.
- **One run per issue at a time** (concurrency group per issue). Runs on different issues
  can overlap; keep that in mind for subscription limits.
- **Stack detection** looks at the repo root only (`package.json`, `pyproject.toml`,
  `requirements.txt`). For monorepos, edit the commands by hand.

## Development

```bash
pip install -e '.[dev]'
pytest
```
