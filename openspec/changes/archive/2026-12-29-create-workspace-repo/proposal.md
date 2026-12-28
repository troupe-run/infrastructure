# Proposal

## Why

The orchestrator session starts in a folder that holds the org's repository clones and its own setup files. Those files
are now a local repository, and the owner wants it published as a public repository, `troupe-run/workspace` (#695).
OpenTofu creates it (owner, 2026-12-28), which no repository here has done before: each was created by hand and
imported. A pull request that names a repository that doesn't exist yet in the App-token steps fails its own plan, so
creating one takes two changes. This is the first (#696).

## What Changes

- OpenTofu creates `troupe-run/workspace`: public, empty, with its settings and labels. Issues and projects are on.
  Discussions, the wiki and Actions are off, because it runs no workflow.
- Its `main` has no ruleset yet, so the first commit can be pushed. The second change (#695) protects it.
- A repository with no ruleset on `main` is **unprotected**. Until it's protected, `scripts/check.py` refuses to let
  it join the lists that need it to exist: the milestones, the out-of-band records and the App-token steps. Once it's
  protected, the same tests require it in each.
- Every plan warns about an unprotected repository, so the second change can't be forgotten.
- workspace receives no delivered file and no Dependabot configuration, and a test holds that (owner, 2026-12-28).
- A new page, `docs/adding-a-repository.md`, moved out of the README, describes both routes: imported, or created by
  OpenTofu.

Out of scope, for the second change: the ruleset, DCO, the merge queue, the milestones, the board link, the
out-of-band records, the contributing guide's row and the licence requirement. The workspace's own files change in
that repository, not here.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repositories`: `workspace` joins the managed repositories, with Actions off; a repository OpenTofu creates is
  protected by a second change, and every plan reports it until then; workspace receives no delivered file.
- `milestones`: the milestones go to every managed repository whose `main` is protected.

## Impact

- `tofu/repositories.tf`, `tofu/modules/repository/` (a check block) and `tofu/labels/dependabot.json`.
- `scripts/tofu_text.py` and the tests that compare lists with the managed repositories.
- `README.md` and `docs/`, where they list the managed repositories.
- The apply creates one repository, its Actions, alert and security-update settings, and its labels. It changes nothing
  in an existing repository. No delivered file changes, so no guard target is affected.
