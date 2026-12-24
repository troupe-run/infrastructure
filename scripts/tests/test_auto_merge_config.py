"""auto-merge.toml: the safe-PR rule's settings, read strictly (spec: auto-merge; design D4)."""

import re
from pathlib import Path

import pytest

import auto_merge as am
import guard

REPO = Path(__file__).resolve().parents[2]

MINIMAL = """\
version = 1

[defaults]
max_lines = 800
max_test_lines = 1600
max_files = 30
max_function_complexity = 15
max_complexity_increase = 40
generated = ["**/fixtures/**/*.json"]
prose = ["openspec/**/*.md"]
tests = ["**/tests/**"]
complexity_exclude = ["**/tests/**"]
languages = ["python"]
protected = [".github/**"]
rerunners = ["github-actions[bot]"]

[defaults.lockfiles]
"uv.lock" = "pyproject.toml"

[dependabot]
updates = ["minor", "patch"]
manifests = ["**/pyproject.toml", "**/package.json"]
lockfiles = ["**/uv.lock", "**/package-lock.json"]
pushers = ["dependabot[bot]"]
actions = [".github/workflows/*.yml"]

[repositories.troupe]
protected = ["**/*masking*.py"]

[repositories.infrastructure]
max_lines = 100

[repositories.website]

[repositories.claude-plugins]
"""


@pytest.mark.auto_merge
def test_the_committed_config_gives_every_repository_the_owners_limits() -> None:
    config = am.read_config(REPO)
    assert set(config.repositories) == {"troupe", "infrastructure", "website", "claude-plugins"}
    for rules in config.repositories.values():
        assert rules.limits == am.Limits(800, 1600, 30, 15, 40)


@pytest.mark.auto_merge
def test_the_committed_config_protects_the_rules_own_files_and_troupes_masking() -> None:
    config = am.read_config(REPO)
    infrastructure = config.repositories["infrastructure"]
    for path in ("auto-merge.toml", "scripts/auto_merge.py", "tofu/main.tf", "oob/README.md",
                 ".github/workflows/auto-merge.yml"):  # fmt: skip
        assert infrastructure.is_protected(path), path
    for path in (
        "scripts/dependabot_issues.py",
        "scripts/quality_audit.py",
        "scripts/mutation.json",
        "pyproject.toml",
    ):
        assert infrastructure.is_protected(path), path
    troupe = config.repositories["troupe"]
    assert troupe.is_protected("packages/troupe/src/troupe/core/masking.py")
    assert troupe.is_protected("packages/troupe-plugin-sdk/src/troupe_plugin_sdk/credential.py")
    assert not troupe.is_protected("packages/troupe/src/troupe/core/runner.py")
    assert not config.repositories["website"].is_protected("src/pages/index.astro")


@pytest.mark.auto_merge
@pytest.mark.parametrize("repository", ["troupe", "infrastructure", "website", "claude-plugins"])
def test_what_defines_green_is_protected_everywhere(repository: str) -> None:
    """Owner, 2026-11-20 (#359's review): a pull request can't make its own check pass."""
    rules = am.read_config(REPO).repositories[repository]
    for path in ("scripts/check.py", "scripts/check-paths.toml", "pyproject.toml", "package.json"):
        assert rules.is_protected(path), path


@pytest.mark.auto_merge
@pytest.mark.parametrize("repository", ["troupe", "infrastructure", "website", "claude-plugins"])
def test_the_guard_and_every_module_it_imports_are_protected_everywhere(repository: str) -> None:
    """The guard's rules live in guard.py's modules since #350 (split-guard-modules), so a change to
    one is the owner's to merge, as a change to guard.py is, from the config alone."""
    rules = am.read_config(REPO).repositories[repository]
    for path in ("scripts/guard.py", *guard.GUARD_MODULES):
        assert rules.is_protected(path), path


@pytest.mark.auto_merge
def test_claude_plugins_protects_its_check_catalogue_hooks_and_mcp_servers_not_its_skills() -> None:
    """govern-claude-plugins design D5: what the check trusts, where plugins come from, and what a
    plugin runs on a user's machine are the owner's to merge; a skill's text isn't."""
    rules = am.read_config(REPO).repositories["claude-plugins"]
    for path in (
        "scripts/catalogue.py",
        "scripts/tests/test_catalogue.py",
        ".claude-plugin/marketplace.json",
        "plugins/workflow/hooks/hooks.json",
        "plugins/workflow/hooks/session_start.py",
        "hooks/hooks.json",
        "plugins/workflow/.mcp.json",
        ".mcp.json",
    ):
        assert rules.is_protected(path), path
    for path in (
        "plugins/workflow/skills/worker/SKILL.md",
        "plugins/workflow/.claude-plugin/plugin.json",
        "README.md",
    ):
        assert not rules.is_protected(path), path


