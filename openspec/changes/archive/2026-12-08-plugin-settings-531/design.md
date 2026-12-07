# Design

## Context

See proposal.md for why. What this builds on:

- `tofu/guard_delivery.tf` delivers each file in `guard_files` to every guard target with the content of one source,
  `file("../<path>")` (`guard_sources`). `.claude/settings.json` is one of them, so troupe, website and
  claude-plugins hold the same bytes as this repository's own file today.
- The Dependabot configurations are the precedent for a per-repository delivered file: `scripts/dependabot_config.py`
  writes `tofu/dependabot/<repository>.yml` from a policy, OpenTofu delivers each with `file()`, and
  `test_the_generated_files_are_up_to_date` fails while one is stale.
- `scripts/delivery_preview.py` evaluates the locals of `guard_delivery.tf` and `dependabot.tf` with `tofu console`
  in a scratch module that links in the source directories, so a new directory the locals read must be linked too.
- The Claude Code docs, read 2026-12-07 (settings-reference, plugins/install, plugins/loading,
  plugins/host-marketplace, skills):
  - `extraKnownMarketplaces` maps a name to `{"source": {"source": "github", "repo": "<owner>/<repo>"}}` and an
    optional `autoUpdate`. `enabledPlugins` maps `<plugin>@<marketplace>` to a Boolean.
  - A project's `enabledPlugins` "doesn't install them, so each user installs them"
    (`claude plugin install <plugin>@<marketplace> --scope project`, once per clone). Claude Code fetches a plugin
    with an external source only when user, local, flag or managed settings set it to `true`, never project settings
    alone. Entries in a repository's settings are honoured only after the folder is trusted.
  - A person gets a new copy of a plugin only when its computed version changes: the `version` in `plugin.json`
    first, then the marketplace entry, then the commit SHA. Third-party marketplaces don't auto-update by default.
  - Plugin skills are namespaced (`/troupe-coordination:worker`), so a personal `worker` skill and the plugin's both
    load.
  - A person opts out of a project-enabled plugin with `false` in `.claude/settings.local.json`; `false` in user
    settings doesn't override the project.
- Claude's review in CI runs with `setting_sources: user` (`claude-review.yml`), so it reads no repository settings
  and is unaffected.

## Goals / Non-Goals

**Goals:**
- Each repository's plugins are declared once, and its delivered settings can't drift from that declaration.
- The guard's hooks keep one hand-edited source, this repository's `.claude/settings.json`.

