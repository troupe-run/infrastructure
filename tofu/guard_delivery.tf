# The files every governed repository runs from here: the guard's, the quality gates' measures
# (spec: quality-gates), Claude's review workflow (spec: pr-review; claude-pr-review design D6),
# the dispatcher that starts dependabot-issues (spec: dependency-updates; dependabot-issues-on-events
# design D2), and, to the repositories scripts/mutation.json lists, the pull request mutation report
# (spec: mutation-testing; lint-mutation design D9; quality-scope design D3). Their source is this
# repository
# (spec: guard-delivery, design D2), and the App commits them straight to main.

locals {
  # Each governed repository other than this one, which is the source. A repository joins only
  # once its main holds openspec/ and scripts/check.py (spec: guard-delivery; govern-website D1).
  guard_targets = toset([
    module.repo_troupe.name,
    module.repo_website.name,
    module.repo_claude_plugins.name,
  ])

  guard_files = toset([
    "scripts/guard.py",
    # The modules guard.py imports, split from it to keep each file short enough to review in one read
    # (#350; split-guard-modules design D5). GUARD_MODULES in scripts/guard_facts.py names the same
    # files, and a test checks the two agree.
    "scripts/guard_facts.py",
    "scripts/guard_commits.py",
    "scripts/guard_shell.py",
    "scripts/guard_gh_words.py",
    "scripts/guard_pr.py",
    "scripts/guard_gh.py",
    "scripts/guard_push.py",
    "scripts/guard_claude.py",
    "scripts/guard_range.py",
    "scripts/guard_github.py",
    "scripts/guard_wording.py",
    # The pytest adapter for the guard's tag check (commit-check-paths design D9).
    "scripts/guard_pytest.py",
    # The merge gates' measures, so every repository measures alike (spec: quality-gates;
    # quality-gates design D1). Each repository's thresholds stay in its own quality-gates.toml.
    "scripts/quality_gates.py",
    # Their dependency audit and weekly report, split from quality_gates.py to keep each file short
    # enough to review in one read (#271; gate-files design D8).
    "scripts/quality_audit.py",
    ".githooks/pre-commit",
    ".githooks/commit-msg",
    ".githooks/pre-push",
    ".claude/settings.json",
    ".github/workflows/guard.yml",
    # Claude's pull request review (spec: pr-review).
    ".github/workflows/claude-review.yml",
    # Starts infrastructure's dependabot-issues when Dependabot acts there (spec:
    # dependency-updates; dependabot-issues-on-events design D2).
    ".github/workflows/dependabot-dispatch.yml",
    # Relays a `hold` label change to the dispatcher as a run with no permissions or secrets, since
    # GitHub blocks pull_request_target without an Actions event policy (spec: dependency-updates;
    # hold-label-relay design D1).
    ".github/workflows/hold-label.yml",
    # Re-runs a run whose only failures are jobs GitHub couldn't get a runner for, and the script
    # that tells such a job from a failure, which aggregate checks call too (spec:
    # runner-capacity; rerun-never-started-jobs design D7).
    ".github/workflows/rerun-capacity.yml",
    "scripts/runner_capacity.py",
    # Its hourly sweep, which re-runs such a run until 24 hours after its first attempt, and
    # Dependabot's runs too (spec: runner-capacity; pace-capacity-retries design D2).
    "scripts/runner_capacity_sweep.py",
    # Which paths a pull request's CI scopes by: an OpenSpec-only push since a head CI passed
    # runs only what it changed (spec: ci-paths; archive-in-last-commit design D4).
    "scripts/ci_paths.py",
    # OpenSpec's skills, as `openspec update` writes them at the version guard.yml pins, so every
    # repository has the same skills and a move regenerates once, here (spec: guard-delivery;
    # openspec-2-4-1 design D7, D8). Not their .claude/skills/ links, which are symlinks a
    # delivery can't write: each repository keeps its own, and skill-links checks them (D9).
    # Nor openspec/config.yaml, which is each repository's own.
    ".agents/skills/.openspec-target",
    ".agents/skills/openspec/SKILL.md",
    ".agents/skills/openspec/references/answers.md",
    ".agents/skills/openspec/references/project-config.md",
    ".agents/skills/openspec/references/where-things-stand.md",
    ".agents/skills/openspec-apply-change/SKILL.md",
    ".agents/skills/openspec-archive-change/SKILL.md",
    ".agents/skills/openspec-explore/SKILL.md",
    ".agents/skills/openspec-propose/SKILL.md",
    ".agents/skills/openspec-sync-specs/SKILL.md",
    ".agents/skills/openspec-update-change/SKILL.md",
  ])

  # Mutation testing of each ready pull request's changes, as a report that never blocks (spec:
  # mutation-testing; lint-mutation design D9), with the scripts and settings it runs. Delivered
  # only to the targets scripts/mutation.json's `repositories` names: the one list of repositories
  # that get coverage and mutation testing (#332; quality-scope design D3). Taking one off the list
  # deletes these files there.
  mutation_report_files = toset([
    ".github/workflows/mutation-pr.yml",
    "scripts/mutation.json",
    "scripts/mutation_children.py",
    "scripts/mutation_pr.py",
    "scripts/mutation_report.py",
    "scripts/mutation_run.py",
    "scripts/mutation_settings.py",
    # Survivors' diffs in one process, which mutation_run.py runs with mutmut's interpreter (#404).
    "scripts/mutation_show.py",
    # The scheduled run's kept mutmut state, which mutation_run.py imports (#378).
    "scripts/mutation_state.py",
  ])

  mutation_listed = toset(keys(jsondecode(file("${path.module}/../scripts/mutation.json")).repositories))

  # What each target receives, apart from its list.
  guard_target_files = {
    for repository in local.guard_targets : repository => setunion(
      local.guard_files,
      contains(local.mutation_listed, repository) ? local.mutation_report_files : toset([]),
    )
  }

  # The list a receiving repository holds (spec: guard-delivery). Generated from what it receives,
  # so it can't disagree with what is delivered; its presence is what turns on the delivered-file
  # rule. It names the Dependabot configuration delivered beside the guard too (dependabot.tf;
  # spec: dependency-updates), so the rule covers that file as well.
  guard_list_path = ".github/guard-delivery.json"
  guard_lists = {
    for repository, files in local.guard_target_files : repository => "${jsonencode({
      source = "troupe-run/infrastructure"
      files  = sort(concat(tolist(files), [local.guard_list_path, local.dependabot_path]))
    })}\n"
  }

  guard_sources = {
    for source in setunion(local.guard_files, local.mutation_report_files) :
    source => file("${path.module}/../${source}")
  }

  # Each target's own .claude/settings.json: the guard's hooks with the plugins tofu/claude-plugins.json
  # gives it, which scripts/claude_settings.py generates (spec: claude-plugins; plugin-settings-531
  # design D4). Every other delivered file has one source for every target. A target with no
  # generated copy fails here, naming the file.
  claude_settings_path = ".claude/settings.json"
  claude_settings = {
    for repository in local.guard_targets :
    repository => file("${path.module}/claude-settings/${repository}.json")
  }

  guard_deliveries = merge(
    {
      for pair in flatten([
        for repository, files in local.guard_target_files : [
          for source in files : {
            repository = repository
            file       = source
            content = (
              source == local.claude_settings_path
              ? local.claude_settings[repository]
              : local.guard_sources[source]
            )
          }
        ]
      ]) : "${pair.repository}:${pair.file}" => pair
    },
    {
      for repository, list in local.guard_lists : "${repository}:${local.guard_list_path}" => {
        repository = repository, file = local.guard_list_path, content = list
      }
    },
  )
}