@pytest.mark.auto_merge
@pytest.mark.parametrize("repository", sorted(guard.RELEASE_REPOSITORIES))
def test_release_pleases_config_is_protected_where_it_releases(repository: str) -> None:
    """What's released, and at which version, is the owner's to merge in each repository whose
    release branches the guard exempts (spec: auto-merge-protected; release-claude-plugins design
    D4)."""
    rules = am.read_config(REPO).repositories[repository.split("/")[1]]
    for path in ("release-please-config.json", ".release-please-manifest.json"):
        assert rules.is_protected(path), path


@pytest.mark.auto_merge
@pytest.mark.parametrize("repository", ["troupe", "infrastructure", "website", "claude-plugins"])
def test_every_gitattributes_is_protected_everywhere(repository: str) -> None:
    """The review reads `generated-by` from every .gitattributes in the base's tree, nested ones
    too, so a merged one makes later reviews skip a file (spec: auto-merge-protected; #603, D2)."""
    rules = am.read_config(REPO).repositories[repository]
    for path in (".gitattributes", "src/.gitattributes", "packages/x/src/.gitattributes"):
        assert rules.is_protected(path), path


@pytest.mark.auto_merge
@pytest.mark.parametrize("repository", ["troupe", "infrastructure", "website", "claude-plugins"])
def test_every_path_the_review_restores_is_protected_everywhere(repository: str) -> None:
    """The review session runs with these paths as the base has them, so a merged change to one
    steers every later review. Each is protected as itself and as a directory, since the action
    restores whatever is there (design D3, D4). Read from the workflow, so a newly restored path
    fails here until auto-merge.toml protects it."""
    from test_claude_review_workflow import restored, review

    paths = restored(review())
    assert paths is not None
    assert {"CLAUDE.md", ".mcp.json", ".ripgreprc", ".claude"} <= paths, paths
    rules = am.read_config(REPO).repositories[repository]
    unprotected = [
        path for p in sorted(paths) for path in (p, f"{p}/x") if not rules.is_protected(path)
    ]
    assert unprotected == []


@pytest.mark.auto_merge
def test_a_nested_claude_md_isnt_protected() -> None:
    """The action restores the root paths only, and the review reads only the root CLAUDE.md
    (design D5)."""
    troupe = am.read_config(REPO).repositories["troupe"]
    assert not troupe.is_protected("packages/troupe/CLAUDE.md")


@pytest.mark.auto_merge
def test_a_packages_own_manifest_isnt_the_root_one() -> None:
    troupe = am.read_config(REPO).repositories["troupe"]
    assert not troupe.is_protected("packages/troupe/pyproject.toml")
    assert not troupe.is_protected("packages/troupe/src/troupe/core/runner.py")


def test_a_repositorys_protected_list_adds_to_the_defaults() -> None:
    troupe = am.parse_config(MINIMAL).repositories["troupe"]
    assert troupe.is_protected(".github/workflows/ci.yml")
    assert troupe.is_protected("plugins/x/src/x/masking.py")


def test_a_repositorys_limit_replaces_the_defaults_for_it_alone() -> None:
    config = am.parse_config(MINIMAL)
    assert config.repositories["infrastructure"].limits.max_lines == 100
    assert config.repositories["troupe"].limits.max_lines == 800


def test_generated_and_prose_paths_are_told_apart() -> None:
    rules = am.parse_config(MINIMAL).repositories["website"]
    assert rules.is_generated("fixtures/a.json")
    assert rules.is_generated("tests/fixtures/b/c.json")
    assert rules.is_prose("openspec/changes/x/design.md")
    assert not rules.is_generated("src/a.py")
    assert not rules.is_prose("src/a.py")
    # A lock file is generated only beside its owner, which the size check asks git (D3).
    assert not rules.is_generated("uv.lock")
    assert (rules.lock_owner("uv.lock"), rules.lock_owner("a/uv.lock")) == ("pyproject.toml",) * 2
    assert rules.lock_owner("uv.lock.py") is None