**Non-Goals:**
- Installing the plugins for anyone, or pinning their version: the marketplace's releases are #521.
- Settings outside the repositories: the workspace folder, local overrides and personal skills (#518).

## Decisions

### D1. One policy file, `tofu/claude-plugins.json`

```json
{
  "marketplace": {"name": "troupe-run", "repo": "troupe-run/claude-plugins"},
  "repositories": {
    "claude-plugins": ["troupe-coordination"],
    "infrastructure": ["troupe-coordination"],
    "troupe": ["troupe-coordination", "troupe-decisions"],
    "website": ["troupe-coordination"]
  }
}
```

Plugins are listed by bare name; the generator adds `@troupe-run`, so a plugin from another marketplace can't be
written there at all, and a name holding `@` is refused (spec: claude-plugins). The marketplace may take an optional
`autoUpdate` Boolean, written to the marketplace entry only when present; it is omitted for now (D6).

Alternative: a key per repository in `tofu/repositories.tf` or `descriptions.json`. Rejected: those are GitHub
settings the provider applies, and this is file content; a separate policy keeps the generator's inputs in one file,
as `tofu/dependabot.json` does.

### D2. Generate files, don't template in OpenTofu

`scripts/claude_settings.py` reads this repository's `.claude/settings.json`, drops `extraKnownMarketplaces` and
`enabledPlugins`, and writes them back from the policy, right after `$schema`, for each repository: this one's into
`.claude/settings.json` itself, each guard target's into `tofu/claude-settings/<repository>.json`. It renders with
`json.dumps(indent=2)` and a final newline, which is how the current file is formatted, so the hooks' lines don't
move. `stale()` names each file that's missing, differs, or is no longer generated, and a test asserts it's empty, as
`dependabot_config.py` does. `--check` isn't needed: the test is the check.

Alternative: `jsonencode(merge(jsondecode(file(...)), {...}))` in `guard_delivery.tf`. Rejected: OpenTofu writes
compact JSON with its keys sorted, so the delivered file wouldn't look like its source, and the bytes a target gets
would be visible nowhere in the pull request (the plan shows only a hash). With generated files, the diff shows
exactly what each target receives.

### D3. The policy names exactly the governed repositories

The generator reads the guard's targets with `tofu_text.guard_targets`. The policy's repositories must be exactly
those targets plus `infrastructure`; a missing or extra one is named and the generator writes nothing. A target with
no generated file also fails in OpenTofu (D4).

### D4. The delivery reads the target's own copy

In `guard_delivery.tf`:

```hcl
claude_settings_path = ".claude/settings.json"
claude_settings = {
  for repository in local.guard_targets :
  repository => file("${path.module}/claude-settings/${repository}.json")
}
```

and `guard_deliveries` takes `local.claude_settings[pair.repository]` for that path, `local.guard_sources[...]`
otherwise. `file()` fails on a missing copy, naming it, so a new target can't be planned without one.
`.claude/settings.json` stays in `guard_files`, so the delivered list, the hook modes and the delivered-file rule are
unchanged. `delivery_preview.py` links `tofu/claude-settings` into its scratch module, as it does `tofu/dependabot`.
The preview's `executable()` still reads the source path's mode, which is right: no settings file is executable.

### D5. What runs which tests

`tofu/claude-plugins.json` and `tofu/claude-settings/**` get their own scope in `scripts/check-paths.toml`, and
`tofu/claude-settings/` joins `guard_tests_needed.DEPENDS_ON` beside `.claude/settings.json`, since it is now the
delivered content.

### D6. `autoUpdate` is left out for now

With both plugins at `0.1.0` until #521, auto-update would find nothing to update. Owner decision (2026-12-07):
leave it out now and decide it with #521, once versions move; the policy takes the flag, so that is a one-line change.

### D7. The delivered settings' sources take the owner's plan route

Claude's review of 18389eea raised it as a decision: `tofu/claude-settings/*.json` and `tofu/claude-plugins.json` are
`.json` under `tofu/`, so a member's pull request changing only them took the member route, whose plan runs with no
approval (`plan_route.member_data`). Until this change, every delivered file's source was under `scripts/`,
`.githooks/`, `.claude/` or `.github/`, all on the owner's route. These files now decide what runs in every session in
troupe, website and claude-plugins.

The owner decided (2026-12-08): they take the owner's route. `plan_route.DELIVERED_SOURCES` names them, and a change
to one adds a reason naming it as the source of a delivered file (spec: claude-plugins; `ci-apply`'s spec is at its
size limit). The alternative, accepting the member route because the merge and the apply are the owner's anyway and
the check holds each copy to the generator, was rejected: it costs one plan approval on changes whose apply needs the
owner's approval in any case, and it keeps "every delivered file's source plans on the owner's route" true.
`plan_route.py` runs from `main`'s checkout, so the rule applies from this pull request's merge. It doesn't change
what is delivered, so the owner's 0/3/0 plan stands.

## Risks / Trade-offs

- [Before #521, `0.1.0` names whatever `main` held at install time] → Two people's `0.1.0` can differ, and neither
  gets later commits without reinstalling. Enabling is still safe: it installs nothing and runs nothing, and the
  guard's hooks are unchanged. The PR says so, and #521's versions fix it.
- [A person who hasn't installed sees "isn't installed here" in `/plugin`'s Errors tab] → The docs give the install
  command; nothing else changes for them.
- [The generator owns two keys in a hand-edited file] → A hand edit to either key fails the check with the command
  that regenerates it; the hooks remain hand-edited.

## Migration Plan

1. Merge; CI's plan shows `.claude/settings.json` changing in troupe, website and claude-plugins, one change each, and
   no other delivered file.
2. The owner approves the apply; the App commits each target's copy to its `main`.
3. Rollback: revert the pull request; the next plan delivers the previous settings to all three targets.
