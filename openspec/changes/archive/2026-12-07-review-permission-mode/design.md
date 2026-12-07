# Design: review-permission-mode

## Context

- **What the review was meant to be able to do.** claude-pr-review D4 and D8: read the pull request and the
  checkout, and comment inline. `--allowedTools` lists `gh pr diff`, `gh pr view`, `gh issue view`, `Read(./**)`,
  `Grep(./**)`, `Glob(./**)` and the inline-comment tool. D9 scoped Read to the checkout so it can't reach
  `/proc/self/environ`, which holds `CLAUDE_CODE_OAUTH_TOKEN`. The fence assumed that a call outside the list is
  refused. review-denials-and-guide saw exactly that: #165's run named 2 `Bash` denials (`uv run pytest`).
- **What changed under it.** In claude-code-action 1.0.273 (anthropics/claude-code-action#2004, commit 8565ca8), agent
  mode starts its arguments with `--permission-mode auto` whenever `defaultsToAutoMode()` holds: no `settings` input,
  or one whose `permissions.defaultMode` is unset or `auto`, and no `ANTHROPIC_BASE_URL`, `ALLOWED_BOTS`,
  `ALLOWED_NON_WRITE_USERS` or custom executable (`src/modes/agent/index.ts`, `src/modes/permission-mode.ts` at our pin
  4411a9e, v1.0.290). Our `claude_args` come after it (the source says "The user's come last, so another
  --permission-mode there wins"). We pinned 1.0.271 and then 1.0.276 (4d48ecaa, a Dependabot bump), so every review
  since that bump has run in auto mode. The action logs its SDK options without `extraArgs`, so no log shows the
  mode.
- **What it did.** All six claude review runs on troupe-run/claude-plugins#1 (47765558430 to 47767776052) logged
  `permission_denials_count: 0` and `No tool call was refused.`. Their summaries report running `uv run
  scripts/check.py` and `python3 -m unittest test_catalogue`, with a failure that only the `.claude-pr/` copies
  explain (12 skills found, 6 expected; #527).
- **How the action parses `claude_args`** (`base-action/src/parse-sdk-options.ts`): each flag other than the
  accumulating tool lists is one key in a record, and a later value overwrites an earlier one. `lastPermissionMode`
  reads the last one. The action's `--permission-mode auto` and our `--permission-mode dontAsk` therefore leave
  `dontAsk`, and the auto-mode fallback (`fallbackPermissionMode`, tag mode only) isn't set.

## Goals / Non-Goals

**Goals:**
- The review runs in a mode that refuses whatever isn't listed, set by this workflow, whatever the action defaults to.
- A change that drops, changes or doubles that mode, or adds a `settings` input, fails `scripts/check.py`.
- The prompt says why `.claude-pr/` exists and that it isn't part of the tree.

**Non-Goals:**
- Changing the action's restore of `.claude`, `CLAUDE.md` and the rest, or `RESTORED` and `RESTORED_TO` (#274).
- Letting the review run tests in some safer way. CI's `check` runs them, and the owner chose this (2026-12-07,
  option A on #527).
- Finding out which other calls auto mode approved in earlier reviews. Their execution files went with their runners.

## Decisions

### D1. `--permission-mode dontAsk` in `claude_args`

Add `--permission-mode dontAsk` to the review step's `claude_args`. `dontAsk` refuses any call that isn't
pre-approved by `--allowedTools`, without asking, which is what the fence assumed. The refusal appears in the
execution file's `permission_denials`, so the existing denial report names it (checked by the probe in D4).

**Alternatives rejected:**
- *`default` mode.* With no one to ask, the SDK refuses too. But the action treats a session that reports `default`
  as "auto mode unavailable" in tag mode, and `default` says nothing about intent. `dontAsk` names the behaviour we
  rely on.
- *A `settings` input with `permissions.defaultMode`.* That also stops `defaultsToAutoMode()`, but it adds a second
  input that can carry hooks, environment and other permissions, and the test would have to read JSON inside YAML.
  `claude_args` is already the one place the test reads Claude's limits.
- *Leaving auto mode and telling the review how to run tests without `.claude-pr/`.* That keeps the pull request's
  code running next to the token, and a generic recipe doesn't exist: the review can't move files.

### D2. The test pins exactly one mode

`claude_args()` in the test reads `--permission-mode` as a known flag and returns its values. `action_problems`
fails unless there is exactly one, written `--permission-mode dontAsk` (the `=` form and a second occurrence fail,
since the action keeps only the last). It also fails on a `settings` input: `settings` joins `REFUSED_INPUTS`, with a
comment saying why. Mutation tests in the file's existing style (rewrite the workflow, expect the named problem) cover
dropping the flag, `auto`, `bypassPermissions`, two flags and a `settings` input.

### D3. The prompt says what the review doesn't run and what `.claude-pr/` is

The prompt's opening paragraph is reworded so that it:
- names every path the action restores (the workflow's `RESTORED`): `.claude/`, `CLAUDE.md`, `CLAUDE.local.md`,
  `.mcp.json`, `.claude.json`, `.gitmodules`, `.ripgreprc` and `.husky/`. A test checks the prompt names each entry
  of the plan step's `RESTORED`, so the two can't drift apart.
- says `.claude-pr/` isn't part of the repository's tree. A count or walk of the tree (Grep, Glob) leaves it out. The
  pull request's version of a restored path is read there.
- says the review doesn't run the repository's tests, checks or other code, because CI's `check` does, and its tools
  can't. A review doesn't report a result it didn't see. A claim about what a test does comes from reading it.

The sentences join the test's checked prompt sentences.

### D4. Proving the mode with `claude -p` locally

The development-workflow doc says to probe what the review's tools can reach with `claude -p` locally, never on a
live run. The probe runs the review's flags (`--setting-sources user`, the same `--allowedTools`) in a scratch
directory three ways, asking Claude to run `echo probe` with Bash:
- with `--permission-mode auto`, which shows the cause. Expected: the command runs.
- with `--permission-mode auto --permission-mode dontAsk`, which is the action's order. Expected: it's refused,
  and `permission_denials` lists the `Bash` call.
- with `--permission-mode dontAsk`, where a listed `Read(./**)` is still allowed.

The results go in tasks.md with the CLI version. The first review of this pull request then runs with the new mode,
on its own copy of the workflow. Its log must show either `No tool call was refused.` or a named denial, and its
summary must claim no test run.

## Risks / Trade-offs

- **[A future action version reads the mode differently]** → The test pins our flag, and a Dependabot bump of the
  action is a change reviewed like any other. The scenario "The action changes its default mode" is checked on each
  bump by the review's own log: a denial still gets named.
- **[The review loses a signal it had]** → A local test run was never in its fence, and its reports were sometimes
  wrong (#527). CI's `check` is the required signal in every governed repository.
- **[Delivery]** → `claude-review.yml` is delivered to troupe, website and claude-plugins. Each gets it only through
  a plan the owner approves. Until then their reviews keep auto mode.

## Migration Plan

1. Merge here. The pull request's own review runs with the new mode, as its copy of the workflow is what runs.
2. The owner approves main's plan. It shows one change per target, `.github/workflows/claude-review.yml` in
   **troupe**, **website** and **claude-plugins**, and the delivery commits land.
3. Each target's next review logs its denials as before. Rollback is reverting the commit and delivering again.

## Open Questions

None. The owner chose the approach (2026-12-07, option A on #527).