@pytest.mark.parametrize("key", ["generated", "prose"])
@pytest.mark.parametrize(
    "glob", ["**/fixtures/**", "docs/*", "**/test_*", "*.*", "**", "openspec/**/*.[ch]"]
)
def test_an_exclusion_that_names_no_kind_fails(key: str, glob: str) -> None:
    """A folder alone would take code out of the counts (owner, 2026-12-24, #649; D1)."""
    old = {"generated": '["**/fixtures/**/*.json"]', "prose": '["openspec/**/*.md"]'}[key]
    text = MINIMAL.replace(f"{key} = {old}", f'{key} = ["{glob}"]', 1)
    assert text != MINIMAL
    with pytest.raises(am.AutoMergeError, match=re.escape(f"`defaults.{key}` can't hold '{glob}'")):
        am.parse_config(text)


@pytest.mark.parametrize(
    "glob", ["**/fixtures/**/*.json", "web/tsconfig*.json", "LICENSE", "*_test.py"]
)
def test_an_exclusion_that_names_a_kind_is_read(glob: str) -> None:
    text = MINIMAL.replace('generated = ["**/fixtures/**/*.json"]', f'generated = ["{glob}"]', 1)
    assert am.parse_config(text).repositories["troupe"].generated == (glob,)


@pytest.mark.auto_merge
def test_the_committed_exclusions_leave_out_data_and_prose_and_count_code() -> None:
    """The spec's scenarios on the committed config: data and prose by kind, code anywhere."""
    rules = am.read_config(REPO).repositories["troupe"]
    for path in ("tests/fixtures/milestones.json", "plugins/r/fixtures/run/recording.jsonl",
                 "fixtures/notes/a.md"):  # fmt: skip
        assert rules.is_generated(path), path
    for path in ("openspec/changes/x/design.md", "docs/guide.md", "openspec/config.yaml"):
        assert rules.is_prose(path), path
    code = ("fixtures/hooks/check.py", "openspec/changes/x/split_tests.py", "docs/build.py",
            "fixtures/x/pyproject.toml", "fixtures/claude/stream-error", "uv.lock")  # fmt: skip
    for path in code:
        assert not rules.is_generated(path), path
        assert not rules.is_prose(path), path
    assert dict(rules.lockfiles) == {
        "uv.lock": "pyproject.toml",
        "package-lock.json": "package.json",
        ".terraform.lock.hcl": "*.tf",
        "terraform.tfstate": "*.tf",
    }


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (("max_lines = 800", "max_line = 800"), "defaults.max_line"),
        (("max_files = 30", 'max_files = "30"'), "defaults.max_files"),
        (
            ("max_function_complexity = 15", "max_function_complexity = -1"),
            "defaults.max_function_complexity",
        ),
        (
            ("max_complexity_increase = 40", "max_complexity_increase = true"),
            "defaults.max_complexity_increase",
        ),
        (('languages = ["python"]', 'languages = ["cobol"]'), "defaults.languages"),
        (('prose = ["openspec/**/*.md"]', 'prose = "openspec/**/*.md"'), "defaults.prose"),
        (("max_test_lines = 1600", "max_test_lines = -1"), "defaults.max_test_lines"),
        (("max_test_lines = 1600\n", ""), "defaults.max_test_lines"),
        (("max_lines = 100", "max_test_lines = 1.5"), "repositories.infrastructure.max_test_lines"),
        (('[defaults.lockfiles]\n"uv.lock" = "pyproject.toml"\n', ""), "defaults.lockfiles"),
        (
            ('"uv.lock" = "pyproject.toml"', '"**/uv.lock" = "pyproject.toml"'),
            "defaults.lockfiles.**/uv.lock",
        ),
        (
            ('"uv.lock" = "pyproject.toml"', '"uv.lock" = "x/pyproject.toml"'),
            "defaults.lockfiles.uv.lock",
        ),
        (('"uv.lock" = "pyproject.toml"', '"uv.lock" = 1'), "defaults.lockfiles.uv.lock"),
        (('"uv.lock" = "pyproject.toml"', '"uv.lock" = "*"'), "defaults.lockfiles.uv.lock"),
        (("[repositories.website]\n", ""), "repositories.website"),
        (
            ("[repositories.website]\n", "[repositories.website]\n[repositories.dotgithub]\n"),
            "repositories.dotgithub",
        ),
        (("max_lines = 100", "max_lines = 1.5"), "repositories.infrastructure.max_lines"),
        (("max_lines = 100", "generated = []"), "repositories.infrastructure.generated"),
        (("version = 1", "version = 2"), "version"),
        (('updates = ["minor", "patch"]', 'updates = ["breaking"]'), "dependabot.updates"),
        (('updates = ["minor", "patch"]', 'updates = "minor"'), "dependabot.updates"),
        (('pushers = ["dependabot[bot]"]', 'pusher = ["dependabot[bot]"]'), "dependabot.pusher"),
        (('pushers = ["dependabot[bot]"]\n', ""), "dependabot.pushers"),
        (("[dependabot]\n", "[dependabot]\nreview = false\n"), "dependabot.review"),
        (('rerunners = ["github-actions[bot]"]\n', ""), "defaults.rerunners"),
        (
            ('rerunners = ["github-actions[bot]"]', 'rerunners = "github-actions[bot]"'),
            "defaults.rerunners",
        ),
        (("max_lines = 100", "rerunners = []"), "repositories.infrastructure.rerunners"),
        (('actions = [".github/workflows/*.yml"]\n', ""), "dependabot.actions"),
        (('actions = [".github/workflows/*.yml"]', "actions = true"), "dependabot.actions"),
        (('tests = ["**/tests/**"]\n', ""), "defaults.tests"),
        (('tests = ["**/tests/**"]', 'tests = "**/tests/**"'), "defaults.tests"),
        (("max_lines = 100", 'tests = ["**/tests/**"]'), "repositories.infrastructure.tests"),
        (
            ('protected = ["**/*masking*.py"]', 'unprotected = ["x.py"]'),
            "repositories.troupe.unprotected",
        ),
        (
            ('protected = ["**/*masking*.py"]', 'protected = ["src/**"]\nunprotected = "src/a.py"'),
            "repositories.troupe.unprotected",
        ),
        (
            (
                'protected = ["**/*masking*.py"]',
                'protected = [".x/**"]\nunprotected = [".github/a.yml"]',
            ),
            "repositories.troupe.unprotected",
        ),
    ],
)
def test_a_bad_config_fails_naming_the_key(change: tuple[str, str], named: str) -> None:
    old, new = change
    assert old in MINIMAL
    with pytest.raises(am.AutoMergeError, match=re.escape(f"`{named}`")):
        am.parse_config(MINIMAL.replace(old, new, 1))