resource "github_repository_file" "guard" {
  for_each = local.guard_deliveries

  # content is sensitive, so a plan shows its hash in commit_message, not the file (spec:
  # ci-apply; truncate-long-plans D7). It's reviewed in the pull request's diff of its source.
  repository          = each.value.repository
  branch              = "main"
  file                = each.value.file
  content             = sensitive(each.value.content)
  overwrite_on_create = false

  # After each receiving repository's ruleset, which lets the App push (design D5). Without
  # this the deliveries race the bypass, and one that lands first is refused with a 409. After the
  # Dependabot branch rulesets too, so the guard's exemption never arrives before the reservation
  # it trusts (dependabot-exemption design D7), and after the release branch rulesets for the
  # same reason (release-claude-plugins design D3). After the review's model variable, which the
  # delivered review workflow fails without (review-covers-the-diff design D6).
  depends_on = [
    module.repo_troupe,
    module.repo_website,
    module.repo_claude_plugins,
    github_repository_ruleset.dependabot_branches,
    github_repository_ruleset.release_branches,
    github_repository_ruleset.release_branches_claude_plugins,
    github_actions_variable.review_model,
  ]

  # Changes exactly when the content does, so a delivery never reuses an earlier message
  # (design D3).
  commit_message = "chore(guard): deliver ${each.value.file} ${substr(sha256(each.value.content), 0, 12)} from troupe-run/infrastructure"
}
