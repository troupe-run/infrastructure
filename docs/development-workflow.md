# Development workflow guardrails

Every repository the org builds in enforces this workflow on its own development (spec:
`openspec/specs/development-workflow` in this repository). Today that's `troupe-run/troupe`,
`troupe-run/infrastructure` and `troupe-run/website` (`guard_targets` in `tofu/guard_delivery.tf`). The path every
change takes is in the org's
[contributing guide](https://github.com/troupe-run/.github/blob/main/CONTRIBUTING.md). This page lists what the
guardrails refuse, how an override works, and how the guard reaches each repository.

Four layers enforce the rules. All of them call the same rule functions in `scripts/guard.py`, so they can't
drift apart:

| Layer | Runs | Covers | Can be skipped? |
|---|---|---|---|
| Git hooks: `pre-commit`, `commit-msg` | on every commit, for everyone | the git rules below | yes, `--no-verify` (it's your machine) |
| Git hook: `pre-push` | on every push, any branch | every commit being pushed is a Conventional Commit with no markup in its release-notes text, and changes no protocol schema under a type that releases nothing | yes, `--no-verify` |
| Claude Code hooks (`.claude/settings.json`) | before an agent's tool call | the Claude rules below, including refusing `--no-verify` | no, for an agent following `CLAUDE.md` |
| The `guard` GitHub check (`.github/workflows/guard.yml`) | on every push to every branch but a merge queue's (`gh-readonly-queue/...`), every pull request, re-run when its title or description is edited, and every merge group, which it judges as a push to `main` (merge-queue design D3) | commit messages, schema changes' commit types, a pull request's title, that a pull request's description closes an issue (`pr-closes-issue`, release-please's exempt), the branch-change match, archived tasks, OpenSpec's strict validation (`openspec-strict`), and, in troupe, the capability labels its specs name (`capability-label`), and that no issue a pull request closes is blocked by an open issue (`blocked-by`, re-checked in each merge group) | no: it's a required check, so a pull request can't merge while it's red (`tofu/required-checks.json`) |

**Claude's review isn't one of them.** `.github/workflows/claude-review.yml` posts Claude's findings on each member's
pull request. The review job isn't a required check, it can't approve or request changes, and its run can only read
the code, comment, and resolve its own must-fix conversations (spec: pr-review). What is required is its last job,
`claude review completed`: a pull request can't merge until the review of its head has completed and read the changed
code it was given (see "Claude's review" below). Bots' and forks' pull requests aren't reviewed, and the check passes for them. What it found is enforced by GitHub, not by its run: see "Claude's
review" below. It doesn't load the repository's Claude Code settings, so the guard's hooks don't run
in it: they're written for an agent in your terminal, and would widen what the review can do (spec: pr-review). Its
session's output stays hidden. Only a tool call Claude was refused is named in the run's log, as a warning, so the
cause can be traced (spec: pr-review, #161).

**The git hooks are on by default.** Git never runs hooks from a fresh clone, so the repository's own tooling turns
them on: running `uv run scripts/check.py` does it, and so does starting a Claude Code session. Each says so when it
does. You can also run `git config core.hooksPath .githooks` yourself. Git only runs a hook that is executable, so
both also name any hook in `.githooks/` that isn't: git skips it. That's a notice, not a refusal. A delivered hook is
fixed in `troupe-run/infrastructure`, whose next plan sets its mode; don't change it in the clone. Git for Windows runs
a hook whatever its mode, so nothing is reported there.

**GitHub can't reject a non-conforming push on our plan, or on GitHub Team.** We tested this on 2026-10-11. A
commit-message ruleset is accepted, but not enforced, on Free (`troupe-run`) and on Team (`hpsgd`, public and
private repositories), although Team did enforce a branch-deletion rule in the same repository. Metadata rules need
GitHub Enterprise, so moving the project or upgrading to Team wouldn't help. So a bad message can still
reach a branch. The `guard` check goes red within a minute of the push, and a pull request can't merge while it's
red. Fix it before anyone builds on the branch. After a force push, the check's clone doesn't hold the tip the push
replaced, so it judges the branch from where it left `main`, as for a first push, and says so.

Every refusal names its rule and its fix:

```
guard: commit-on-main: commits aren't made on main; work reaches main through a pull request.
  fix: Create a branch named after the OpenSpec change: git switch -c <change-name>
```

## Claude's review

Every finding Claude's review posts is a conversation on the lines it's about, and its first line names its tier,
which says who resolves it (spec: pr-review; review-findings-by-severity design D1):

| Tier | What it is | Who resolves it |
| --- | --- | --- |
| `**must-fix** · …` | someone other than the author should check the fix before it merges: wrong behaviour, lost data, a weakened fence, a missing or overclaiming test, a ticked task with nothing behind it, or the issue's "Done when" not met. Unsure between must-fix and nit means must-fix | the review, on its next run, once the problem is gone or the author's reply convinces it; a dispute that's still open after that goes to the owner |
| `**nit** · …` | the worst outcome of leaving it is a reader briefly misled, or untidy code | the author, after replying with what it did: fixed it, raised a follow-up issue, or not worth it and why; or the review, on the run for the push that fixed it (review-resolves-fixed-nits design D1) |
| `**decision** · …` | a choice the change's design doesn't settle, that's hard to reverse or reaches beyond the pull request | the owner |

A conversation's tier is the latest label the review gave in it: only the review re-tiers, by replying with a new label
and its reason. A label in anyone else's reply counts for nothing.

**A commit SHA a rebase removed isn't a finding.** Pull requests merge by rebase, which rewrites every SHA, so no SHA
cited in a change survives the merge. The review doesn't flag a cited SHA that names no commit on the branch, so a SHA
in a task's evidence needn't be re-cited after a rebase. A ticked task's code and verification are still checked, and
a CI run id it cites still counts (spec: pr-review; review-rebased-shas design D1, D4).

**The review runs on each push and on each reply to one of its must-fixes.** When someone with write access replies in
an open must-fix the review opened, a review starts and judges the reply with the rest, so a must-fix answered with a
reply alone needs no push. A reply to a nit or a decision starts none, since a reply doesn't change what the review
does with either, so replying to each nit before resolving it costs no review. A nit fixed by a push needs no reply or
resolve: the review of that push sees the fix and resolves it. Only a nit answered without a fix, or one that review
leaves open, is the author's to resolve. Nor do a bot's comment, an outside user's, a reply in a
person's conversation or a resolved one, a comment that opens a conversation, or an edit. A newer push or reply cancels
a review still running for the pull request. If a reply's run fails, re-run it (`gh run rerun <id>`, which the guard
allows, or "Re-run jobs" on GitHub): each job reads the conversations afresh, so the reply is judged.

**Reply to a must-fix only when it needs a discussion.** A must-fix fixed by a push needs no reply: the push's review
sees the fix and resolves the conversation itself, so "fixed" adds nothing, and posted while that review is running it
cancels it (see below). Reply when the answer isn't in the code: "this isn't a bug, because…". When a change needs both
a reply and a push, reply first, then push: the push's review reads the reply with everything else (owner, 2026-11-01;
review-completed-check design D4).

**A pull request can't merge until the review of its head has completed** (spec: pr-review; review-completed-check
design D2 to D4, #242). The required check `claude review completed` passes when a push's review and its resolving job
succeeded, and fails when either was cancelled or failed. "Nothing open" after a review that never finished isn't a
clean review. Its message names the run to re-run with `gh run rerun <id>`. Only a push's run counts for it: GitHub
ignores a reply's run, so a reply whose review cancels a push's review still running leaves the check failed even after
the reply's review completes. Re-run the push's run that the check names; that review judges the reply too. A review
that fails because the Claude token expired fails it too, until the token is renewed and the run re-run
([oob/README.md](../oob/README.md#the-review-app-and-the-claude-token-set-up-by-hand)).

**A passing review means the review read the code; it doesn't mean the code is right** (spec: pr-review;
review-covers-the-diff design D2 to D4, #268; review-coverage-floor, #282; review-splits-large-prs, #279). Before
Claude starts, the run's plan job lists every changed file and what must be read for it: an added file whole, a
modified or renamed file whole and its diff, and a deleted file's diff. Lockfiles (`uv.lock`, `package-lock.json`,
`.terraform.lock.hcl`), OpenTofu's state and binary files need nothing. Every other file has a kind:

- **Source and test** must be read in full: every file the two kinds below don't name, including JSON that
  configures something (`package.json`, `tsconfig*.json`, `deno.json`, `composer.json`, and any file under
  `.github/` or `tofu/`).
- **Prose** is asked for, and reported when it isn't read: Markdown and text, SVG, licence files and anything under
  `openspec/`.
- **Data** is listed, and left to the code and tests that use it (decision #278): JSON and recorded streams and tables
  (`.json`, `.jsonl`, `.ndjson`, `.csv`, `.tsv`), and files with no suffix in a `fixtures/` directory. A data file
  that no file outside `openspec/`, other than data, names by its name or its folder's is read as source and test,
  since nothing uses it.

**A large pull request's reading is split across sessions** (review-splits-large-prs design D1 to D10). The source and
test files are split into parts of at most 100 Reads, about what one session reliably reads, up to three parts, and each
part is read by its own session, all at once. Past 300 Reads the parts grow rather than add sessions, which bounds what
one run spends. The first part's session also reads the prose and does the checks of the whole pull request. Once the
sessions finish, the run works out what they read together, from the action's record of each session's tool calls, never
from what Claude says. Any source or test file that wasn't read in full goes to a follow-up session, and what that
leaves to a second follow-up; there's no third. Each session posts its findings inline, and the review's one summary
comment, from its report job, holds every session's summary and what was read. So several `claude review (...)` jobs in
a run are one review. The run's summary shows a table of each file, its kind, and whether it was read in full, in part
or not at all.

`claude review completed` fails when, after the follow-ups, a changed source or test file wasn't read in full, naming
each, or when what was read couldn't be measured. Prose that wasn't read in full is named in a warning on the check,
which still passes. A pull request that changes no source or test file passes once its review completes. So when the
check passes, the review of the head finished, and its sessions together read every changed source and test file in
full. It doesn't mean the code has no bugs, that the review checked the callers of what changed, that it read the
prose or the data, or that the owner's review can be skipped. The prompt asks the review to search for and read the
uses of each changed name, and the run's summary lists the searches it made and the unchanged files it read, but
that's reported, not required. Each session's summary names the files on its list that it says it didn't read in full.
That's Claude's own account; the check's warning and the table are what was measured. When the check passes with a
warning, it has passed: act on the findings as usual, and mark the pull request ready once nothing is open. The
warning stays on the run for the owner to see. When the check fails for coverage, the pull request hasn't been
reviewed: don't mark it ready. Re-run the run it names, since its sessions may read more on another try, or ask the
owner, who may review it by hand and bypass the rules. Until #280 carries coverage across a pull request's runs, each
run reads all of the code again. The review's model is the `CLAUDE_REVIEW_MODEL` variable, declared once in
`tofu/review.tf`.

**A pull request opens as a draft, and is marked ready once its review is clean** (spec: development-workflow, "A
pull request opens as a draft and is marked ready once its review is clean"). Open it with `gh pr create --draft`.
Claude's review runs on a draft as on any pull request, but CI's `check` and guard-tests legs don't, and neither does
the plan: both wait for the pull request to be marked ready, so they don't run on code the review is about to change
(spec: ci-apply). Act on the review's findings, and once the review of the last push has completed (its
`claude review completed` check passed) and leaves no must-fix or decision open, mark it ready with `gh pr ready <n>`. That runs the legs and asks the owner to approve the plan. It starts no
review: that head was reviewed when it was pushed. It's a documented step, not a guard rule. Marking ready early only
costs runs, because a draft can't merge or join the queue, and the ruleset refuses a merge while any conversation is
open.

**Before the change is archived**, the session that owns it waits for the review of its last push and acts on each
finding by its tier (spec: development-workflow, "Review findings are acted on before a change is archived"). The `main`
ruleset refuses a merge, and the merge queue, while any conversation is unresolved (spec: rulesets), and the owner
merges only once every conversation is resolved: `gh pr merge` on a blocked pull request turns on auto-merge instead
of refusing.

**Replying in a conversation** has one way, since `gh` has no command for it: a review comment in reply to the
conversation's first comment, `gh api -X POST repos/<owner>/<repo>/pulls/<n>/comments -F in_reply_to=<comment id> -f
body=...`. A top-level `gh pr comment` isn't in the conversation. The `.../comments/<id>/replies` endpoint and GraphQL's
`addPullRequestReviewThreadReply` are refused, and the refusal names the allowed command, filled in from the
`.../replies` endpoint when that's what was sent.

**Resolving a nit** is the one GraphQL mutation an agent may send (spec: development-workflow, "An agent resolves only a
nit"; `GH_MUTATIONS_CONDITIONAL` in `scripts/guard.py`): `gh` and GitHub's REST API have no way to resolve a
conversation. The guard allows `resolveReviewThread` only for one conversation per command, named in the query
(`threadId: "PRRT_..."`) or by a `-f` field, written out: the guard reads the command's text, not the shell's values, so
an id passed through a shell variable or substitution (`"$TID"`, `$(...)`) is refused before any lookup, with a fix that
says to write it out. It allows it after it has read the conversation from GitHub with your `gh` login: the review
(`troupe-run-review`, a Bot) opened it, and the review's latest label among its last 100 comments is nit. A must-fix, a
decision, an unlabelled finding and a person's conversation are refused, and so is a resolve when the read fails or
takes more than 20 seconds. `unresolveReviewThread` is refused: reopening a conversation is the owner's. This is
enforced only here, locally: GitHub can't tell an agent's resolve from the owner's, since they share one login (#47).

**A change to the review tests itself.** `claude-review.yml` runs on `pull_request`, so a pull request that changes it
is reviewed, and resolved, by its own copy. To check a change to the prompt or the resolve job, fix a finding the
review raises on that pull request, and read the next run (#248). `gh run rerun` reuses the old file, so it needs a
new pull request event. Probe what the review's tools can reach with `claude -p` locally, never on a live run, where a
failure could post a real token.

## Rules

| Rule | Layer | Refuses | Fix |
|---|---|---|---|
| `commit-on-main` | git | a commit with `main` checked out | create a branch named after the change |
| `commit-branch-change` | git | a commit on a branch with no matching OpenSpec change (active, or archived on that branch), or on a detached HEAD. On GitHub, a `release-please--` branch is exempt by its name when it lives in a repository whose ruleset lets only the release App create or update those branches (`RELEASE_REPOSITORIES` in `scripts/guard.py`: troupe only). Who authored its commits isn't asked. For a pull request that's its head repository, so a fork's branch is never exempt; a run that names no repository exempts nothing. A Dependabot branch (`dependabot/<ecosystem>/<name>`; another name under `dependabot/` isn't trusted) is exempt on GitHub, on the same terms, in a repository whose ruleset lets only Dependabot create or update those branches (`DEPENDABOT_REPOSITORIES`: troupe, website and this one), and only when every commit changes only dependency files (`package.json`, `package-lock.json`, `pyproject.toml`, `uv.lock`, or a workflow's `uses:` lines, with every other added or removed workflow line counting, whatever it begins with) and its subject is one minor or patch update, or a requirement update whose changed `package.json` and `pyproject.toml` lines move only version numbers, up, by a minor or patch step, or a `Bump X` subject that leaves out its versions, read from at least two agreeing readings (its message's `Bumps` line, the lock files and the manifest lines it changes), with any `update-type` in its message agreeing. A branch with a merge commit is never exempt: Dependabot doesn't make them. Its commits' authors and the pull request's title aren't read. One that fails a condition is refused saying which. A merge group is judged as a push to the branch it lands on, so the queue's own `gh-readonly-queue/...` branch, which matches no change, isn't judged: each pull request in the group passed this rule. That comes from GitHub's `merge_group` event, never from a branch's name, so a branch named like a queue's is judged like any other, and a `merge_group` payload without its base, head and branch fails saying so | propose the change, or switch to its branch; for a Dependabot update that isn't exempt, take it through an OpenSpec change (see "Dependabot pull requests") |
| `commit-message` | git | a first line that isn't a Conventional Commit (`type(scope)!: subject`); `fixup!`, `squash!` and `amend!` are accepted when they name a Conventional Commit subject. It also refuses text release-please's notes parser reads as HTML, in the subject or a `BREAKING CHANGE:` note (which go into release notes): `<!--`, a tag such as `<NAME>`, `Vec<u8>` or `</details>`, or an entity for one (`&lt`, `&#`, `&amp`). After a release pull request merges, release-please parses its body, writes it back and parses it again, so such text drops the notes after it, or whole components (troupe-run/troupe#484). `a < b`, `<=` and an address such as `<a@b.c>` are fine, and the body and trailers aren't judged. The `guard` check applies the same rule to a pull request's title, which becomes the commit message if squash merging is ever turned on | use one of `feat fix docs build ci test refactor perf style chore revert`; write markup without angle brackets or entities (`TROUPE_RUNTIME_{NAME}_MODEL`), since backticks don't protect it |
| `schema-commit-type` | git | a commit that changes, adds, moves or removes a file under `protocol/schemas/` under a type that releases nothing. release-please releases the protocol, and moves the version troupe records for its copy of the schemas, only for `feat`, `fix`, `perf` and `revert`, or a breaking change of any type (`!`, or a `BREAKING CHANGE:` or `BREAKING-CHANGE:` footer). Any other type would ship changed schemas under the old protocol version (#122). The paths are `SCHEMA_PATHS` and the types `RELEASING_TYPES`, both in `scripts/guard.py`. It judges the files the commit contains, including with `git commit -a` or `git commit <path>`, and a fixup by the type of the commit it names. A repository with no `protocol/schemas/` (today, everything but troupe) is never refused. An override excuses the local hook only: the `pre-push` hook and the `guard` check judge each commit again, so a schema change that merges has a releasing type | use `feat`, `fix`, `perf` or `revert` (e.g. `fix(protocol): <what changed>`), or mark it breaking; if the rest of the work shouldn't release, commit the schema change on its own |
| `commit-checks` | git | a commit while tracked files have changes it leaves out, while `scripts/check.py` fails, or while `scripts/check-paths.toml` is malformed. The check runs only what the staged paths need (see below). It judges what the commit contains, including with `git commit -a` or `git commit <path>`, so `-a` goes ahead, and a path commit is refused while another tracked file has an edit, staged or not, that it leaves out, because the check runs on the working tree | stage or stash the changes, or with `git commit <path>` name them too or commit without paths; fix what the check reports, or the declaration |
| `archive-incomplete` | git | a commit that adds an archived change with an unticked task, judged on what the commit contains, including with `git commit -a` or `git commit <path>` | finish and tick every task first |
| `edit-branch-change` | Claude | an Edit, Write, MultiEdit or NotebookEdit to a repository file when the branch has no matching change | switch to, or create, the change's branch |
| `pr-closes-issue` | Claude | `gh pr create` into this repository whose `--body` or `--body-file` doesn't close an issue, or that uses `--fill` or stdin. A `--body` built by the shell (`$VAR`, `$(...)` or backticks, such as `"$(cat <<'EOF' ... EOF)"`) whose own text closes no issue can't be checked before it's sent, and is refused saying so; because the guard sees words after quoting is removed, literal text in single quotes that looks like an expansion gets the same message. Flags are read as gh reads them (`-b'…'`, `-b=…`, `-Fpr.md`, grouped `-db …`, and a flag-like value such as `--title --fill`), and the last body flag wins. The target is named by `--repo`/`-R`, else `GH_REPO`, else it's this repository; a PR into another repository isn't checked, and a target that can't be read, or a clone with no remote, counts as this one. `gh pr create --help` and `-h` go ahead, as help requests (see `gh-allow-list`). The `guard` check applies the same reading to every pull request's description, however it was opened (GitHub's UI, a bot, a session without hooks), and re-runs when it's edited: an empty description fails, and a payload whose description can't be read fails saying so. A release-please pull request is exempt where its branch is exempt from `commit-branch-change`; a Dependabot one isn't | add `Closes #<issue>`, or name the other repository with `--repo`; for a body built by the shell, write it to a file in an earlier command and pass `--body-file` with a literal path. On GitHub, edit the description (`gh pr edit <n> --body-file <file>`, or on GitHub) to add `Closes #<issue>` or `Closes owner/repo#<issue>` |
| `skip-hooks` | Claude | `--no-verify`, `git commit -n`, and setting, unsetting or overriding `core.hooksPath` | fix what the hook reports |
| `command-unparseable` | Claude | a `git` or `gh` command that can't be parsed (for example, unbalanced quotes), or one the guard finds but can't read (see "Which commands the guard reads"): `gh` or `git` given to a program it doesn't know to treat them as data (`xargs`, `sudo`, `find -exec`, `docker`), a program named by an expansion (`$G auth token`, `& $c`), a shell reading its commands from a pipe or here-string, an alias, a `case` inside a substitution, a wrapper option it doesn't know (`env -S`), or commands nested more than 16 deep. A command that never mentions `git` or `gh` isn't refused for this (read-nested-commands, design D5) | run the `git` or `gh` command on its own, as a separate command, not through another program, a variable or a pipe into a shell; for unbalanced quotes, simplify the command |
| `delivered-file` | git | in a repository that receives the guard, a commit that changes a file listed in `.github/guard-delivery.json`, judged on what the commit contains, including with `git commit -a` or `git commit <path>` (the Claude Code hook refuses the edit too, and the `guard` check fails such a commit unless its author is the infrastructure App; one that gets past them shows in the daily plan) | change the file in `troupe-run/infrastructure`, and deliver it from there |
| `owner-only` | Claude | a `gh` command doing what only the owner does, in any repository: merging a pull request (`gh pr merge`, with or without `--admin`, and through the API, GraphQL's `enablePullRequestAutoMerge` and `enqueuePullRequest` included: on a pull request blocked by an open conversation, `gh pr merge` turns on auto-merge, which would land it later without the owner looking again; review-findings-by-severity design D5a), approving or rejecting a deployment, changing a ruleset, branch protection or environment, org and repository administration (secrets, variables, labels, repository settings, Pages, issue types, project definitions, transfers), and the login's credentials (`gh auth token`, `auth status --show-token`, login and logout), and lifting a hold: removing the `hold` label from a pull request or issue (`gh pr edit` or `gh issue edit` with `--remove-label hold`, alone or in a list; `gh api -X DELETE .../issues/<n>/labels/hold` or `.../labels`; or a `gh api -X PATCH` of the issue that sets `labels`, by a field or an `--input` file), since the label is what stops auto-merge for that pull request; adding it is allowed. The throwaway repositories `troupe-run/infra-probe-*`, `spike-*` and `bakeoff-*` are exempt when the command writes their name out, except deleting, archiving, unarchiving or renaming a `spike-*` or `bakeoff-*` record: see "Throwaway repositories". The list is `GH_OWNER_ONLY`, `GH_API_OWNER_ONLY` and `GH_MUTATIONS_OWNER_ONLY` in `scripts/guard.py`. Its help (`gh repo edit --help`) isn't refused: see `gh-allow-list` | ask the owner, or change it in `troupe-run/infrastructure` through a pull request |
| `gh-allow-list` | Claude | any other `gh` command not on the allow-list (reads, and the everyday pull request, issue, comment, sub-issue, project-item and workflow-run writes). Waiting for a pull request's events with `gh event listen`, with any flags (`--timeout`, `--follow`, `--count`, `--subscription`), is a read: it creates or reuses a subscription on the account, which expires after 24 hours and touches no repository (owner, 2026-12-05, #477). `gh event subscription` isn't listed. Refused: an unknown subcommand, an extension, an alias, an unlisted `gh api` write, any GraphQL mutation (each everyday write has one way to do it, its `gh` command: guard-issue-mutations, design D1) but `resolveReviewThread` on a nit (see "Claude's review" above), and a GraphQL query that can't be read before it runs (stdin, or a file not yet written). A throwaway repository's writes are exempt, but not its GraphQL mutations: see "Throwaway repositories". The list is the `GH_*` tables in `scripts/guard.py`, built from the commands agents ran in earlier sessions (refuse-admin-merge, design D4). A request for a built-in command's help goes ahead whatever the command would be refused for: `gh`, one of gh's own groups (`GH_BUILTIN_GROUPS`), words that aren't flags, and `--help` or `-h` as the last word (refuse-substituted-pr-body, design D4). `--help` after a flag, or followed by anything (a redirection included), is judged as the command it is; an extension, an alias and `gh extension exec` aren't help requests. A help request is granted only when the command it asks about is | for a GraphQL mutation, the refusal names it; for a mutation or `gh api` write that has an allowed way, the fix names that way and nothing else: its `gh` command (`updateIssueIssueType` → `gh issue edit <n> --type <name>`), or, for a write `gh` has no command for, its one `gh api` call (a review reply; guard-names-thread-reply-route, design D3); otherwise ask the owner, or add it to the list in `troupe-run/infrastructure`; a read with fields needs `-X GET` |
| `force-push` | Claude | a `git push` that can rewrite a remote branch: `-f`, `--force`, `--mirror`, `--force-if-includes`, a `+` refspec, a short cluster with `f` (`-uf`), or any prefix git reads as one of those (`--forc`), unless it's exactly `git [-C <worktree>] push --force-with-lease=<branch>:<full sha> [--force-if-includes] origin <branch>` (or `origin HEAD:<branch>`). That push is allowed, and granted (see "What the guard grants"), only when all of these hold: `<branch>` is the branch checked out where it runs; `origin` is a repository on github.com; `<branch>` isn't the default branch and GitHub reports no ruleset or branch protection on it, which leaves out release-please's and Dependabot's branches; it has an open pull request from that same repository; and `<sha>` (40 or 64 hex digits) is its tip on GitHub now. A bare `--force-with-lease`, or one naming a ref or a short SHA, is refused: git checks it against `origin/<branch>`, which any fetch quietly brings up to date, so it doesn't prove the agent saw the tip it overwrites. The guard reads the default branch, the tip, the rules and the open pull requests in one GraphQL query through the session's `gh` (`PUSH_TARGET_QUERY`, with `REVIEW_LOOKUP_TIMEOUT_SECONDS`), and only for a push that passed the offline checks; a read that fails refuses the push. An ordinary push isn't judged, and the git hooks don't judge force at all, so the owner's own terminal can still force-push. A deletable throwaway repository (`infra-probe-*`) is exempt; `spike-*` and `bakeoff-*` aren't (worker-force-push) | run the command the refusal gives: the branch and the SHA of `origin/<branch>`, the tip you last fetched, written out (fetch first when there's none). If the tip moved on GitHub, fetch, look at what's new (`git log <sha>..origin/<branch>`) and rebase onto it before leasing the new tip. For the default, a protected or another branch, or one with no open pull request here, ask the owner |
| `openspec-strict` | GitHub | in a repository with an `openspec/` root, a main spec or active change in scope that fails `openspec validate --strict` (#123). For a pull request or a push to a branch other than `main`, the scope is the main specs and active changes its commits change, so a spec it doesn't touch never fails it; it's everything when the commits change `scripts/guard.py` or `.github/workflows/guard.yml` (`OPENSPEC_ALL_PATHS` in `scripts/guard.py`), and on every push to `main`, deliveries included, and every merge group. Archived changes aren't validated. It names each requirement at fault by its name, and fails, rather than passes, when the OpenSpec CLI is missing, runs over `OPENSPEC_TIMEOUT_SECONDS`, or prints a result the guard can't read. The CLI is the version `.github/workflows/guard.yml` pins (`OPENSPEC_VERSION`); see "Moving the OpenSpec version". Checked only on GitHub, so it isn't overridable | run the command the refusal gives, with the version it names, and fix what it reports; for a long requirement, move examples into scenarios, or split it |
| `capability-label` | GitHub | in troupe only (`CAPABILITY_REPOSITORIES` in `scripts/guard.py`, judged by the repository the run is in, so a fork's pull request into troupe is judged too), a spec in scope whose Purpose doesn't start with a `Capability:` line, has a malformed one, or names a label that `tofu/labels/troupe.json` on this repository's `main` doesn't declare (#153). The specs judged are the main specs the commits change, which is how an existing spec's labels change, and each delta in an active change the commits change whose spec doesn't exist yet, whose Purpose becomes the new spec's. A delta for a spec that exists isn't read: OpenSpec ignores its Purpose. The scope is everything in the same cases as `openspec-strict`. The labels are read over the network, from GitHub's contents API at `main`, with the run's token (sent to that API only, never on to a redirect), so a label is found as soon as its pull request merges; the read is skipped when no spec is in scope, and a read that fails or returns something other than a list of labels fails the rule, rather than passing it. Checked only on GitHub, so it isn't overridable, and the local hooks, which work offline, don't run it | for an undeclared label, add it as [a standard change](standard-changes.md#a-capability-label): open the label's sub-issue under the needing issue's Epic, then re-run the check once its pull request merges; or name a declared label. For a missing or malformed line, start the Purpose with ``Capability: `cap:<name>`, `cap:<name>` ``: for a proposed spec, at the top of its delta's `## Purpose` |
| `blocked-by` | GitHub | a pull request that closes an issue blocked by an issue that's still open, in any repository (#275). The closed issues are read from the description as `pr-closes-issue` reads them, a bare `#n` being in the repository the run is in. A release pull request is exempt, as from `pr-closes-issue`: its body is release-please's changelog. Every open blocker counts, whatever its type. In a merge group, the pull request is the one the group's branch names (`gh-readonly-queue/main/pr-<n>-<sha>`), and its description is read again, so a blocker reopened after the pull request's own check still stops the merge. Reading GitHub's `dependencies/blocked_by` with the run's token (`issues: read`, `pull-requests: read` in `guard.yml`; the repositories are public, so it reads any of them), and a read that fails, or a closed issue that doesn't exist, fails the rule rather than passing it. A blocker closing doesn't re-run the check: re-run it (`gh run rerun <id>`), and the merge group checks again anyway. Checked only on GitHub, so it isn't overridable | merge the blocker first, or remove the blocked-by link if it was set wrongly, then re-run the check |
| `guard-tamper` | Claude | running the override command, naming a path in the override directory, or editing under `.git/`. **No override unlocks this rule.** Any word without spaces that contains `troupe-guard` counts, so a scratch file named `troupe-guard.py` is refused too (owner, 2026-10-13: the rule stays broad) | ask the owner; for a scratch file, name it otherwise |

## Which commands the guard reads

Every Claude rule reaches every `git` and `gh` command a Bash or PowerShell command would run, wherever it sits, and
decides it as it would the same command run on its own: the same rule, message and fix (read-nested-commands). So
`out=$(gh repo delete troupe-run/x --yes)` is refused as `owner-only`, and `x=$(git commit --no-verify -m 'fix: x')`
as `skip-hooks`, while `git log $(git merge-base main HEAD)..HEAD` goes ahead. The reader is `read_shell` in
`scripts/guard.py`, and its tests check what it reads against what bash, zsh and PowerShell really run.

- **Bash and zsh (the Bash tool):** command substitution (`$(...)` and backticks, in or out of double quotes, nested
  to any depth), process substitution (`<(...)`, `>(...)`, zsh's `=(...)`), `${...}` and arithmetic, a heredoc whose
  body the shell expands, subshells and `{ ...; }` groups, loop, conditional and function bodies, `!`, leading
  assignments and redirections, the wrappers in `SHELL_WRAPPERS` (`time`, `command`, `builtin`, `exec`, `env`,
  `nice`, `nohup`, `timeout`, zsh's `noglob` and `nocorrect`), the `-c` string of `bash`, `sh`, `zsh`, `dash` and
  `ksh`, `eval`'s words, and a heredoc a shell runs as its script.
- **PowerShell (the PowerShell tool):** subexpressions (`$(...)`, `@(...)`, `(...)`), script blocks (`{ ... }`),
  expandable strings and here-strings (`"..."`, `@"..."@`; a backtick is an escape), the `&` and `.` call operators,
  assignments, the command strings of `Invoke-Expression` and `iex`, `pwsh` and `powershell` (`-Command`, and
  `-EncodedCommand` decoded), and `cmd /c`.
- **Words that only name `git` or `gh`** aren't refused: the programs in `DATA_PROGRAMS` (`echo`, `printf`, `which`,
  `type`, `grep`, `rg`, `man`, `for … in`, …), `command -v`, and in PowerShell those in `POWERSHELL_DATA_PROGRAMS`
  (`Write-Output`, `Get-Command`, `Select-String`, PowerShell's keywords). To add one, change the table by pull
  request: a program earns a place only if no option of it runs a word it's given.
- **What the guard can't read** is refused under `command-unparseable` when the command mentions `git` or `gh`; see
  its row.
- **Out of reach:** commands that programs and scripts run themselves (`bash script.sh`, `uv run scripts/check.py`,
  `make`, Python's `subprocess`, a git alias starting with `!`, `source`), and a program's name hidden on purpose,
  such as `$'\x67h'`. These are under "Known gaps".

## Throwaway repositories

A throwaway repository is one nothing depends on, for testing GitHub's behaviour (#217). The guard exempts it from
`owner-only` and `gh-allow-list` by its name in `troupe-run`:

- **`troupe-run/infra-probe-*`** is a probe, to delete when it's done. Name test repositories this way.
- **`troupe-run/spike-*` and `troupe-run/bakeoff-*`** are records that are kept. Everything below applies to them
  too, except that deleting, archiving, unarchiving or renaming one is the owner's.

In one, an agent may do whatever the probe needs, with the usual command for each:

- **Create it:** `gh repo create troupe-run/infra-probe-x --public --add-readme`.
- **Configure it:** `gh repo edit troupe-run/infra-probe-x ...`, a `gh api` REST write such as
  `gh api -X PATCH repos/troupe-run/infra-probe-x -F has_pull_requests=false`, rulesets
  (`gh api -X POST repos/troupe-run/infra-probe-x/rulesets --input r.json`), secrets, variables and labels.
- **Push to it:** a `git push` from a scratch clone, or `gh api` writes to its `git/refs` and `contents/<file>`.
- **Work in it:** open, merge (`--admin` too) and close pull requests and issues. A `gh pr create` into a probe isn't
  checked for a closing reference (`pr-closes-issue` checks only pull requests into this repository).
- **Delete it:** `gh repo delete troupe-run/infra-probe-x --yes`, for `infra-probe-*` only.
- **Force-push to it:** any `git push` that rewrites a branch, when the push's remote is an `infra-probe-*`
  repository. A `spike-*` or `bakeoff-*` repository is a record, so a force-push there is judged as anywhere else
  (`force-push`).

What isn't exempt, even in a throwaway repository:

- **A name the command doesn't write out.** The repository has to be named by `-R`/`--repo`, `GH_REPO=` before the
  command, `gh repo`'s positional, or a `gh api` `repos/<owner>/<name>` endpoint, with no `$` or backtick in it. A
  name built by the shell (`P=infra-probe-x; gh repo create troupe-run/$P`) can't be shown to be a throwaway one, so
  it's judged as a live repository, and the refusal says so (probe-repositories, design D1).
- **GraphQL mutations.** A mutation names a node ID, not a repository, so `updateRepository` is refused as it is
  anywhere. Use `gh repo edit`, or the REST call where `gh` has no flag: each write has one way (#30, and
  probe-repositories design D2).
- **The login's credentials, extensions and aliases:** `gh auth token` and
  `gh my-extension -R troupe-run/infra-probe-x` are refused, as they are anywhere.
- **Installing the App on it**, which a ruleset needs before it can name the App as a bypass actor, is the owner's.

Probing tips:

- **Make it public.** On GitHub Free, a private repository's rulesets aren't enforced.
- **A ruleset whose only bypass is GitHub Actions** (integration 15368) needs no App installed; one naming one of our
  Apps needs the owner to install it first.
- **A merge queue** only takes a pull request from `gh pr merge --rebase` once auto-merge is on
  (`gh repo edit --enable-auto-merge`). `gh release create --target` needs the full SHA.
- **release-please** can be dry-run with no App: `npx release-please@<version> release-pr --dry-run` in a workflow with
  a read-only `GITHUB_TOKEN`; give the components real `vX` releases so the bump shows.
- **Schedules** in a new repository didn't start within 98 minutes, not even a trivial one, so don't probe schedules
  with one.

## What a commit runs

Before a commit, the guard runs `scripts/check.py`, the same check CI runs. Here the full check takes about 2-3
minutes on macOS, nearly all of it the tests, which run in 4 worker processes (`TEST_WORKERS` in `scripts/check.py`):
136 seconds at a load of 10-15 (measured 2026-11-16), against 564 seconds in one process. A fresh clone adds a
one-time dependency and provider download. Whatever runs is announced before it starts, its output streams as it runs,
and it's stopped and the commit refused after 10 minutes (`CHECK_TIMEOUT_SECONDS` in `scripts/guard.py`).

For agents: Claude Code stops a foreground command after 600 seconds, the same as the guard's limit. A commit whose
check can take minutes (troupe's full check takes about 7 minutes, and longer under load, troupe#587) is run with
`run_in_background`. Otherwise a check that reaches the limit is killed by the tool at the same moment as the guard
stops it, and the guard's message saying why the commit was refused is lost (#459).

Here the check's gates are ruff, `ruff format --check`, `mypy --strict`, `mypy --platform win32` over the Python files
`tofu/guard_delivery.tf` delivers (troupe's and website's checks run on Windows, and this repository's Windows legs run
only the guard's tests, so a POSIX-only use in a delivered file is caught here: #369), the tests, `tofu fmt -check`,
`tofu validate` and `tflint` (rules in `.tflint.hcl`). CI always runs `tflint`; a local check on a machine without it
says the gate is skipped and how to install it, and runs the rest (lint-mutation design D2).

A repository can say that some paths need less than the full check, in `scripts/check-paths.toml`. The file is the
repository's own and isn't delivered, because what its tests read is its own knowledge:

```toml
version = 1

[skip]          # no test reads these
paths = ["openspec/**"]

[scopes.docs]   # only the tests tagged `docs` read these
paths = ["docs/**", "plugins/runner-scripted/README.md"]

[scopes.vcs_git]  # a package; its suite and the core suite reach it
paths = ["packages/troupe-vcs-git/src/**", "packages/troupe-vcs-git/tests/**"]
tests = ["packages/troupe-vcs-git/tests/**", "packages/troupe/tests/**"]
```

- **Entries** are an exact path (`plugins/runner-scripted/README.md`) or a directory and everything under it
  (`docs/**`). No other wildcard is accepted.
- **Scopes may overlap.** A path in two scopes runs both. A path can't be both skipped and in a scope.
- **A scope's `tests`**, if it has one, lists the test directories it runs, each written `dir/**`. Every test under
  one counts as tagged with the scope (below). The list can't be empty or name a file, and `[skip]` has none.
- **Scope names** match `[a-z][a-z0-9_]*`, so each is a valid tag in any test runner. `none` and `full` are reserved.
- **Anything else is malformed**, and refuses the commit, naming the file, the problem and the fix. That includes
  other keys or tables, another `version`, and the bad entries above. A malformed file is never treated as missing.

The guard lists the staged paths with rename detection off, so a file moved from `src/` into `openspec/` counts by
both names. Then:

| Staged paths | What runs |
|---|---|
| all skipped | nothing; the guard says `only openspec/** is staged; the check is skipped (scripts/check-paths.toml).` |
| all skipped or in scopes | `scripts/check.py --scope <a> --scope <b>`, for every scope a path is in, sorted |
| any path in no group, none at all, or `scripts/check-paths.toml` itself | the full check |

With no `scripts/check-paths.toml`, every commit runs the full check. A commit that changes the declaration always
runs the full check, so it can't widen itself and benefit in the same commit. This repository skips `openspec/**`,
and scopes its declarations (`dns`, `milestones`, `labels`), its OpenTofu configuration (`tofu`), its docs (`docs`)
and its out-of-band declarations (`oob`).

**CI gets the same answer from the same code.** A workflow pipes the changed paths into `check-scope`:

```bash
git diff --name-only --no-renames "$BASE...$HEAD" \
  | uv run --no-config --no-project --python 3.14 scripts/guard.py check-scope >> "$GITHUB_OUTPUT"
```

It prints two lines:

| Decision | Output |
|---|---|
| nothing | `scope=none` and `check-args=` |
| scopes | `scope=api,docs` and `check-args=--scope api --scope docs` |
| full | `scope=full` and `check-args=` |

A job reports success when `scope` is `none`, and otherwise runs `uv run scripts/check.py <check-args>`. That keeps
a required check reporting even when nothing needs to run, which `paths-ignore` wouldn't. A malformed declaration
fails the step, prints the same message as the commit hook, and prints no answer. CI still decides two things for
itself: the base to compare against, and what to do when it can't work one out (a new branch, a force push, a shallow
history). Then it passes no paths, and the answer is `full`.

This repository's `ci.yml` asks in a `changes` job on each pull request. `check` is skipped (which counts as passed)
on `none`, runs `check.py` with the scopes it's given, and runs the full check when `changes` failed. The same job asks
`scripts/guard_tests_needed.py` whether the guard's tests must run on every OS and Python: only when a pull request
changes what they depend on (the guard's files, its tests, the declaration, the Python project or `ci.yml`). One
`guard tests` job reports for those legs, run or skipped. A draft runs neither until it's marked ready. A merge queue
runs everything on the commit it tests, and a push to `main` runs everything again only when the queue didn't pass
that exact commit (`scripts/queue_passed.py`; spec: ci-apply).

### A scope is a test tag

The guard passes scope names and doesn't know what they run. A repository that declares a scope makes its `check.py`
keep this contract, whatever language it's in:

- **Every gate still runs.** Linters, type checkers and `tofu validate` take seconds, so a scope can't skip a lint
  error. Only the tests, the slow part, are narrowed.
- **The tests narrow to those tagged with any of the scopes.**
- **A scope the declaration doesn't list is refused**, before any gate runs, naming the scope and the file.
- **A scope no test is tagged with passes**, after every other gate, and says there was nothing to test. The tag
  check below makes that safe: a test that read the scope's paths without the tag would fail the next full run. (pytest
  exits 5 when `-m` selects nothing, and this repository's `check.py` reads that as a pass, only in a scoped run.)

With pytest, the tag is a marker named for the scope: `@pytest.mark.docs` on a test, or `pytestmark = pytest.mark.docs`
on a module. `check.py` runs `pytest -m "api or docs"`, built by `guard.marker_expression`. This repository's
`check.py` takes `--scope` too, for the scopes above.

**Or the declaration tags whole directories.** Every test whose file is under one of a scope's `tests` directories
counts as tagged with it, for `-m` and for the tag check below, as if the marker were written on it. `guard_pytest`
adds the marker as the tests are collected, before `-m` selects, so a `--scope` run selects the same tests serially
and under pytest-xdist (`-n`), and no `check.py` changes. That's for selecting whole suites, such as a package's and
those that reach it, without a `pytestmark` in every module.

A `tests` entry that no collected test is under fails the run, so a renamed directory can't quietly stop a suite
running: a test named `scripts/check-paths.toml::scopes.<name>.tests[<i>]` fails, naming the scope, the entry and the
fix. It carries the scope's marker, so the scope's own run fails too, rather than passing with nothing to test. A
run given no paths (the full check, or any `--scope`) checks every entry. A run given paths checks only the entries
inside them, so running one file or one suite never fails for another. A run selecting a different scope doesn't
fail for it either; the full run does. The rule is `guard.directory_tags` and `guard.unmatched_tests`.

**Every test run checks the tags.** A test fails if it reads a file under a scope's paths without that scope's tag,
or reads a skipped path at all. The message names the test, the file and the tag to add. So a new test that reads
`docs/` can't be left out of the `docs` scope unnoticed: the next full run fails it. For pytest, the check is the
delivered plugin `scripts/guard_pytest.py`, loaded from the pytest configuration in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
pythonpath = ["scripts"]                  # wherever the repository keeps it on the path
addopts = ["-p", "guard_pytest"]
```

It registers each declared scope as a marker, so `--strict-markers` accepts them and the declaration is the one
list. It records each test's file reads through Python's `open` audit event, counting only files inside the
repository. A file opened while a module is collected (its imports, a module-level read, parameters built from a
file) counts for that module's tests only, whether the run is given no arguments, paths or node ids, with or without
xdist. Reads made by a subprocess the test starts aren't seen. A scope whose tests read that way keeps its tags
by hand, and its comment in `scripts/check-paths.toml` should say so.

The rule itself is `guard.tag_violations`, which takes plain data: a test's id, its tags and the files it read.
Another runner, such as vitest, follows the same contract with its own adapter that collects that data.

## A job that never got a runner

Sometimes GitHub can't get a hosted runner for a job. It then cancels the job after 15 minutes or more, with the
annotation "The job was not acquired by Runner of type hosted even after multiple attempts". The job's run turns red
as if a test had failed. So far this has happened on macOS, but the rule below applies to every OS and every workflow
in every governed repository (spec: runner-capacity; #454).

A job counts as **never started** only when all four of these hold:

- it's cancelled;
- it has no runner;
- it ran no steps;
- it carries that annotation.

A job cancelled by a newer push ("Canceling since a higher priority waiting request") also has no runner and no
steps, but doesn't count. Nor does a run cancelled before its matrix expanded. `scripts/runner_capacity.py` holds the
rule, and is delivered with the guard.

- **Checks that judge other jobs name it.** Such a check calls `runner_capacity.py legs` before deciding (here,
  `guard tests`). The check prints "<job>: no runner (GitHub capacity), not a test failure", and says what happens
  next. It still fails, because the job wasn't tested.
- **The run is re-run automatically.** `.github/workflows/rerun-capacity.yml`, also delivered, judges every other
  workflow's run that didn't pass. It re-runs the failed jobs when all of these hold:
  - every failure in the run is a job that never started, or a check that named one;
  - the run is on attempt 1 or 2. That makes 3 attempts in all, so a third failure needs
    `gh run rerun <id> -R <repo> --failed` by hand;
  - no newer run of that workflow exists for the branch.

  Its job summary says what it decided, and why. A run Dependabot started is skipped: GitHub gives this workflow a
  read-only token for one, so it's re-run by hand. A check that failed without naming the job, such as an aggregate
  that doesn't call `legs` yet, blocks the re-run, so the run stays red as before.
- **The merge queue isn't re-run.** By the time a merge-queue run fails, GitHub has already removed the pull request
  from the queue, and re-running the run doesn't put it back. When a queue run's only failures are jobs that never
  started, the pull request gets a comment saying it was dropped for runner capacity, not a test failure, and giving
  `gh pr merge <n> -R <repo> --auto --rebase`. Re-queuing it stays the owner's act: nothing enqueues a pull request
  automatically.

## The merge gates

Besides its linters and tests, every governed repository's check runs four gates, decided in #321 and #271 and
specified in the `quality-gates` spec. Their measures are `scripts/quality_gates.py` (with the audit in
`scripts/quality_audit.py`), delivered from here with the guard's files, so troupe, website and this repository
measure alike. Their thresholds are each repository's own, in `quality-gates.toml` at its root, which isn't delivered
and is read strictly: a misspelt key or a missing file fails the check rather than switching a gate off.

| Gate | What fails | Where it runs |
|---|---|---|
| complexity | a function the change adds or edits whose cyclomatic complexity (lizard) is above `[complexity] block_above` and is new or higher than before | every check, local and CI |
| size | a file the change adds or changes that is above `[size] block_above` bytes (or its own ceiling in `[size.allow]`) and is new or larger than before; above `warn_above` it's only noted | every check, local and CI, where `[size]` is declared |
| coverage | a package whose branch coverage is below its `baseline` by more than `tolerance`, or below `floor` with no baseline; a source file in no package | CI's coverage leg only, in the repositories that get coverage and mutation testing |
| audit | a changed lock file with an advisory whose severity is in `[audit] block` (or unknown) and that has a fix | CI's coverage leg only |

- **Complexity** judges the work against where it left `origin/main` locally (staged, unstaged and new files
  included), or the base CI names. Existing complex functions can be edited, but not made more complex: split them
  first. Tests and generated code are excluded in each repository's config.
- **Size** keeps each file short enough for a review to read whole: Claude's review reads every changed file, and one
  Read holds about 25,000 tokens (#271). The owner set the limits on 2026-11-19: noted above 32 KiB, blocked above
  48 KiB. A file already over the limit is listed in `[size.allow]` with its own ceiling, its size then plus 16 KiB,
  and has an issue to split it; an entry for a file that's back under the limit fails the check, so the list only
  shrinks. Fixtures, archived changes, lock files and binary files aren't measured, and CRLF counts as LF. The fix
  when it fails: split the file. `[size]` is optional until troupe and website declare it.
- **Delivered files are left out by the gates themselves.** The complexity, size and coverage gates read the
  repository's `.github/guard-delivery.json` and skip the files it names, which are measured here, at their source
  (#333); the audit works from lock files and doesn't read it. A repository writes no pattern for them in
  `quality-gates.toml` or its coverage settings. A list that can't be read fails the gate rather than counting as
  empty.
- **Coverage applies only to the repositories that get mutation testing too**: those `scripts/mutation.json`'s
  `repositories` names (owner, 2026-11-18, #332; see "Mutation testing" below). Only they declare `[coverage]`;
  the rest leave it out, and their coverage leg says coverage isn't measured there. Today that's troupe alone, so this
  repository has no `[coverage]`, and a test fails if its table and the list disagree.
- **Coverage is never measured locally**, not even on request (owner, 2026-11-18). CI's coverage leg sets
  `QUALITY_GATES_LEG=true`, and `check.py` refuses that variable outside GitHub Actions. Here the leg is the `check`
  job, on Linux with Python 3.15, which runs the audit. Where coverage is measured, the leg prints every package's
  measurement against its baseline. When a package has risen, the check says so; raise its `baseline` by hand in a
  pull request. A baseline never moves by itself, and lowering one shows in the diff.
- **The audit** runs only when a lock file changed. Severity comes from OSV (pip-audit doesn't give it) or npm. A
  network failure fails the leg rather than passing it. Everything else, any severity, with or without a fix, goes in
  the weekly "Dependency advisories" issue (`.github/workflows/dependency-report.yml`), which is opened, updated and
  closed by itself, and put on the board.

## Auto-merge

A pull request that passes the safe-PR rule, decided in #319, is queued for merge without the owner, by the
`troupe-run-merge` App. The rule is specified in the `auto-merge` spec, and `.github/workflows/auto-merge.yml` runs it
here, on `main` only, for troupe, website and this repository. It never runs a pull request's code. Claude sessions
still can't merge (`owner-only`).

**What qualifies.** Every one of these must hold:
- the pull request isn't a draft or from a fork, and has no `hold` label;
- every required check is green on its head, in its workflow's newest run (one reported only by an older run, such
  as the draft's, doesn't count);
- Claude's review of the head read everything (coverage `complete`, not just the floor);
- no conversation is open;
- every commit is a person's, and signed off where the repository's main rules require DCO (website's don't);
- its head was pushed by its author;
- its change is archived;
- it closes no Decision, no `needs:owner` issue and no blocked issue;
- it changes nothing protected;
- it's within the limits.

The protected list and the limits are in `auto-merge.toml`: 800 changed code lines (lock files, fixtures,
`openspec/`, `docs/` and Markdown left out), 30 files, a cyclomatic complexity of 15 for any function it adds or makes
more complex, and a total rise of 40. A refactor that lowers complexity, or an edit that adds no branching, never
counts. The protected list covers:
- `.github/`, the guard and every delivered file;
- the merge gates' config and release configuration;
- what defines green: `scripts/check.py`, `scripts/check-paths.toml`, and the root `pyproject.toml` and `package.json`;
- in this repository, `tofu/`, `oob/` and every script, the rule's own included;
- in troupe, credential and masking code;
- deleting a component (a `pyproject.toml`, a `package.json` or a spec).

**Dependabot's updates** (#447) take their own path, chosen from the author's account, where three conditions above
are swapped: a person's commits, the author's push and the review become Dependabot's GitHub-signed commits, runs it
started, and a diff of only manifests and lockfiles, each manifest only in named versions (a root one is then not
protected). Minor and patch updates qualify, by lockfile versions (0.42 to 0.43 is minor). Majors, Actions bumps,
release-please and other bots stay manual. Settings: `[dependabot]` in `auto-merge.toml`.

**The switch.** Each repository's variable `AUTO_MERGE` is `off`, `dry-run` or `on`. Unset is `off`, and any other
value is an error that does nothing. It's `on` in troupe, infrastructure and website, since the dry-run week ended
(owner, 2026-11-28, #320). OpenTofu sets it, so a change is a plan the owner approves. Setting it to `off` on GitHub
is the break-glass.

**What you see.**
- **Queued:** the `auto-merged` label, and one comment from `troupe-run-merge[bot]` listing what each condition saw.
- **Dry-run:** one "would have queued" comment per head, with no label.
- **Not qualifying:** nothing is posted on the pull request. The workflow run's summary names the first condition
  that failed.

**What stops it.**
- **`hold`:** adding it to a pull request keeps it out of the queue, and takes it out if the App queued it. Anyone may
  add it. Only the owner removes it (`owner-only`).
- **A new push:** it leaves the queue.
- **The merge group's checks:** `guard`'s `blocked-by` among them.
- **Once per head:** the App never queues the same head twice. If the owner, or a failed group, takes it out of the
  queue, re-queueing that head is the owner's. A queueing GitHub refuses doesn't count: the App's comment then says
  it couldn't queue the head and why, and the next run tries again, updating that comment (#491).

**Queueing by hand arms rebase, never squash.** `main` allows only rebase merges. Auto-merge armed as a squash
(GitHub's UI default; `gh pr merge` or the merge button on a pull request blocked by an open conversation; sometimes
`gh pr merge --auto --rebase` itself, which then prints "The merge strategy for main is set by the merge queue") shows
`mergeStateStatus: CLEAN` but never joins the queue, and nothing says why (#234, #420). Check with `gh api graphql` for
`pullRequest { isInMergeQueue autoMergeRequest { mergeMethod } }`. The owner fixes it with
`gh pr merge <n> -R <repo> --disable-auto`, then the GraphQL mutation
`enablePullRequestAutoMerge(input:{pullRequestId:"<node id>", mergeMethod:REBASE})`, or "Merge when ready" in the
UI. With every check green that queues it straight away, and a reply of `autoMergeRequest: null` is fine. Check
`isInMergeQueue` after every queueing by hand. Both commands are the owner's (`owner-only`).

## What the guard grants

The Claude Code hook can also answer "allow", so a command runs without a prompt or auto mode's check
(guard-grants-gh). It grants only when all of these hold:

- **A granted `gh` command:** `GH_GRANTED` in `scripts/guard.py`. That's the allow-list's reads and everyday issue,
  pull request, comment and project-item writes, such as `gh pr ready 74` or `gh issue edit 29 --type Feature`, and
  waiting for a pull request's events with `gh event listen ... --timeout 30m` rather than polling. It
  doesn't include `gh pr merge`, `gh pr checkout`, `gh workflow run`, `gh run rerun`/`cancel`/`download`,
  `gh repo clone`, `gh api`, or anything allowed only in a throwaway repository. Those get Claude Code's own check.
- **A plain command, through the Bash tool:** exactly one `gh` command. Outside quotes it has no chaining,
  substitution, variable, redirection, glob, comment or escape, and inside double quotes no `$` or backtick. No
  environment prefix and no path to `gh`.
- **Local files only from here:** every `--body-file`/`-F`, `--input` and `--attach` is inside the repository or the
  system temp directory. For `--attach <file>#<alt text>`, gh reads the whole value or the part before a `#`,
  whichever exists when it runs, so every one of those paths must be (refuse-substituted-pr-body, design D6).
- **No refusal:** no rule refuses it, including one an override would excuse.
- **The reviewed guard:** the running `scripts/guard.py` is identical to the one on `origin/main`. A guard edited on a
  branch refuses as usual but grants nothing.

It also grants one `git` command, so a worker can fold review fixes into its own pull request without the owner
(#452):

```bash
git push --force-with-lease=<branch>:<full sha> origin <branch>
```

That's the lease push `force-push` allows. `origin HEAD:<branch>`, `--force-if-includes` and `-C <worktree>` are
allowed too. It's granted under the same conditions as a `gh` command: exactly that one command, plain, through the
Bash tool, refused by no rule, from the reviewed guard. A force-push in a throwaway repository is allowed but not
granted, so auto mode still looks at it.

A person's own `deny` and `ask` permission rules still apply to a granted command, whichever settings file holds them.

## Working on a pull request

**Review fixes: fold or stack.** Pull requests merge by rebase, so every commit reaches the release notes. After a
review, give each fix its honest Conventional Commit type first. A fix that would add a `feat`, `fix`, `perf` or
`revert` line for unreleased work is **folded** into the commit that introduced the code. A fix that's really a test,
doc or refactor goes **on top** with that type (`test:`, `docs:`, `refactor:`), since those types are hidden from the
notes. Never relabel a fix as `chore:` to hide it. Folding rewrites the branch: the worker pushes it with the lease
push above, taking the full SHA from `git rev-parse origin/<branch>` after a fetch, never typing it. A long-iterated
pull request is reshaped into one commit per real feature before it's marked ready. Its final tree must be identical
to the reviewed head, and each commit passes the guard on its own (owner, 2026-12-01: squash merges declined).

**Sign-off on every commit.** Where `DCO` is a required check (troupe, infrastructure), every commit carries a
`Signed-off-by:` trailer, even when it's signed: the merge queue rebuilds commits unsigned, so a signed-commit
exemption doesn't hold in the merge group, and the entry becomes unmergeable (troupe #328). Before asking for a queue,
check that
`gh pr view <n> --json commits -q '[.commits[]|select((.messageBody|test("Signed-off-by:"))|not)|.oid[:7]]'` is
empty. Fix a branch with `git rebase --signoff origin/main` and the lease push. Let git add the trailer
(`git commit -s`); never type a sign-off, name or email by hand: a hand-typed one put a private address in a public
commit (troupe #545, 2026-11-28).

**A re-run tests a stale merge commit.** After `main` moves, re-running a pull request's run reuses its old merge
commit, and closing and reopening doesn't always rebuild it (troupe #505). Read the run's own "HEAD is now at … Merge
… into …" line. A fresh push is the reliable way to get a new merge commit.

**Agents working in parallel.** Each change is worked by one session in its own git worktree, on the branch named
after the change. A session never removes the worktree it runs in, or its branch, even after the merge: it reports
that the worktree is ready to remove, and the orchestrating session removes it once nothing is using it. In troupe,
a full `scripts/check.py`, a commit (whose hook may run the full check) or a local mutation run is heavy, and the
machine is shared: only one runs at a time across troupe's worktrees, holding the **full-check slot**, which the
orchestrating session grants while the 1-minute load is under 40, and the holder keeps it until its commit lands.
This repository's checks don't need the slot.

## Overrides

Only a person can grant an override, from their own terminal, never through an agent's tool calls:

```console
uv run scripts/guard.py override commit-on-main --reason "hotfix while CI is down"
```

- **One action:** the override applies to the next refusal of that rule, and is then used up.
- **Recorded:** it's stored under `.git/troupe-guard/`, which is local and never committed, with the reason, your
  git `user.email` and the time.
- **Logged:** each use appends a line to `.git/troupe-guard/overrides.jsonl`: the rule, the reason, who granted
  it, when it was granted and used, and what it let through.
- **Not for `guard-tamper`:** that rule can't be overridden.

## Where the guard comes from

The guard is maintained in `troupe-run/infrastructure` (spec: `guard-delivery`). Each other governed repository holds
copies that the infrastructure App delivers straight to its `main`, after the owner approves the plan:

- `scripts/guard.py`, `scripts/guard_pytest.py`, `.githooks/`, `.claude/settings.json` and
  `.github/workflows/guard.yml`;
- `scripts/quality_gates.py` and `scripts/quality_audit.py`, the merge gates' measures (see "The merge gates");
- `.github/guard-delivery.json`, which lists the delivered files. Its presence is what marks a repository as one that
  receives the guard.

A hand edit to a delivered file shows as drift in the next plan, and an apply restores it. `main` is planned every
day, so that is within a day of the edit landing. The `delivered-file` rule refuses such an edit before it gets that
far: change the file in `troupe-run/infrastructure` instead. The scripts'
own checks (`scripts/check.py`), and any other files, stay each repository's own.

Before a delivery is applied, the delivery preview runs each target's own checks with it in place (see "The delivery
preview", below).

**An open pull request runs its own branch's guard.** `guard.yml` runs `scripts/guard.py` from the pull request's
head, so a delivered rule judges an open pull request only once its branch is updated onto `main` (release-please's
once it's rebuilt). A re-run of the old check doesn't show the new rule. To try a guard change on troupe before it's
delivered, see README, "Writing tests and workflows here".

A delivered file also keeps its source's mode, so the hooks are executable wherever they're delivered. The plan lists
any file whose mode differs, as a change for the owner to approve, and after the apply the App sets the mode in one
commit per repository (README, "Delivering the guard").

### Moving the OpenSpec version

`openspec-strict` runs the OpenSpec CLI at the version `.github/workflows/guard.yml` pins (`OPENSPEC_VERSION`). The
pin moves by pull request here, whose `guard` check validates every spec and active change here with the new version.
The same delivery takes it to every other governed repository, where it lands on `main` with no pull request, so a
stricter version can turn their `main` red at once. Before asking for the delivery plan's approval, run the new version
over each governed repository's `main` (`openspec validate --all --strict`), and name any failure in the pull request.

### The guard check's Node version

The CLI runs on the Node of the repository's `.nvmrc`, where it has one. That keeps a repository's Node version in one
place. Where there's no `.nvmrc`, the workflow writes its own pin (`NODE_VERSION`) to one in the run's checkout, and
never commits it. No step names a Node version as an input, because website's test refuses any workflow that does
(troupe-run/website#4, #155). `scripts/tests/test_guard_workflow.py` holds `guard.yml` to that rule.

### The guard's Python version

Every script here, and every script and inline step delivered from here, runs on one Python: the supported Python,
the lower bound of this repository's `requires-python` (3.14 today; spec: python-pin). Nothing runs on the runner's own
`python3`, or on whatever interpreter uv finds first: the hooks, `.claude/settings.json` and every workflow step name
it, as `uv run --no-project --python 3.14 ...`, or as a step's `shell`. A workflow's call adds `--no-config`, so it
reads no `uv.toml` a pull request might add; a hook keeps the contributor's own uv settings. So a contributor needs that Python available to
uv. uv downloads it when it's missing; offline, a hook fails with uv's error naming the version until it's installed
(`uv python install 3.14`). `scripts/python_pin.py`, run by the check, fails on any pin that differs from
`requires-python`, any `uv run --no-project` that names no Python (or, in a workflow, no `--no-config`), any bare `python3` in a workflow, and a guard-test
matrix that isn't troupe's two supported versions starting at the supported Python.

The supported versions are troupe's to decide (troupe's `contributing/releasing.md`, "Supported Python versions"):
the current CPython release and the one before it. Each October, when troupe adds the new release and drops the
oldest, this repository moves first: its `requires-python`, the pins and the guard-test matrix move to troupe's current
highest version and the new one, and the delivery lands. troupe's own check accepts a delivered pin that is one of its
supported versions, so it stays green, and troupe then drops its oldest.

## The delivery preview

A delivery lands on each target's `main` with no pull request, so the target's own CI sees it only afterwards. On
2026-12-03 two applies turned troupe's `main` red after a clean plan (#456, #458), and that dropped its queued pull
requests. The delivery preview runs each target's checks on what the delivery would make of its `main`, before the
merge and again before the apply (spec: `guard-delivery`; #460).

**What runs.** CI's `deliveries` job ("which targets does the delivery change?") evaluates the OpenTofu locals the apply
reads (`guard_deliveries` in `tofu/guard_delivery.tf` and `dependabot_files` in `tofu/dependabot.tf`). It compares
each target's files, content and mode with its `main`. A file the target's current `.github/guard-delivery.json`
lists that the new delivery drops counts too. For each target the delivery changes, a
`delivery preview (<target>)` job fetches the target's `main`, writes the delivered files over it, deletes the
dropped ones, and runs, from the target's root:

```
uv run scripts/check.py --delivery
```

Exit 0 passes. The required check `delivery preview` reports on every run but a draft's. It passes when every changed
target passed, or when no target changes, which it says. It runs on each ready pull request, each merge group and each
push to `main`. The plan of `main` waits for that last run, so a target that moved after the merge queue is checked
again before the apply. All of it is `scripts/delivery_preview.py`. No list of delivered files is kept for it.

**What a target owes.** Each target owns its `--delivery` set: its fast checks of the files it receives, in minutes,
not its full suite. troupe runs ruff, ruff format, mypy on `scripts/` and its `scripts` tests (troupe#622). website
runs its `check.py` tests. The entry point runs on Linux after `uv run` alone, on a working tree the delivery has
changed with nothing committed, and must install whatever else it needs itself. A target with no `scripts/check.py`
fails the preview, naming the target, and a `check.py` that refuses `--delivery` fails it with its usage error. Neither
is ever skipped.

**What a pass means.** A passing preview means the target's own checks pass with the delivery in place. It doesn't mean
every delivered behaviour was checked: a delivered function no target test reaches passes there whatever it does.
This repository's tests cover the delivered files at their source.

**When it fails.** The failing job names the target and the command, and its log holds the target's output, such as
`check: tests failed` and pytest's report. Either the delivery breaks the target, so fix the source here, or the
target needs a change of its own first, through its own pull request, and then a re-run here. If the target's `main`
is red without the delivery, every preview of it fails until that's fixed.

**Replaying a delivery locally**, for any revision of this repository against any revision of a target:

```
uv run --no-config --no-project --python 3.14 scripts/delivery_preview.py run --target troupe \
  [--from <infrastructure revision>] [--target-ref <target branch or commit> | --target-dir <checkout>]
```

`deliveries` prints what each target receives, as JSON, and `changed` prints which targets a delivery changes. For a
target revision older than its entry point, `--entry-point-from <path to a check.py>` copies one in first. That's for
replays only.

## Where the templates come from

The pull request template and the Bug, Feature and Decision issue forms are the org's defaults. Their source is
`org-profile/.github/` in `troupe-run/infrastructure`, and the App publishes them to `troupe-run/.github` with the
other org-wide files (specs: `development-workflow`, `org-profile`).

- **GitHub applies them only where a repository has none of its own.** A repository with any
  `.github/ISSUE_TEMPLATE/` folder, even one holding only a `config.yml`, uses none of the org's forms. A repository
  with its own `PULL_REQUEST_TEMPLATE.md` uses that one.
- **A form's issue type and labels must exist.** GitHub silently drops a type or label it doesn't know, so
  `scripts/tests/test_org_profile.py` checks each form's `type:` against `oob/issue-types.json`, and its labels
  against `tofu/labels/workflow.json`, which every managed repository gets.
- **GraphQL's `issueTemplates` lists no YAML issue forms,** so only the new-issue page, signed in, shows that the
  org's forms apply.

## Standard changes

Some routine changes, such as a new troupe capability label, have their steps written once in
[standard-changes.md](standard-changes.md), so they go the same way every time. They follow this workflow like any
other change; what they add is the exact commands, and checks that refuse a wrong value.

## Dependabot pull requests

Every managed repository has Dependabot alerts and security updates on (spec: `repositories`). When an alert has a
fix, Dependabot opens a pull request for it.

troupe, website and this repository also get weekly version updates, from a `.github/dependabot.yml` that this
repository generates and delivers (spec: `dependency-updates`). Its schedule, cooldown and commit prefix are changed
in `tofu/dependabot.json`, and so are the dependencies an ecosystem ignores (`ignore`: troupe's `uv` ignores its
own workspace members, `troupe` and `troupe-*`, which PyPI's unrelated `troupe` would otherwise shadow, #259). A
repository's ecosystems and labels are changed in `tofu/labels/dependabot.json`. Then run
`uv run scripts/dependabot_config.py`. An edit to the delivered file itself is refused in troupe and website, and
reverted by the next apply everywhere. Version updates leave out the workflows the guard delivers. Those are bumped
here, and the next apply delivers them. Their pull requests are titled `chore(deps): …` and carry only declared
labels, and they take the same paths as security updates, below.

OpenTofu's providers here (`tofu/.terraform.lock.hcl`) get no version updates: Dependabot's `opentofu` updates
proposed nothing for a `registry.opentofu.org` lockfile when probed (deliver-dependabot design D6). Update them by
hand with `tofu init -upgrade` in a change of their own. Its plan and apply need the owner's approval as usual.

Each Dependabot pull request in troupe, website and this repository gets an issue, from the `dependabot-issues`
workflow here (spec: `dependency-updates`). The issue is opened in the pull request's
repository by the `troupe-run-dependabot` App: type Task, label `dependencies`, and on the troupe roadmap board. A
security update's issue also gets the release in progress (the lowest open milestone in `tofu/milestones.json`) as its
milestone, so the release waits for the fix. A version update's issue gets none, since no release needs it
(the [contributing guide](https://github.com/troupe-run/.github/blob/main/CONTRIBUTING.md#milestones)). A security update is
one that fixes an open Dependabot alert in its repository, read with the App's "Dependabot alerts: read": the pull
request itself looks the same either way. If the alerts can't be read, the workflow opens no issue in that repository
and fails, naming it. It never takes a milestone off an issue, so one you set stays. Its title names the
dependency and the versions, and its body links the pull request, whose description has the release notes, and gives
the update type: patch, minor, major, or unknown when the versions can't be read. The workflow then adds
`Closes #<n>` to the pull request's description, and puts it back if Dependabot rewrites the description. A
security update titled `chore(deps):`, a runtime dependency's, from an ecosystem whose dependencies ship in a release
(`releases` in `tofu/dependabot.json`: troupe's `uv`) also gets release-please's commit override in the same
description: a `BEGIN_COMMIT_OVERRIDE` … `END_COMMIT_OVERRIDE` block reading its title as `fix(deps):`. troupe merges
by rebase, so Dependabot's `chore(deps)` commit lands on `main` as it is, but release-please reads the override in its
place, and the release pull request lists the update as a fix and releases a patch (troupe-run/troupe#214; probed on
#240). release-please still releases only the packages whose files the commit changes, so a change to the root
`uv.lock` alone releases nothing. The workflow never changes or removes an override, whoever wrote it: to stop one
releasing, dismiss its alert if it's still open, then delete the block from the description. If a security update
merged before its override was added, add the block to the merged pull request's description before the release pull
request merges, and re-run troupe's `release` workflow: release-please reads it then. When
Dependabot supersedes an update, the open issue is relinked to the new pull request rather than a second one opened.
A pull request closed without merging closes its issue as not planned, once an hour has passed with no successor,
and reopening the pull request reopens it. So to drop an update, close Dependabot's pull request, or comment
`@dependabot ignore this dependency` on it, rather than closing the issue. Closing one also makes Dependabot skip that
release for good ("I won't notify you again about this release"), even when Dependabot asked for the close (website#44
to #46 never came back). To get a fresh pull request for the same update, comment `@dependabot recreate`, or use
"Create Dependabot security update" on the alert. Add notes to the issue as comments: the
last line of its description, hidden on the page, says which pull request it tracks. Without it the workflow leaves
that issue and its pull request alone and fails, naming it, until the line is put back from the edit history. The
workflow reads only pull requests by `dependabot[bot]` and issues its App opened, and never checks out a pull
request. `uv run scripts/dependabot_issues.py` run locally only reads, and prints what it would do.

The workflow starts when Dependabot acts, so a pull request has its issue and closing line within an hour of
Dependabot opening or rewriting it, with nobody starting anything (#195). Each finished "Dependabot Updates" run starts
it: here directly, and in troupe and website through their `dependabot-dispatch` workflow, which the guard delivers.
That workflow starts this one with the `troupe-run-dispatch` App's token, kept in a main-only environment
(oob/README.md). A daily run, the backstop, does the same work, which includes what only time makes due, such as
closing an issue as not planned an hour after its pull request closed. Closing a Dependabot pull request by hand starts
no Dependabot run, so its issue closes at the next backstop. Any run that finds a pull request still missing its issue,
closing line or due override over an hour after it last changed has found a missed event. The run fixes it, lists it
in the "Dependabot events missed" issue here, and fails. Only the daily run closes the issue, when it finds none, so it
stays open while a cause such as a missing key is still there. The schedule watch
reports the backstop if its schedule stops. To run the workflow by hand: `gh workflow run dependabot-issues.yml -R
troupe-run/infrastructure`.

In a governed repository (troupe, infrastructure, website), a Dependabot pull request takes one of two paths. The
`guard` check decides which (spec: `development-workflow`; dependabot-exemption).

- **A minor or patch update of dependency files merges as it is.** Its `dependabot/` branch matches no OpenSpec
  change, but `commit-branch-change` exempts it, because a ruleset in each of the three repositories lets only
  Dependabot create or update `dependabot/` branches (spec: `dependency-updates`). Every commit must change only
  `package.json`, `package-lock.json`, `pyproject.toml`, `uv.lock`, or a workflow's `uses:` lines (any other line it
  adds or removes counts, even one that begins with `--` or `++`), and name one dependency moving to a minor or patch
  release (`Bump zod from 4.6.5 to 4.6.7`), counted as the issue counts it. A requirement update (`Update uv-build
  requirement`), which moves a range and gives no versions in its commit's subject, is read from the `package.json`
  and `pyproject.toml` lines it changes instead (guard-requirement-range): each line must differ only in version
  numbers, name the dependency, and move every number up, and the largest step is the update's kind, so
  `uv_build>=0.13.0,<0.14` to `uv_build>=0.13.5,<0.14` is a patch. When the versions are long, Dependabot shortens a
  bump's subject to `Bump X` with no versions (#285's `Bump types-pyyaml`). Such a commit is read from up to three
  places (guard-dependabot-short-subject): the first line of its message, `Bumps [X](…) from A to B.`; X's version in
  each `uv.lock` or `package-lock.json` it changes, before and after; and X's lines in each manifest it changes, read
  as a requirement update's are. At least two must be found, the message's line and the lock files must give the same
  two versions, and the manifest lines must move by the same kind of step. The `updated-dependencies` metadata is
  never one of them. Versions are compared part by part as numbers, missing parts counting as zero, and the first part
  that differs decides (first major, second minor, any later one patch), so the four-part `6.0.12.20260906` to
  `6.0.12.20261030` is a patch. Raising a cap a minor step (`<0.20` to `<0.21`)
  counts as minor, as the bump to `0.20.0` would; what a cap protects is guarded by the product's tests. Every other
  check still applies, and its description closes its issue through the line `dependabot-issues` adds. A green
  minor or patch one of manifests and lockfiles is queued by auto-merge; others wait for your merge.
- **Anything else takes an OpenSpec change**: a major update (including a range that admits a new major, such as
  `<5` to `<6`), one whose versions can't be read (a requirement line that changes more than version numbers, lowers
  a version, or names another dependency; or a `Bump X` subject with fewer than two readings of its versions, or
  readings that disagree), one changing other files, or one carrying a merge commit, which Dependabot
  never makes. Its `guard` run fails on `commit-branch-change`, saying which condition failed. Take the update into an
  OpenSpec change for its issue like any other change: make the same bump on a branch named after the change, with a
  pull request that closes the issue. Merge that first: it closes the issue, and Dependabot then closes its own pull
  request as up to date (or close it yourself, with a comment linking the change). Closing Dependabot's pull request
  while its issue is still open closes the issue as not planned an hour later.

Only Dependabot can write to its branches, you included. To bring one up to date with `main`, comment
`@dependabot rebase`; GitHub's "Update branch" is refused by the ruleset. An open pull request is judged by the guard
on its own branch, so it picks up a change to these rules only once Dependabot rebases it.

Here, a Dependabot pull request isn't planned, and doesn't wait for your `plan-pr` approval (spec: `ci-apply`; #464).
GitHub gives the runs Dependabot starts no secrets, so an approved `plan (pull request)` found no state passphrase and
planned nothing. The `tofu` workflow's `changes` job now answers "no plan" when the pull request's author is
`dependabot[bot]`, with a notice saying why, and the required check passes as skipped, as it does for a pull request
that changes nothing OpenTofu reads. It reads the author from the pull request, so a re-run by a person is skipped
too. `plan (main)` after the merge still plans with the secrets, and nothing applies until you approve it. Every other
pull request is planned as before, and so is a Dependabot one whose `changes` job fails.

## Mutation testing

Mutation testing changes the code in small ways (a `+` to a `-`, a `<` to a `<=`) and runs the tests: a change no
test notices is a surviving mutant, which says a test is missing (spec: mutation-testing; #325). It reports and
never blocks a merge. Every number it judges by is in `scripts/mutation.json`.

**Which repositories.** `scripts/mutation.json`'s `repositories` is the one list of repositories that get coverage
and mutation testing: the scheduled run, the pull request report and the coverage gate (owner, 2026-11-18, #332).
Today it names troupe alone. website and infrastructure keep complexity, the audit and linting. To add a repository,
in one pull request here: add its entry to `repositories` (what to mutate, with mutmut or Stryker), and, for
infrastructure itself, a `[coverage]` table in `quality-gates.toml`; another repository declares its own
`[coverage]` in its own pull request. Once applied, the scheduled run mutates it, and if it receives the guard's files,
the pull request report is delivered to it. Taking one off the list deletes its delivered copies.

**Nightly** (`.github/workflows/mutation.yml`, 03:23 UTC, on Linux with Python 3.15), each listed repository is mutated
at its `main` (mutmut for Python, Stryker for TypeScript). A module's score is the mutants caught as a percentage of
those caught, survived or reached by no test. A module is judged when it has at least 10 mutants and all of them ran
within the budget, and is **under** when its score is below 60% or below its recorded baseline. Each under module has
one issue in its repository, labelled `test-quality`, on the board, listing its surviving mutants: opened (at most 5 new
ones a run, lowest score first), updated in place, and closed when the module is back over both. A survivor on a line
changed since the last run names the pull request that added it, which GitHub shows on that pull request.

**Baselines only move up.** Each repository's `quality-gates.toml` holds, under `[mutation.baselines."<module>"]`,
the score a module may not fall below. The run never writes it: its summary, and each module's issue, give the
`[mutation.baselines]` entries to raise, and a person or agent raises them in an ordinary pull request (#326 tracks
doing that automatically). Lowering one, for example after deleting well-tested code, is an ordinary pull request
too. A dispatch can name one listed repository, or be a dry run that writes nothing and lists every score.

**On each ready pull request** (`.github/workflows/mutation-pr.yml`, delivered to the listed repositories), the
functions or lines it changed are mutated, on its merge with its base, and one comment, edited on each push, lists the mutants that survive on changed
lines, with the run's time. It's a report: it's not a required check, and it succeeds when it finds survivors. To
answer a survivor, add a test that fails for it, or exempt the line with the tool's own comment and a reason
(`# pragma: no mutate`, `// Stryker disable next-line <mutator>: <reason>`). Most of its time is mutmut's pass over
the unit's selected tests.

**Only unit tests.** Mutation runs, nightly and on pull requests, run only each unit's selected tests: its `select` in
`scripts/mutation.json`, a directory under its `tests`. Every troupe unit selects `unit`, so `packages/*/tests/unit`
runs and `tests/integration` never does (owner decision, 2026-11-23; #394). The rest of `tests` is still copied
beside the source and never mutated, since the helpers both kinds import live there. A unit without a selection, or
with one outside its tests, is refused. Code that only integration tests reach shows as surviving, or as reached by
no test. That's the honest signal: no unit test checks it. Where that's intended, the module's baseline is lowered
by an ordinary pull request.

**mutmut's limits here.** It can't see code a test runs in a subprocess, so a function reached only that way counts
as reached by no test, and the issue says so. A selected test that can't run under its hooks at all is listed in
`scripts/mutation.json` under `deselect`, with its reason (troupe has none since #394). If a unit's selected tests
reach none of its code, mutmut stops after its stats pass; the run recognises mutmut's own words for that stop, counts
every mutant of the unit as reached by no test, so its modules score 0 and their issues ask for unit tests, names the
unit in the summary, and goes on to the next unit (#399). Any other mutmut failure fails the run. A run keeps the
repository's own pytest `addopts` except `--strict-markers`, the guard's tag plugin and troupe's kinds plugin, which
can't find their declarations or suites from mutmut's copy. For a
package's unit, the checkout's top-level entries are linked into its parent directory during the run, so a test that
finds the repository's root by counting directories finds it from inside the copy too, and the package's own other
entries (a plugin's `tools/` and `fixtures/`, its `pyproject.toml`; not caches, hidden entries or build output) are
copied beside its source.

**The runner's resources.** mutmut runs `max_children` mutants at once (`scripts/mutation.json`, 2 since #337: at 4,
troupe's run lost its hosted runner twice). While a run mutates, its job writes the runner's free memory, swap, disk,
load and running mutants once a minute, as `resources:` lines in the log and in `resources-<repository>.log` (the pull
request report's is `resources-pr.log`), uploaded with the report even when the run fails. The run's summary gives the
lowest free memory seen. If a runner is lost, its last readings in the log say what ran out. When the step ends, it also
keeps the kernel's and systemd's lines since it began from the sources that can say who ended it (the kernel's OOM
lines, systemd-oomd, and systemd on the runner's service or the run's scope) as `journal: ` lines and in
`journal-<repository>.log`.

**Where a survivor is placed.** A survivor's or crashed mutant's line comes from `mutmut show`'s diff, which counts from
the function's first line as mutmut renders it: the first of the comments directly above the `def`, when there are any,
since libcst attaches them to the function. `scripts/mutation_locator_check.py` checks the locator against real mutmut
(in a container: it needs mutmut, and runs no mutated code); at troupe 0515e2d it placed all 27,492 mutants right. Run
it again when mutmut's version moves (#377). If `git blame` can't read a survivor's line, that survivor is reported with
no commit, the run's log says why, and the scheduled run's summary names it as unattributed: one survivor's attribution never
costs the report.

**A runaway mutant ends only its own tests.** Each mutant's test process can run under a memory cap, `mutant_memory_mb`
in `scripts/mutation.json` (an address-space limit, `RLIMIT_AS`), so a mutant whose tests allocate without bound fails
on its own: mutmut records it and goes on, and the summary names it if it crashed. mutmut's own process, where its stats
and clean passes run and from which each mutant's process is forked, is never capped. The cap limits virtual size, which
runs well above resident size, so it's set from measured peaks, never by arithmetic: after each unit, the log's
`memory:` lines give mutmut's own peak virtual and resident size, the five largest mutant processes by name, and how
many processes recorded. It's 2,048 MB, set from dry run 44693481824's peaks: mutmut's own process reached 1,111 MB of
virtual size (553 MB resident) and the largest ordinary mutant 1,270 MB (453 MB), so the larger plus half, rounded up to
256 MB. The runaway mutant it stops had reached 5,289 MB before the cgroup's OOM kill ended every earlier troupe run at
about mutant 2,400 (#366). In CI the peaks go into `peaks-<repository>.log` (`peaks-pr.log`), uploaded with the
readings, and the step's exit trap, outside the contained run, prints the `memory:` lines from it, so a run its cgroup
kills still logs them (#371). The run's own cgroup (12G) stays as the backstop.

**A mutant can't stop the runner.** A GitHub step shares the runner agent's process group and user, so a mutant that
kills its own group, or signals every process (`kill(-1)`), or a run that exhausts memory, would kill the runner itself:
the job is lost, with no log (#341, #345, each proved by a probe). So each mutant's tests start a session of their own
(the plugin mutmut loads), and the whole run goes through `run_contained`, the same in both workflows. It runs under
`sudo systemd-run --scope` with `MemoryMax=12G`, no swap and `TasksMax=8192`, in its own PID namespace (`unshare`) and
session (`setsid`), back as the runner's user with the step's environment (`setpriv`). Whatever a mutant does ends at
most the run. The step then says "ran out of memory (MemoryMax 12G)", "killed by signal N" or "exited with status N",
read from the kernel log.

**Crashed mutants are named.** A mutant whose tests die (by a signal, or the tool's runtime error) is counted as caught,
and the report names it as it names a survivor: its name, path, line, change and the tool's exit code. The scheduled run's
summary lists them all, each having ended only its own test process. A mutant that ended the whole run isn't in the
report: the step says how the run ended. Excluding a mutant (`# pragma: no mutate`) is the owner's decision, made from
that list (#361).

**Each run resumes from the last** (#378). mutmut keeps every result as its mutant finishes, and keeps a function's
results while its code is unchanged (a hash of its own code, without line numbers or comments). So the run keeps
mutmut's state between runs in GitHub's cache: each unit's `.meta` files and `mutmut-stats.json` (about 3 MB for troupe;
the mutated sources are rebuilt on every fresh checkout), one entry per repository and run, the newest for the mutmut
version restored. Each unit runs whole with no mutant names, so mutmut skips every stored result: a run the budget stops
keeps what it finished and the next continues, and once filled a night re-tests only the functions that changed and
anything left unfinished. A dispatch can name one unit (`unit`); module globs aren't offered, since mutmut re-runs every
mutant a glob names. The summary says, per unit, how many results were carried from the kept state and how many were
tested in the run.

**Changed tests re-test what they reach** (#418). mutmut alone never re-tests a kept result for a test change: a new
test only gets a stats run (what it reaches), and an edited one isn't noticed. So the kept state records a hash of
every file under each unit's `tests`. Before a unit runs, the files changed since its state was saved name the tests
they could change: a changed test file its own tests, a changed helper the tests in every file that imports it
(directly or through other helpers), a changed `conftest.py` every test under its directory, and a changed file
that isn't Python every test. Every kept result of a function those tests reached is cleared, and mutmut collects
what they reach afresh. After mutmut's run, a function that gained a test (a new one, or one re-collected) has the
results it carried cleared, and mutmut runs once more for them if the budget allows; otherwise the next night tests
them. State saved without that record counts every test as changed, once. The summary names the changed test files
and how many results they cleared. A night with no test change runs mutmut once and clears nothing.

**What incremental runs can't see**, and the refresh that clears it. mutmut doesn't re-test a function's callers when
it changes; a helper a test reaches other than by an import (loaded by path, or run as a child) isn't traced to that
test; and mutmut only warns about non-Python files changed since its last full run (it
keeps cached results; the summary names those files). So every `full_refresh_days` (28, in `scripts/mutation.json`), or
on a dispatch with `full-refresh`, the run discards the kept state on purpose and refills; modules not yet reached again
aren't judged meanwhile.

**Lost or unfit state fails visibly.** Each run records what state it saved (`state-<repository>.json`, with its
report). If the previous run saved a unit's state and this run can't restore it (the cache evicted it, or it was lost),
the unit starts afresh, the summary names it, and the run fails. So does state from another mutmut version, or a unit
whose sources, tests or test selection moved in the settings. A `.meta` file that can't be read drops only that source file's results,
which are tested again, named, and the run fails. A save that doesn't land fails the run too. A first fill, with nothing
saved before, doesn't fail. Two runs overlapping despite the concurrency group can't drop each other's progress: the
save keeps the newest entry for every unit the run didn't run.

**Seeding the baseline** (runbook). After a change that empties the kept state (the first time, a mutmut upgrade, or a
lost cache), fill it with back-to-back dispatches: `gh workflow run mutation.yml -R troupe-run/infrastructure -f
repository=troupe -f dry-run=true`, wait for the run to end, and dispatch again. Each resumes from the one before (the
concurrency group runs them one at a time, and each restores the entry the last saved). Each run's summary shows
the carried and tested counts; the fill is done when every module is finished. Dry runs write no issues while the
baseline is partial; the first nightly run after the fill judges every module. If the schedule is disabled, reseed
first and re-enable it after (`gh workflow enable mutation.yml -R troupe-run/infrastructure`), so the nightly run
never judges a partial fill. The first run after a change of test selection (#394) discards the kept state, says
so, and fails visibly: that's expected, and the next dispatch resumes from what it saved.

**Running it locally** (owner, 2026-12-05). Never run mutation testing locally with the full test suite: a `kill(-1)`
mutant would kill every process of your login, which macOS can't contain, and others have run away with memory. A
worker fixing a test-quality issue may run mutmut on its machine only with the unit tests, on the one module it's
working on, with at most 2 children, and only while holding the full-check slot ("Agents working in parallel"). A
module that sends signals (`os.kill`, `killpg`, `signal`) or manages processes is never run locally: run it in a
container. Run it in a throwaway clone. On macOS, `mutant_memory_mb` (setrlimit `RLIMIT_AS`) raises ValueError, which
counts every mutant as caught: set it to null in the clone's copy of `scripts/mutation.json` only, never in the
repository, and watch memory, since there's then no per-mutant cap. CI's report stays the judge. A tests-only pull
request changes no mutated file, so put the local per-module scores and each survivor's reason in its body. The
scripts' tests never run a mutant.

## Known gaps

GitHub enforces rules that apply to everyone, or that protect a secret, such as an App's key. It doesn't try to tell
an agent from the owner: agents work with the owner's `gh` login, so GitHub sees one identity. Agents are governed
locally, by the guard's hooks and `gh` allow-list. The owner's review at merge is the gate, and required checks are
evidence for that review. A GitHub check that a pusher can satisfy by writing an author, naming a branch or editing a
workflow catches mistakes, not forgery. A rule that GitHub enforces for everyone but an App, like `protect main` or
troupe's release ruleset, is different: getting past it takes the App's key (#47).

- **These hooks aren't a security boundary.** They stop honest shortcuts. A Bash command that writes a file isn't
  seen by the edit hook, though the git hooks catch it at commit time. A determined bypass is still possible.
  GitHub's rulesets and required checks back them up, and the owner's review at merge is the gate.
- **A grant skips Claude Code's own checks.** When the guard answers "allow", auto mode's classifier isn't consulted,
  even for its `hard_deny` rules (measured on 2026-10-13; the docs don't state it). So for a granted command, the
  conditions under "What the guard grants" are the only check, apart from a person's own `deny` and `ask` rules. A
  file in the temp directory can be posted with `--body-file` without a check.
- **"The reviewed guard" is judged from local refs.** `origin/main` is a ref in the local clone, which an agent could
  move with plumbing commands. The check stops an edited guard granting by accident, not on purpose.
- **The `gh` rules see only `gh`.** An agent holds the owner's login, so any other HTTP client with its token
  (`curl`, a script, a `gh` extension the guard refuses to run but a script could) bypasses them, and so does an MCP
  tool, which the hook doesn't see. Refusing `gh auth token` makes the token harder to reach, not unreachable: it's
  also in the keychain and gh's config.
- **The guard reads the command line, not the programs it runs.** A script the agent writes and then runs, a
  program that runs `git` or `gh` itself (`make`, Python's `subprocess`, a git alias starting with `!`), and a name
  hidden on purpose (`$'\x67h'`) aren't seen. A command built at run time from a variable (`$X`, `sh -c "$X"`,
  `& $c`) is refused when its text mentions `git` or `gh`, and isn't seen when it doesn't. Giving agents a GitHub login
  of their own, which GitHub would then hold to its rules, was parked in #101: troupe will decide actors'
  credentials (troupe-run/troupe#11).
- **`force-push` reads the command, not git's config.** A `+` refspec in `remote.<name>.push`, `remote.<name>.mirror`,
  or a git alias that runs `push --force` isn't seen. GitHub still refuses a force-push to `main` for everyone, and
  reserves release-please's and Dependabot's branches to their Apps, so what's left exposed is another pull request's
  branch. The tip is read before the push, so a push in between isn't seen, but git's own lease still compares the
  SHA written in the command, at push time.
- **A throwaway repository is a naming convention.** An agent can create `troupe-run/spike-x` and do anything there;
  that's confined to a repository nothing depends on. What's exempt is under "Throwaway repositories".
- **Auto-merge tells a person's push from an App's, not an agent's from the owner's.** Agents push with the owner's
  login, so "pushed by the pull request's author" holds for either. What keeps an agent from merging its own work is
  the rule's conditions themselves, and the guard: it can't resolve must-fixes or decisions, or lift a `hold`.
- **Pull requests opened through `gh api`** aren't checked for a closing reference. They're refused anyway, as
  an unlisted write (`gh-allow-list`), unless the owner grants an override.
- **A bad commit message can reach a branch** if the local hooks were skipped, because GitHub doesn't reject it at
  push time on our plan. The `guard` check flags it at once, and blocks the merge.
- **The local hooks run the working tree's `guard.py`.** A commit that edits it can disable its own check. The
  `guard` check on GitHub runs the committed rules, and in a repository that receives the guard, the plan shows the
  edit as drift.
- **The `delivered-file` check catches mistakes, not forgery.** The `guard` check accepts a change to a delivered
  file whose author is the infrastructure App's bot, and anyone can write that into a commit. It also runs the pushed
  copy of itself, so a push could change the check too. GitHub can't refuse the push either: it allows no push rules
  on a public repository (enforce-delivered-files, design D1). A change that gets past it, by any route, is drift: it
  shows in the daily plan within a day of landing, and stays until the owner approves the apply that restores it.
- **The release-branch exemption is by name, on troupe only.** A `release-please--` branch skips the branch-change
  rule on GitHub when it lives in troupe, whoever authored its commits. troupe's "release branches" ruleset
  (`tofu/release.tf`) lets only the release App create or update those branches, so there the name is proof. The
  exemption applies nowhere else: not in this repository, which has no such ruleset, and not to a fork's branch,
  which troupe's ruleset doesn't cover. A test fails if an exempt repository loses its declared ruleset, or the
  ruleset stops reserving creation or update.
- **Some security fixes wait for a person.** A major update takes an OpenSpec change and an Actions bump your merge,
  so such a fix lands only once someone takes it. The alert is emailed to the owner and stays
  open until the vulnerable version is gone from `main`.
- **Overrides are local.** The `guard` check on GitHub ignores them, so nothing granted on one machine excuses a
  commit on `main`.
- **Bash parsing is heuristic.** When a `git` or `gh` command can't be parsed, it's refused rather than guessed at.
- **Permission modes:** a Claude Code hook's deny holds in `bypassPermissions` mode (`--dangerously-skip-permissions`).
  Verified on 2026-10-11 on Windows: `git commit --dry-run --no-verify` was refused with `skip-hooks`. `dontAsk` mode
  is untested. The git hooks apply in every mode.