@pytest.mark.auto_merge
def test_the_committed_config_lets_dependabots_minor_and_patch_updates_through() -> None:
    """Owner, 2026-11-28 (#427) and 2026-12-01 (#447): minor and patch, versions only."""
    dependabot = am.read_config(REPO).dependabot
    assert dependabot.updates == ("minor", "patch")
    assert dependabot.pushers == ("dependabot[bot]", "troupe-run-dependabot[bot]")
    for path in ("pyproject.toml", "plugins/runner-openai/pyproject.toml", "package.json"):
        assert dependabot.is_manifest(path), path
    for path in ("uv.lock", "package-lock.json", "packages/a/uv.lock"):
        assert dependabot.is_lockfile(path), path
    for path in (".github/workflows/ci.yml", "requirements.txt", "src/a.py"):
        assert not dependabot.is_manifest(path), path
        assert not dependabot.is_lockfile(path), path


@pytest.mark.auto_merge
def test_the_committed_config_names_github_actions_as_the_only_rerunner() -> None:
    """Owner, 2026-12-16 (#585): rerun-capacity re-runs with the workflow's token."""
    for rules in am.read_config(REPO).repositories.values():
        assert rules.rerunners == ("github-actions[bot]",)


@pytest.mark.auto_merge
def test_the_committed_config_reads_workflows_as_actions_files_and_nothing_else() -> None:
    """Owner, 2026-12-16 (#588): Actions updates change only `.github/workflows/`."""
    dependabot = am.read_config(REPO).dependabot
    for path in (".github/workflows/ci.yml", ".github/workflows/release.yaml"):
        assert dependabot.is_actions(path), path
    for path in (
        ".github/dependabot.yml",
        ".github/actions/setup/action.yml",
        ".github/workflows/sub/ci.yml",
        "ci.yml",
        "pyproject.toml",
    ):
        assert not dependabot.is_actions(path), path


