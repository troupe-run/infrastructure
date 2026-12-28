# The Claude Code plugins

Each governed repository's `.claude/settings.json` also turns on the org's Claude Code plugins, from the `troupe-run`
marketplace (`troupe-run/claude-plugins`; spec: `claude-plugins`). `tofu/claude-plugins.json` says which plugins each
repository enables: `troupe-coordination` and `troupe-rules` in all four, and `troupe-decisions` in troupe. Its
`required` list names the plugins every repository must enable: `troupe-rules`, whose `SessionStart` hook puts the
org's working rules in context and holds their only copy. The check refuses an entry that leaves a required plugin
out, and any policy key it doesn't know. The guard's hooks are still edited by hand in this repository's
`.claude/settings.json`; `uv run scripts/claude_settings.py` then writes the plugin keys into it and each target's
whole file into `tofu/claude-settings/<repository>.json`, which is what that target receives. The check fails while
any of them is out of date.

Enabling a plugin in a project's settings doesn't install it. Claude Code reads these entries only in a folder you
trust, and you install each plugin once per clone:

```console
claude plugin install troupe-coordination@troupe-run --scope project
claude plugin install troupe-rules@troupe-run --scope project
```

To turn one off on your machine, set it to `false` in `.claude/settings.local.json`; `false` in your user settings
doesn't override the project. A plugin's skills are namespaced, as in `/troupe-coordination:worker`.

The marketplace updates itself (`autoUpdate` in the policy). After a session starts, Claude Code refreshes it and
updates each plugin you've installed whose version a release has changed; a commit to `main` alone reaches no one. The
new version loads when you run `/reload-plugins`, or at your next launch. On a machine where updates are turned off
(`DISABLE_AUTOUPDATER`), run `claude plugin update` yourself.
