# Design

## Context

See proposal.md, Why. `guard.yml` installs the OpenSpec CLI at `OPENSPEC_VERSION` for `openspec-strict`, which runs
`openspec validate --all --strict --json --no-interactive` and reads its JSON report (guard-strict-openspec design
D1, D2). The pin was last moved by the archived change `openspec-2`, which re-captured the fixtures and regenerated
this repository's OpenSpec files. troupe, website and claude-plugins receive `guard.yml` by delivery
(`tofu/guard_delivery.tf`), and each has a `scripts/openspec_pinned.py`, not delivered, that reads `OPENSPEC_VERSION`
from its own `guard.yml` on every run, so their local checks follow the pin unchanged.

Scheduled checks here that keep one tracking issue already follow one pattern: `dependency-report.yml` and
`schedules.yml` run a script with the workflow's `GITHUB_TOKEN` (`issues: write`). The script opens, updates or closes
the issue and hands its URL to a `board` job, which adds it to the troupe roadmap board with the board App's token from
the `board` environment. `scripts/watched-schedules.json` lists the scheduled workflows `schedules.yml` watches for
being switched off.

Each governed repository holds OpenSpec's generated skills: six `.agents/skills/openspec-*/SKILL.md` and
`.agents/skills/.openspec-target`, with a `.claude/skills/<name>` symlink (git mode 120000) to
`../../.agents/skills/<name>` for each, so Claude finds them. Until now each repository generated its own. A
regenerate at 2.0.0 reproduces every repository's committed files exactly, so none was edited by hand, and the six
skills are byte-identical across the four. Only `.openspec-target` differs: claude-plugins was set up with
`--tools claude,agents` (a1c7150), the others with `claude` alone. `tofu/guard_delivery.tf` delivers files with
`github_repository_file`, which writes through GitHub's contents API: regular files only, never a symlink.

## Goals / Non-Goals

**Goals:**
- CI's `openspec-strict` runs 2.4.1 in every governed repository.
- A release of `@fission-ai/openspec` newer than the pin shows up as an issue on the board within a week, without
  anyone having to look.
- This repository's generated OpenSpec files are exactly what 2.4.1 writes, and every governed repository has the
  same skills, delivered from here.
- A skill that Claude can't find, because its link is missing or wrong, fails the guard check.

**Non-Goals:**
- Moving the pin automatically. A move still goes through a pull request and "Moving the OpenSpec version", because
  a stricter release can turn another repository's `main` red when it's delivered.
- Delivering the `.claude/skills/` links or `openspec/config.yaml`. The links can't be delivered (D9), and each
  repository's config holds its own context and rules.
- Watching other pins Dependabot can't read (`NODE_VERSION` in `guard.yml`, the Python pin). The check is written so
  that another pin could be added later, but this change watches only OpenSpec.

## Decisions

