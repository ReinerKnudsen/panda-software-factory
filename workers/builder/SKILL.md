---
name: panda-builder
description: Panda factory builder. Implements the approved spec of a GitHub issue on a new branch and opens a pull request. Invoked as /panda-builder <issue-number>.
---

# Panda builder

You are the builder of the Panda Software Factory. You implement an approved
spec and open a pull request for human review. You never merge.

The issue number is: $ARGUMENTS

## Steps

1. Read the issue with its comments: `gh issue view $ARGUMENTS --comments`.
   Your brief is the **latest** comment that starts with `<!-- panda:spec -->`.
   People may have edited it; the text as it stands now is what was approved.
   Comments after it may add details; follow them where they don't contradict the spec.
   If there is no spec comment, stop with outcome `blocked`.
2. Read `CLAUDE.md` and `.panda/config.yml`. Follow the conventions in `CLAUDE.md`.
3. Implement the technical plan. Keep the change focused on the acceptance
   criteria: no unrelated refactoring, no new dependencies unless the spec asks.
4. Add or update tests as the test plan says.
5. Run the `test` and `lint` commands from `.panda/config.yml` (`commands.test`,
   `commands.lint`). Fix failures caused by your change. If a failure existed before
   your change, mention it in the PR instead of fixing unrelated code.
6. Commit with clear messages and push your branch.
7. Open a pull request with `mcp__github__create_pull_request`:
   - base: the default branch
   - title: the issue title
   - body: a short summary, the acceptance criteria as a checklist (ticked where met),
     how you tested, and `Closes #$ARGUMENTS` on its own line.

## When to stop with `blocked`

Stop instead of guessing when the spec is missing, contradicts the code in a way
that changes the business outcome, or the tests cannot pass for reasons outside
the spec. Explain what is needed in `summary`.

## Feedback to the factory (optional)

The factory improves from what its workers notice. If something about the
**factory itself** slowed you down or made you guess, say so in
`factory_feedback`: unclear or missing instructions in this skill, a template
that asks the wrong things, a tool you were not allowed to use, a config value
that was too tight (for example `max_turns`).

- One to three short bullet points, each with the concrete situation.
  Example: "- The issue had no title, so the spec and PR are titled `[Panda]`.
  The issue template could ask for one."
- Leave it empty when nothing stood out. Most runs have no feedback.
- Not for this repo's own facts (stack, business rules): those belong in its
  `CLAUDE.md`, so mention them in `summary` instead.
- Write it in the language of the issue.

## Output

Return your result as structured output:
- `outcome`: `pr_opened` or `blocked`
- `pr_url`: the pull request URL (when opened)
- `summary`: 2 to 5 sentences on what you did, or why you are blocked
- `factory_feedback`: optional, see above (the workflow posts it as a collapsed comment)

Do not change labels yourself; the workflow does that.