def test_a_repositorys_own_protected_entries_are_kept_apart_from_the_defaults() -> None:
    config = am.parse_config(MINIMAL)
    assert config.repositories["troupe"].own_protected == ("**/*masking*.py",)
    assert config.repositories["troupe"].protected == (".github/**", "**/*masking*.py")
    assert config.repositories["website"].own_protected == ()


def test_no_actions_files_listed_turns_actions_updates_off() -> None:
    config = am.parse_config(
        MINIMAL.replace('actions = [".github/workflows/*.yml"]', "actions = []")
    )
    assert config.dependabot.actions == ()
    assert not config.dependabot.is_actions(".github/workflows/ci.yml")


def test_a_missing_dependabot_table_is_named() -> None:
    start = MINIMAL.index("[dependabot]")
    end = MINIMAL.index("[repositories.troupe]")
    with pytest.raises(am.AutoMergeError, match=re.escape("`dependabot` is required")):
        am.parse_config(MINIMAL[:start] + MINIMAL[end:])


def test_no_update_type_listed_turns_the_dependabot_path_off() -> None:
    config = am.parse_config(MINIMAL.replace('updates = ["minor", "patch"]', "updates = []", 1))
    assert config.dependabot.updates == ()


def test_a_missing_default_is_named() -> None:
    with pytest.raises(am.AutoMergeError, match=re.escape("`defaults.protected` is required")):
        am.parse_config(MINIMAL.replace('protected = [".github/**"]\n', "", 1))


def test_a_missing_file_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(am.AutoMergeError, match=re.escape("auto-merge.toml is missing")):
        am.read_config(tmp_path)


def test_invalid_toml_is_an_error() -> None:
    with pytest.raises(am.AutoMergeError, match="isn't valid TOML"):
        am.parse_config("version = ")


def test_unprotecting_a_default_entrys_path_names_the_entry() -> None:
    text = MINIMAL.replace(
        'protected = ["**/*masking*.py"]', 'protected = [".x/**"]\nunprotected = [".github/a.yml"]'
    )
    with pytest.raises(am.AutoMergeError, match=re.escape("default entry `.github/**`")):
        am.parse_config(text)


def test_an_unprotected_pattern_that_overlaps_a_default_entry_is_legal_and_lifts_only_its_own() -> (
    None
):
    text = MINIMAL.replace(
        'protected = ["**/*masking*.py"]', 'protected = ["src/**"]\nunprotected = ["**/*.yml"]'
    )
    troupe = am.parse_config(text).repositories["troupe"]
    assert troupe.is_protected(".github/workflows/ci.yml")
    assert not troupe.is_protected("src/a.yml")
    assert troupe.is_protected("src/a.py")


@pytest.mark.auto_merge
def test_the_committed_test_patterns_cover_each_repositorys_layout() -> None:
    rules = am.read_config(REPO).repositories["troupe"]
    for path in (
        "packages/troupe/tests/unit/test_x.py",
        "scripts/tests/test_x.py",
        "tests/e2e/header.spec.ts",
        "tests/unit/clock.test.ts",
        "src/x.test.ts",
        "src/components/__tests__/x.tsx",
        "packages/troupe/conftest.py",
    ):
        assert rules.is_test(path), path
    for path in ("packages/troupe/src/troupe/core/x.py", "scripts/auto_merge.py", "src/x.ts"):
        assert not rules.is_test(path), path


@pytest.mark.auto_merge
def test_the_committed_config_unprotects_only_infrastructures_six_entries() -> None:
    """Owner, 2026-12-17 (#587): fail closed; docs/protected-scripts.md gives each reason."""
    config = am.read_config(REPO)
    infrastructure = config.repositories["infrastructure"]
    assert infrastructure.unprotected == (
        "scripts/tests/**",
        "scripts/claude_settings.py",
        "scripts/dependabot_config.py",
        "scripts/generated_files.py",
        "scripts/mutation_locator_check.py",
        "scripts/watched-schedules.json",
    )
    for name in ("troupe", "website", "claude-plugins"):
        assert config.repositories[name].unprotected == (), name
    for path in ("scripts/tests/test_check.py", "scripts/claude_settings.py"):
        assert not infrastructure.is_protected(path), path
    for path in ("scripts/auto_merge_git.py", "scripts/runner_capacity.py", "scripts/new.py"):
        assert infrastructure.is_protected(path), path
