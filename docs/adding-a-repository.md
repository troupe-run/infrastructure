# Adding a repository

How a repository in the org comes to be managed here (spec: repositories). There are two ways:

- **Import one that exists,** in one change. Add it to the `troupe-run-infrastructure` App's installation first, and
  update the list in `oob/README.md`. Without the App, OpenTofu sees only the repository's public view. Declare its
  module in `tofu/repositories.tf`, its `import` blocks in `tofu/imports.tf`, and its place in every list
  `scripts/check.py` then names.
- **Let OpenTofu create it,** in two changes. GitHub refuses an App token that names a repository that doesn't exist, and the
  first commit has to be pushed before a ruleset refuses direct pushes.
  1. Declare its module with `main_ruleset = "none"` and no `import` block, and give it an entry in
     `tofu/labels/dependabot.json`. `scripts/check.py` keeps it out of the milestones, the `oob/` records and the
     App-token steps for now, and every plan warns that its `main` isn't protected.
  2. After the apply, push its first commit. Then, in the second change, remove `main_ruleset = "none"`, declare its
     required checks and its merge queue, and add the repository to every list `scripts/check.py` names. Before that
     change merges, the owner adds the repository to the installation of each App whose check it requires, such as
     `dco`: until then GitHub refuses the ruleset, and the apply fails part way. The owner also links the roadmap board
     to it (`projects.json` in `oob/README.md`), or the drift job reports the missing link.

  If the first apply creates the repository and then fails with a 403 or 404, the App can't reach it: add it to the
  App's installation and re-run the plan. If that plan wants to replace the repository, `prevent_destroy` refuses it.
  While it's still empty, the owner can delete it on GitHub, and the next plan creates it again.

Either way, a new repository gets the "protect main" ruleset unless its `module` block sets `main_ruleset` to
`app-only` or `none`. It gets Dependabot alerts and security updates, secret scanning and push protection from the
module too. Its dependency graph, which Dependabot needs, is turned on by the org's code security configuration: once
the repository is protected, add it to `oob/code-security.json` and have the owner attach the configuration to it if
GitHub hasn't (`oob/README.md`).