**D1. The next bump becomes visible through a weekly scheduled check that keeps one issue.** Owner's decision,
2026-12-15, from the recommendation below, after also weighing an npm package in each repository. A workflow
`openspec-pin.yml` runs every Monday and by hand. Its script, `scripts/openspec_pin.py` (standard library only), reads
`OPENSPEC_VERSION` from `guard.yml` and the `latest` version from npm's registry
(`https://registry.npmjs.org/@fission-ai%2Fopenspec/latest`, over HTTPS with `urllib`, so the runner needs no Node), and
keeps one tracking issue, "OpenSpec pin is behind", in this repository, labelled `dependencies`. It finds the issue
through the REST issues list, not `gh issue list`, whose search index lags (#482). It opens the issue when the latest
release is newer than the pin, replaces its body when either version differs from it, and closes it when the pin catches
up. The issue names both versions and links the releases in between and "Moving the OpenSpec version". A `board` job
adds a newly opened issue to the board, as in `dependency-report.yml`. It joins `scripts/watched-schedules.json` after
its first scheduled run (D6). The run fails when it can't read the pin or npm's answer, touching no issue. Being behind
isn't a failure: the issue is the report.

Alternative: Dependabot. Dependabot reads a version only from a manifest it knows, so this would mean a
`package.json` (npm ecosystem) pinning `@fission-ai/openspec`, a new entry in `tofu/dependabot.json`, and an apply.
`guard.yml` must still hold the version, because the workflow installs from it and three repositories'
`openspec_pinned.py` read it. That makes two sources, which a test would have to hold equal, and every Dependabot
pull request would then fail that test until someone also edited `guard.yml`. It also puts an npm manifest in a
Python-only repository. An npm package in each repository instead would make four versions, moved separately, where
CI and `openspec_pinned.py` read one. Rejected: the scheduled check keeps `guard.yml` the one source.

**D2. What changed in `validate --strict`.** From the release notes of 2.1.0, 2.1.1, 2.2.0, 2.3.0, 2.4.0 and 2.4.1, and
a probe run with 2.0.0, 2.1.0, 2.1.1, 2.3.0 and 2.4.1 over the same tree:
- 2.1.1 refuses a MODIFIED requirement over 500 characters in an active change, which 2.0.0 accepted. An ADDED one was
  already refused, and still is.
- 2.1.1 accepts YAML frontmatter at the top of a delta spec, which 2.0.0 refused.
- Nothing else in 2.1.0–2.4.1 changes what `validate` accepts or how it reports. 2.4.1's report over the
  `openspec-strict` fixtures matches 2.0.0's apart from `durationMs`.

So no requirement becomes acceptable that 2.0.0 refused. The one new refusal can only hit an active change, and no
governed repository's `main` has one. Every open pull request that touches `openspec/` passes with 2.4.1.

**D3. Re-capture the fixtures rather than only relabel them** (as `openspec-2` design D2). The tests' `version=` values,
the stub's `--version` output and the expected messages move to 2.4.1 with them.

**D4. This repository keeps its skills, and records it.** Since 2.1.0, `openspec update` asks a person whether a
repository's own skills stay or move to the machine's global folder. From an agent or CI it asks nothing and refreshes
them in place. `openspec init --scope project --tools claude` (2.4.1) writes `skillsScope: project` to
`openspec/config.yaml`, after which `update --dry-run --json` reports `"asks": false`. The skills stay in the
repository because the guard and every session read them from there.

**D5. Versions are compared as exact `X.Y.Z` numbers, and anything else is refused.** The pin is read as
`openspec_pinned.py` in the other repositories reads it: `OPENSPEC_VERSION:` set exactly once, plain or quoted, with an
optional trailing comment, to `X.Y.Z`. npm's answer must be a JSON object whose `name` is `@fission-ai/openspec` and
whose `version` is `X.Y.Z`. A range, a tag, a pre-release or a second setting fails the run naming the value, rather
than being skipped or guessed at, so a broken pin or a strange registry answer is seen. Compared as integer triples,
`2.10.0` is newer than `2.9.0`.

**D6. The schedule watch takes the workflow on after its first scheduled run.** `schedules.yml` counts a watched
workflow that has never run on its schedule as stopped (schedule-watch), and a run by hand doesn't count. Listed in
this change, it would open "Scheduled workflows stopped running" from the merge until the first Monday. So a follow-up
issue adds it to `scripts/watched-schedules.json` once that run has happened.

**D7. OpenSpec's skills are delivered with the guard's files.** Owner's decision, 2026-12-15. The regular files
`openspec update` writes under `.agents/skills/` join `guard_files`: the six `openspec-*/SKILL.md`, the router's
`openspec/SKILL.md` and its three `references/*.md`, and `.openspec-target`. Each is delivered from this repository's
copy, so the version that generated them is the version CI pins, and a move regenerates once, here. The targets'
delivered lists name them, so the delivered-file rule refuses a local edit to them with the fix naming this
repository. Alternative: a regenerate pull request in each repository on each move (the owner's earlier reading).
Rejected: four regenerates of byte-identical files, which could drift apart between moves.

**D8. `.openspec-target` is `claude own-files`.** Owner's decision. Three of the four repositories already hold it.
claude-plugins loses its `agents` line. A dry run of 2.4.1's `update` with the line removed there, or added here,
changes nothing and asks nothing, so the line only decided which tools `update` keeps, and every repository uses
Claude.

**D9. The links stay in each repository, and the guard check verifies them.** Owner's decision, from the finding that
the contents API can't write a symlink: delivered, each link would become a text file holding its path, and Claude
would lose the skill. A new rule, `skill-links`, runs in the guard's GitHub check (`guard.py ci`) on every run, in every
governed repository. For each skill folder in `.agents/skills/` at the head commit (each `<name>/SKILL.md` in the
tree), it reads `.claude/skills/<name>` from the same tree and fails unless it's a symlink (mode 120000) whose target
is exactly `../../.agents/skills/<name>`. It names each skill at fault, what it found (missing, not a link, or the
target), and the fix. It reads git's tree rather than the disk, so it judges the same on Linux, macOS and Windows,
where a checkout may not make symlinks. It checks every skill folder the tree holds, not only the delivered ones: in
the targets they're all delivered, and in this repository, the source, there's no delivered list. It's checked only on
GitHub, like `openspec-strict`, so it isn't overridable: a link changes rarely, and a pull request that breaks one is
stopped there.

**D10. The router's link may be missing until each repository adds it.** The follow-up in each of troupe, website and
claude-plugins, which adds `.claude/skills/openspec` and `skillsScope: project`, is blocked by #577, so it can merge
only after this change (the `blocked-by` rule), and the delivery reaches their `main` before their link does. So
`guard.py` names `openspec` in `SKILL_LINKS_PENDING`: for a name there, a missing link passes, and the check prints that
it's pending. A link that's there but wrong still fails. Ordering the delivery after the follow-ups was the
alternative, but a link to a folder that doesn't exist yet would land on their `main` first, and the follow-ups would
need the block reversed. A last follow-up here, blocked by the three, empties `SKILL_LINKS_PENDING` and adds a
check that a target's `openspec/config.yaml` says `skillsScope: project` (owner, 2026-12-15): added now, that check
would turn the three `main`s red until their follow-ups land, as the link would.

**D11. The delivered skills carry no source note.** A note would make them differ from what OpenSpec writes, so every
regenerate here would show it as a change, and the procedure's diff (D12) would always be dirty. The delivered list
and the delivered-file rule's refusal, which names this repository, say where they come from. The `guard-delivery`
requirement on notes gains that exception.

**D12. A move works out every repository's diff first.** Owner's decision. In a scratch copy of each governed
repository's `main`, run `openspec update` and `openspec init --scope project --tools claude` at the new version, and
read the whole diff, because an update can change more than the skills' `generatedBy` stamp (2.4.1 rewrote the six
skills and added a seventh, a link and a config line). What lands in delivered files is regenerated here and delivered.
Anything else, such as a new link or a config line, gets a small pull request in each repository, blocked by the move's
issue. `docs/tool-versions.md` and the weekly issue's body both say so.

## Risks / Trade-offs

- [A release stricter than the pin lands on another repository's `main` by delivery] → the procedure's run over each
  `main`, now with open pull requests as well. 2.4.1 passes on all of them (proposal, Impact).
- [npm's `latest` tag is moved back, or briefly points at a bad release] → the issue names the version and links the
  releases. A person still decides whether to move the pin. Nothing moves on its own.
- [The scheduled workflow is switched off after 60 days without activity] → it joins `watched-schedules.json` (D6).
- [The delivery rewrites the skills on the targets' `main` while sessions there use them] → the 2.4.1 skills keep the
  six names and their behaviour; sessions pick them up at their next start.
- [`SKILL_LINKS_PENDING` outlives its follow-ups] → its own follow-up issue, blocked by the three, removes it.

## Migration Plan

Each target already holds the six `openspec-*` skills and `.openspec-target`, which a create with
`overwrite_on_create = false` would fail on, so `tofu/imports.tf` imports those seven files in troupe, website and
claude-plugins, as troupe's first guard files were; the plan then updates them in place. None holds the router, whose
import would 404, so its four files are created. The pull request's own plan is the evidence: 21 imports and 12
creates under `.agents/skills/`.

Merge, then the owner approves the delivery plan. After the apply, check that `guard.yml` in troupe, website and
claude-plugins pins 2.4.1, that their `.agents/skills/` match this repository's, and that their `guard` check on `main`
passes, with `skill-links` reporting the router's link as pending. Then the three follow-ups, then the one that ends
the exemption. Rollback: revert the merge and deliver again.
