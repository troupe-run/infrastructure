"""Tasks 2.1-2.3: the git-level rules as pure decisions."""

import io
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import FAILING_CHECK, PASSING_CHECK, Repo, clean_env, git
from hypothesis import given
from hypothesis import strategies as st

import guard

# Rule: commit-message


@pytest.mark.parametrize(
    "message",
    [
        "feat(cli): add --version",
        "fix: handle an empty file",
        "feat(platform)!: change the lock API",
        "refactor!: drop the old path",
        "docs(openspec): plan the change\n\nA body.\n\nCo-Authored-By: x <y@z>",
        "# a comment line git leaves in\nci: run on Windows",
        "fixup! feat(cli): add --version",
        "squash! fix: handle an empty file",
        "amend! docs: tidy",
    ],
)
def test_conventional_and_autosquash_messages_are_accepted(message: str) -> None:
    assert guard.commit_message(message) == guard.ALLOW


@pytest.mark.parametrize(
    ("message", "in_fix"),
    [
        ("Add the version flag", "feat(cli): add --version"),
        ("feature: add --version", "feat, fix, docs"),
        ("feat:missing space", "Types:"),
        ("Feat: capitalised type", "Types:"),
        ('Revert "feat(cli): add --version"', "revert: <what is reverted>"),
        ("Merge branch 'main' into x", "rebase onto the target"),
        ("", "Types:"),
    ],
)
def test_other_messages_are_refused_with_the_expected_form(message: str, in_fix: str) -> None:
    decision = guard.commit_message(message)
    assert decision.rule == "commit-message"
    assert in_fix in decision.fix


SUBJECT = st.text(alphabet="abcdefghijklmnopqrstuvwxyz -,.'0123456789", min_size=1).filter(
    lambda s: not s.startswith(" ")
)
SCOPE = st.from_regex(r"\A[a-z0-9][a-z0-9-]{0,12}\Z")


@given(
    kind=st.sampled_from(guard.COMMIT_TYPES),
    scope=st.none() | SCOPE,
    breaking=st.booleans(),
    subject=SUBJECT,
)
def test_any_well_formed_conventional_first_line_is_accepted(
    kind: str, scope: str | None, breaking: bool, subject: str
) -> None:
    line = f"{kind}{f'({scope})' if scope else ''}{'!' if breaking else ''}: {subject}"
    assert guard.commit_message(line) == guard.ALLOW


@pytest.mark.parametrize("message", ["fixup! ", "squash! Add a thing", "fixup! fixup! "])
def test_an_autosquash_line_must_name_a_conventional_subject(message: str) -> None:
    """Found by hypothesis: 'fixup! ' alone used to be accepted."""
    assert guard.commit_message(message).rule == "commit-message"


def test_a_fixup_of_a_fixup_of_a_conventional_commit_is_accepted() -> None:
    assert guard.commit_message("fixup! fixup! feat(cli): add --version") == guard.ALLOW


@given(line=st.text(alphabet=st.characters(blacklist_characters=":\n\r#"), min_size=1))
def test_a_first_line_without_a_colon_is_always_refused(line: str) -> None:
    assert guard.commit_message(line).rule == "commit-message"


# Rule: schema-commit-type (#122)

ERROR_SCHEMA = "protocol/schemas/error.schema.json"


@pytest.mark.parametrize(
    "message",
    [
        "feat(protocol): add the notice schema",
        "fix: correct the error schema",
        "perf(protocol): flatten the schema",
        "revert: put the run fields back",
        "refactor(protocol)!: rename the run fields",
        "chore!: drop the old schema",
        "docs: describe it\n\nBREAKING CHANGE: the field is gone",
        "test: cover it\n\nBREAKING-CHANGE: the field is gone",
        "fixup! feat: add the notice schema",
        "squash! refactor!: rename the run fields",
        "Add a schema",
    ],
)
def test_a_schema_change_under_a_type_that_releases_is_allowed(message: str) -> None:
    """The last case isn't a Conventional Commit: commit-message refuses it, not this rule."""
    assert guard.schema_commit_type(message, [ERROR_SCHEMA]) == guard.ALLOW


@pytest.mark.parametrize(
    "message",
    [
        "docs(protocol): describe the error codes",
        "refactor: tidy the schema",
        "test: cover the schema",
        "chore: tidy",
        "style: format the schemas",
        "build: regenerate",
        "ci: check the schemas",
        "fixup! docs: describe the error codes",
        "amend! chore: tidy",
        "docs: !important note",
        "docs: mention it\n\nThis is not a BREAKING CHANGE: just words.",
    ],
)
def test_a_schema_change_under_a_type_that_releases_nothing_is_refused(message: str) -> None:
    decision = guard.schema_commit_type(message, [ERROR_SCHEMA, "protocol/README.md"])
    assert decision.rule == "schema-commit-type"
    assert ERROR_SCHEMA in decision.problem
    assert "protocol/README.md" not in decision.problem


def test_the_refusal_names_the_type_every_releasing_type_and_breaking_changes() -> None:
    decision = guard.schema_commit_type("docs: describe", [ERROR_SCHEMA])
    assert "type 'docs'" in decision.problem
    for kind in ("feat", "fix", "perf", "revert"):
        assert kind in decision.fix
    assert "breaking change of any type" in decision.fix
    assert "BREAKING CHANGE:" in decision.fix


def test_the_refusal_lists_five_schemas_and_counts_the_rest() -> None:
    paths = [f"protocol/schemas/s{n}.schema.json" for n in range(7)]
    decision = guard.schema_commit_type("chore: tidy", paths)
    assert "protocol/schemas/s4.schema.json and 2 more" in decision.problem
    assert "s5.schema.json" not in decision.problem


@pytest.mark.parametrize(
    "paths",
    [
        ["protocol/README.md", "protocol/CHANGELOG.md"],
        ["packages/troupe/src/troupe/protocol/error.schema.json"],
        ["protocol/schemas.md", "README.md"],
        [],
    ],
)
def test_a_change_outside_protocol_schemas_isn_t_judged(paths: list[str]) -> None:
    assert guard.schema_commit_type("docs: explain versioning", paths) == guard.ALLOW


def test_moving_a_schema_out_of_protocol_schemas_counts_as_changing_it() -> None:
    """With --no-renames a move lists both sides, so the old path is judged."""
    paths = [ERROR_SCHEMA, "protocol/old/error.schema.json"]
    assert guard.schema_commit_type("refactor: move it", paths).rule == "schema-commit-type"


@pytest.mark.parametrize("kind", guard.COMMIT_TYPES)
@given(
    scope=st.none() | SCOPE,
    bang=st.booleans(),
    footer=st.sampled_from(["", "\n\nBREAKING CHANGE: x", "\n\nBREAKING-CHANGE: x"]),
    paths=st.lists(
        st.sampled_from(
            [ERROR_SCHEMA, "protocol/schemas/runner/x.schema.json", "protocol/README.md", "a.txt"]
        ),
        unique=True,
    ),
    subject=SUBJECT,
)
def test_a_commit_is_refused_exactly_when_it_changes_a_schema_and_releases_nothing(
    kind: str, scope: str | None, bang: bool, footer: str, paths: list[str], subject: str
) -> None:
    message = f"{kind}{f'({scope})' if scope else ''}{'!' if bang else ''}: {subject}{footer}"
    touches = any(path.startswith("protocol/schemas/") for path in paths)
    releases = kind in {"feat", "fix", "perf", "revert"} or bang or bool(footer)
    refused = guard.schema_commit_type(message, paths).refused
    assert refused == (touches and not releases)


# release-please's DEFAULT_CHANGELOG_SECTIONS, from googleapis/release-please
# src/util/filter-commits.ts as read on 2026-10-23: the types it releases for are the visible ones.
RELEASE_PLEASE_DEFAULT_SECTIONS = {
    "feat": False, "fix": False, "perf": False, "revert": False, "chore": True, "docs": True,
    "style": True, "refactor": True, "test": True, "build": True, "ci": True,
}  # fmt: skip


def test_the_releasing_types_are_release_please_s_visible_default_sections() -> None:
    visible = {kind for kind, hidden in RELEASE_PLEASE_DEFAULT_SECTIONS.items() if not hidden}
    assert set(guard.RELEASING_TYPES) == visible
    assert set(RELEASE_PLEASE_DEFAULT_SECTIONS) == set(guard.COMMIT_TYPES)


# Rules: commit-on-main, commit-branch-change


def test_committing_on_main_is_refused() -> None:
    decision = guard.commit_on_main("main")
    assert decision.rule == "commit-on-main"
    assert "git switch -c" in decision.fix


def test_committing_on_another_branch_passes_the_main_rule() -> None:
    assert guard.commit_on_main("add-thing") == guard.ALLOW


def test_a_branch_without_a_matching_change_is_refused(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    decision = guard.commit_branch_change(repo.path, "add-thing")
    assert decision.rule == "commit-branch-change"
    assert "/openspec-propose add-thing" in decision.fix


def test_a_branch_with_its_change_is_allowed(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    repo.change("add-thing")
    assert guard.commit_branch_change(repo.path, "add-thing") == guard.ALLOW


def test_a_detached_head_is_refused(make_repo: Callable[[], Repo]) -> None:
    assert guard.commit_branch_change(make_repo().path, None).rule == "commit-branch-change"


# Rule: archive-incomplete


def test_staging_an_archived_change_with_an_unticked_task_is_refused(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.change(
        "add-thing", archived_on="2026-10-11", tasks="- [x] 1.1 done\n- [ ] 1.2 write the docs\n"
    )
    git(repo.path, "add", "-A")
    staged = git(repo.path, "diff", "--cached", "--name-only").stdout.splitlines()
    decision = guard.unticked_archived_tasks(staged, guard.ReadStaged(repo.path))
    assert decision.rule == "archive-incomplete"
    assert "2026-10-11-add-thing" in decision.problem
    assert "1.2 write the docs" in decision.problem


@pytest.mark.parametrize("marker", ["[~]", "[-]", "[]"])
def test_any_marker_other_than_x_counts_as_unticked(
    make_repo: Callable[[], Repo], marker: str
) -> None:
    repo = make_repo()
    repo.change("add-thing", archived_on="2026-10-11", tasks=f"- {marker} 1.1 half done\n")
    git(repo.path, "add", "-A")
    staged = git(repo.path, "diff", "--cached", "--name-only").stdout.splitlines()
    assert guard.unticked_archived_tasks(staged, guard.ReadStaged(repo.path)).refused


def test_an_archived_change_with_every_task_ticked_is_allowed(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.change("add-thing", archived_on="2026-10-11", tasks="- [x] 1.1 done\n- [X] 1.2 done\n")
    git(repo.path, "add", "-A")
    staged = git(repo.path, "diff", "--cached", "--name-only").stdout.splitlines()
    assert guard.unticked_archived_tasks(staged, guard.ReadStaged(repo.path)) == guard.ALLOW


def test_an_active_change_with_unticked_tasks_is_allowed(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    repo.change("add-thing", tasks="- [ ] 1.1 not yet\n")
    git(repo.path, "add", "-A")
    staged = git(repo.path, "diff", "--cached", "--name-only").stdout.splitlines()
    assert guard.unticked_archived_tasks(staged, guard.ReadStaged(repo.path)) == guard.ALLOW


# Rule: commit-checks


def test_unstaged_changes_to_tracked_files_are_refused(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    repo.write("scripts/check.py", PASSING_CHECK)
    repo.write("README.md", "changed but not staged\n")
    decision = guard.commit_checks(repo.path)
    assert decision.rule == "commit-checks"
    assert "README.md" in decision.problem
    assert "git stash --keep-index" in decision.fix


def test_a_failing_check_is_refused_naming_the_gate(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    repo.write("scripts/check.py", FAILING_CHECK)
    git(repo.path, "add", "-A")
    decision = guard.commit_checks(repo.path)
    assert decision.rule == "commit-checks"
    assert "mypy --strict" in decision.problem


def test_the_check_is_announced_and_its_output_streamed(make_repo: Callable[[], Repo]) -> None:
    """Found on Windows: a captured check sat silent for minutes and looked hung."""
    repo = make_repo()
    repo.write("scripts/check.py", 'print("==> ruff lint")\nprint("check: all gates passed")\n')
    git(repo.path, "add", "-A")
    progress = io.StringIO()
    assert guard.commit_checks(repo.path, progress=progress) == guard.ALLOW
    lines = progress.getvalue().splitlines()
    assert lines[0].startswith("guard: running scripts/check.py")
    assert "  | ==> ruff lint" in lines
    assert lines[-1].startswith("guard: the check passed in")


def test_a_check_that_runs_past_the_timeout_is_stopped_and_refused(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    repo.write("scripts/check.py", 'import time\nprint("==> tests", flush=True)\ntime.sleep(60)\n')
    git(repo.path, "add", "-A")
    progress = io.StringIO()
    started = time.monotonic()
    decision = guard.commit_checks(repo.path, timeout=3.0, progress=progress)
    assert time.monotonic() - started < 30
    assert decision.rule == "commit-checks"
    assert "still running after 3s" in decision.problem
    assert "  | ==> tests" in progress.getvalue()
    assert "Run `uv run scripts/check.py` on its own" in decision.fix
    assert f"raise an issue in {guard.SOURCE_REPOSITORY}" in decision.fix
    assert "CHECK_TIMEOUT_SECONDS" in decision.fix
    assert "rather than asking for an override" in decision.fix


LONGEST_PASSING_TESTS_SECONDS = 727
"""The tests alone of a full check that passed on troupe #650's change, which 600 s refused twice
(#536)."""


def test_the_check_timeout_is_over_twice_the_longest_passing_check_seen() -> None:
    """A passing check on a large change commits without an override (design D5). The whole check
    took longer than its tests, so this is a floor, not the measure."""
    assert guard.CHECK_TIMEOUT_SECONDS >= 2 * LONGEST_PASSING_TESTS_SECONDS
    assert guard.CHECK_TIMEOUT_SECONDS == 1800.0


def test_the_check_timeout_default_is_defined_once() -> None:
    import inspect

    default = inspect.signature(guard.commit_checks).parameters["timeout"].default
    assert default == guard.CHECK_TIMEOUT_SECONDS


def test_a_passing_check_with_everything_staged_is_allowed(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    repo.write("scripts/check.py", PASSING_CHECK)
    git(repo.path, "add", "-A")
    assert guard.commit_checks(repo.path) == guard.ALLOW


# Rule: commit-checks, with a check-paths declaration (commit-check-paths tasks 2.1-2.2)

DECLARATION = """\
version = 1

[skip]
paths = ["openspec/**"]

[scopes.docs]
paths = ["docs/**"]

[scopes.api]
paths = ["api/**"]
"""


def recording_check(log: Path, exit_code: int = 0) -> str:
    """A check that appends its arguments to `log` (outside the repository), so a test can see
    whether it ran and with what."""
    gate = "check: all gates passed" if exit_code == 0 else "check: docs tests failed (exit 1)"
    return (
        "import sys\n"
        f"with open({str(log)!r}, 'a', encoding='utf-8') as log:\n"
        "    log.write(' '.join(sys.argv[1:]) + '\\n')\n"
        f"print({gate!r})\n"
        f"sys.exit({exit_code})\n"
    )


def declared_repo(
    make_repo: Callable[[], Repo],
    declaration: str | None = DECLARATION,
    exit_code: int = 0,
    *,
    checked_head: bool = True,
) -> tuple[Repo, Path]:
    """A repository whose set-up commit is, with `checked_head`, recorded as checked, as its
    pre-commit check would have recorded it (archive-in-last-commit design D2)."""
    repo = make_repo()
    log = repo.path.parent / f"{repo.path.name}-check.log"
    repo.write("scripts/check.py", recording_check(log, exit_code))
    if declaration is not None:
        repo.write(guard.CHECK_PATHS, declaration)
    repo.write("src.py", "x = 1\n")
    repo.change("add-thing")
    git(repo.path, "add", "-A")
    if checked_head:
        guard.record_checked_tree(repo.path)
    git(repo.path, "commit", "-q", "-m", "chore: set up")
    return repo, log


def runs(log: Path) -> list[str]:
    """The arguments of each run of the check, in order; empty when it never ran."""
    return log.read_text(encoding="utf-8").splitlines() if log.exists() else []


def checked(repo: Repo, *paths: str) -> tuple[guard.Decision, str]:
    for path in paths:
        repo.write(path, f"{path}\n")
    git(repo.path, "add", "-A")
    progress = io.StringIO()
    return guard.commit_checks(repo.path, progress=progress), progress.getvalue()


def test_only_skipped_paths_staged_skip_the_check_and_say_so(
    make_repo: Callable[[], Repo],
) -> None:
    repo, log = declared_repo(make_repo)
    decision, said = checked(repo, "openspec/changes/add-thing/design.md")
    assert decision == guard.ALLOW
    assert runs(log) == []
    assert (
        "guard: only openspec/** is staged; the check is skipped (scripts/check-paths.toml)."
        in said
    )


def test_archiving_a_change_moves_it_within_skipped_paths_and_skips_the_check(
    make_repo: Callable[[], Repo],
) -> None:
    repo, log = declared_repo(make_repo)
    (repo.path / "openspec/changes/archive").mkdir(parents=True)
    git(
        repo.path,
        "mv",
        "openspec/changes/add-thing",
        "openspec/changes/archive/2026-10-15-add-thing",
    )
    decision, said = checked(repo)
    assert decision == guard.ALLOW
    assert runs(log) == []
    assert "the check is skipped" in said


@pytest.mark.parametrize("paths", [("docs/a.md",), ("docs/a.md", "openspec/b.md")])
def test_only_one_scope_s_paths_staged_run_that_scope_and_say_so(
    make_repo: Callable[[], Repo], paths: tuple[str, ...]
) -> None:
    repo, log = declared_repo(make_repo)
    decision, said = checked(repo, *paths)
    assert decision == guard.ALLOW
    assert runs(log) == ["--scope docs"]
    assert "running scripts/check.py --scope docs instead of the full check" in said


def test_two_scopes_paths_staged_run_both_scopes_sorted(make_repo: Callable[[], Repo]) -> None:
    repo, log = declared_repo(make_repo)
    decision, _ = checked(repo, "docs/a.md", "api/b.py")
    assert decision == guard.ALLOW
    assert runs(log) == ["--scope api --scope docs"]


def test_a_failing_scope_refuses_the_commit_naming_the_gate(
    make_repo: Callable[[], Repo],
) -> None:
    repo, log = declared_repo(make_repo, exit_code=1)
    decision, _ = checked(repo, "docs/a.md")
    assert decision.rule == "commit-checks"
    assert "docs tests" in decision.problem
    assert "uv run scripts/check.py --scope docs" in decision.fix
    assert runs(log) == ["--scope docs"]


def test_a_path_in_no_group_runs_the_full_check(make_repo: Callable[[], Repo]) -> None:
    repo, log = declared_repo(make_repo)
    decision, said = checked(repo, "openspec/a.md", "README.md")
    assert decision == guard.ALLOW
    assert runs(log) == [""]
    assert said.startswith("guard: running scripts/check.py, the same check CI runs")


def test_a_file_moved_into_skipped_paths_runs_the_full_check(
    make_repo: Callable[[], Repo],
) -> None:
    repo, log = declared_repo(make_repo)
    git(repo.path, "mv", "src.py", "openspec/src.py")
    decision, _ = checked(repo)
    assert decision == guard.ALLOW
    assert runs(log) == [""]


def test_staging_the_declaration_runs_the_full_check_even_when_it_skips_itself(
    make_repo: Callable[[], Repo],
) -> None:
    repo, log = declared_repo(make_repo)
    repo.write(guard.CHECK_PATHS, 'version = 1\n[skip]\npaths = ["scripts/**", "openspec/**"]\n')
    decision, _ = checked(repo)
    assert decision == guard.ALLOW
    assert runs(log) == [""]


def test_an_empty_commit_runs_the_full_check(make_repo: Callable[[], Repo]) -> None:
    repo, log = declared_repo(make_repo)
    decision, _ = checked(repo)
    assert decision == guard.ALLOW
    assert runs(log) == [""]


def test_unstaged_changes_still_refuse_a_commit_that_would_skip(
    make_repo: Callable[[], Repo],
) -> None:
    repo, log = declared_repo(make_repo)
    repo.write("openspec/a.md", "staged\n")
    git(repo.path, "add", "openspec/a.md")
    repo.write("src.py", "changed but not staged\n")
    decision = guard.commit_checks(repo.path, progress=io.StringIO())
    assert decision.rule == "commit-checks"
    assert "unstaged changes (src.py)" in decision.problem
    assert runs(log) == []


def test_with_no_declaration_skipped_looking_paths_run_the_full_check(
    make_repo: Callable[[], Repo],
) -> None:
    repo, log = declared_repo(make_repo, declaration=None)
    decision, _ = checked(repo, "openspec/a.md")
    assert decision == guard.ALLOW
    assert runs(log) == [""]


def test_a_malformed_declaration_refuses_the_commit_without_running_the_check(
    make_repo: Callable[[], Repo],
) -> None:
    repo, log = declared_repo(make_repo, declaration='version = 1\n[skip]\npaths = ["docs/*.md"]\n')
    decision, _ = checked(repo, "openspec/a.md")
    assert decision.rule == "commit-checks"
    assert guard.CHECK_PATHS in decision.problem
    assert "`docs/*.md` uses a wildcard" in decision.problem
    assert "dir/**" in decision.fix
    assert runs(log) == []


def test_a_path_in_two_overlapping_scopes_runs_both_scopes(make_repo: Callable[[], Repo]) -> None:
    repo, log = declared_repo(
        make_repo,
        declaration=(
            "version = 1\n"
            '[scopes.blah]\npaths = ["path1/**", "another/**"]\n'
            '[scopes.blech]\npaths = ["path1/**"]\n'
        ),
    )
    decision, _ = checked(repo, "path1/blah.py")
    assert decision == guard.ALLOW
    assert runs(log) == ["--scope blah --scope blech"]


# Rule: commit-checks, scoping only from a checked HEAD (archive-in-last-commit design D2, D3)

NOT_CHECKED = "HEAD's tree isn't known checked, so the full check runs"


def head_tree(repo: Repo) -> str:
    return git(repo.path, "rev-parse", "HEAD^{tree}").stdout.strip()


def recorded(repo: Repo) -> list[str]:
    path = guard.checked_trees_path(repo.path)
    assert path is not None
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def test_the_record_lives_in_the_git_common_dir_outside_the_working_tree(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    path = guard.checked_trees_path(repo.path)
    assert path == (repo.path / ".git" / "guard-checked-trees").resolve()
    assert guard.GUARD_DIR not in path.parts


def test_a_scoped_commit_on_a_checked_head_runs_only_its_scope(
    make_repo: Callable[[], Repo],
) -> None:
    repo, log = declared_repo(make_repo)
    decision, said = checked(repo, "docs/a.md")
    assert decision == guard.ALLOW
    assert runs(log) == ["--scope docs"]
    assert NOT_CHECKED not in said


def test_a_head_no_check_judged_runs_the_full_check_and_says_why(
    make_repo: Callable[[], Repo],
) -> None:
    """As after a rebase, which replays commits without the hook, or an overridden check."""
    repo, log = declared_repo(make_repo)
    repo.write("src.py", "x = 2\n")
    git(repo.path, "commit", "-q", "-am", "fix: replayed without the hook")
    decision, said = checked(repo, "docs/a.md")
    assert decision == guard.ALLOW
    assert runs(log) == [""]
    assert NOT_CHECKED in said
    assert said.index(NOT_CHECKED) < said.index("guard: running scripts/check.py")


def test_only_skipped_paths_on_an_unchecked_head_run_the_full_check(
    make_repo: Callable[[], Repo],
) -> None:
    repo, log = declared_repo(make_repo, checked_head=False)
    decision, said = checked(repo, "openspec/changes/add-thing/design.md")
    assert decision == guard.ALLOW
    assert runs(log) == [""]
    assert NOT_CHECKED in said


def test_a_head_on_origin_main_is_trusted_without_a_record(
    make_repo: Callable[[], Repo],
) -> None:
    """The first commit on a branch that starts at main's tip: CI and the queue passed it."""
    repo, log = declared_repo(make_repo, checked_head=False)
    git(repo.path, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo.path, "switch", "-q", "-c", "add-thing")
    decision, _ = checked(repo, "docs/a.md")
    assert decision == guard.ALLOW
    assert runs(log) == ["--scope docs"]


def test_a_head_ahead_of_origin_main_isn_t_trusted_by_it(make_repo: Callable[[], Repo]) -> None:
    repo, log = declared_repo(make_repo, checked_head=False)
    git(repo.path, "update-ref", "refs/remotes/origin/main", "HEAD~1")
    decision, _ = checked(repo, "docs/a.md")
    assert runs(log) == [""]
    assert decision == guard.ALLOW


def test_no_head_isn_t_trusted(make_repo: Callable[[], Repo]) -> None:
    repo, _ = declared_repo(make_repo)
    assert guard.head_unchecked(repo.path) is None
    git(repo.path, "switch", "-q", "--orphan", "fresh")
    assert guard.head_unchecked(repo.path) == NOT_CHECKED


@pytest.mark.parametrize("record", ["missing", "unreadable", "malformed"])
def test_a_record_that_can_t_vouch_for_head_runs_the_full_check(
    make_repo: Callable[[], Repo], record: str
) -> None:
    repo, log = declared_repo(make_repo)
    path = guard.checked_trees_path(repo.path)
    assert path is not None
    tree = head_tree(repo)
    path.unlink()
    if record == "unreadable":
        path.mkdir()
    elif record == "malformed":
        path.write_text(f"{tree} trailing\n{tree[:-1]}\nx{tree}\n", encoding="utf-8")
    decision, said = checked(repo, "docs/a.md")
    assert decision == guard.ALLOW
    assert runs(log) == [""]
    assert NOT_CHECKED in said


def test_a_passing_check_records_the_tree_it_judged(make_repo: Callable[[], Repo]) -> None:
    repo, _ = declared_repo(make_repo)
    decision, _ = checked(repo, "docs/a.md")
    assert decision == guard.ALLOW
    staged = git(repo.path, "write-tree").stdout.strip()
    assert recorded(repo)[-1] == staged


def test_a_skipped_check_records_the_tree_it_judged(make_repo: Callable[[], Repo]) -> None:
    repo, log = declared_repo(make_repo)
    decision, _ = checked(repo, "openspec/changes/add-thing/design.md")
    assert decision == guard.ALLOW
    assert runs(log) == []
    assert recorded(repo)[-1] == git(repo.path, "write-tree").stdout.strip()


def test_a_failing_check_records_nothing(make_repo: Callable[[], Repo]) -> None:
    repo, _ = declared_repo(make_repo, exit_code=1)
    before = recorded(repo)
    decision, _ = checked(repo, "docs/a.md")
    assert decision.rule == "commit-checks"
    assert recorded(repo) == before


def test_a_refused_commit_with_unstaged_changes_records_nothing(
    make_repo: Callable[[], Repo],
) -> None:
    repo, _ = declared_repo(make_repo)
    before = recorded(repo)
    repo.write("docs/a.md", "staged\n")
    git(repo.path, "add", "docs/a.md")
    repo.write("src.py", "unstaged\n")
    assert guard.commit_checks(repo.path, progress=io.StringIO()).rule == "commit-checks"
    assert recorded(repo) == before


def test_the_record_is_trimmed_to_its_newest_entries_past_its_limit(
    make_repo: Callable[[], Repo],
) -> None:
    repo, _ = declared_repo(make_repo)
    path = guard.checked_trees_path(repo.path)
    assert path is not None
    old = [f"{n:040x}" for n in range(guard.CHECKED_TREES_LIMIT)]
    path.write_text("".join(f"{line}\n" for line in [*old, head_tree(repo)]), encoding="utf-8")
    decision, _ = checked(repo, "docs/a.md")
    assert decision == guard.ALLOW
    kept = recorded(repo)
    assert len(kept) == guard.CHECKED_TREES_KEEP
    assert kept[-1] == git(repo.path, "write-tree").stdout.strip()
    assert kept[-2] == head_tree(repo)
    assert not list(path.parent.glob(f"{path.name}.*"))


def test_folding_a_checked_fixup_by_autosquash_keeps_head_trusted(
    make_repo: Callable[[], Repo],
) -> None:
    """A review fix folded with --fixup and --autosquash onto the same base ends on the tree the
    fixup's check recorded (design D3)."""
    repo, log = declared_repo(make_repo)
    decision, _ = checked(repo, "docs/a.md")
    assert decision == guard.ALLOW
    git(repo.path, "commit", "-q", "-m", "docs: add a")
    decision, _ = checked(repo, "docs/b.md")
    assert decision == guard.ALLOW
    git(repo.path, "commit", "-q", "--fixup=HEAD~1")
    subprocess.run(
        ["git", "rebase", "-q", "-i", "--autosquash", "HEAD~3"],
        cwd=repo.path,
        env={**clean_env(), "GIT_SEQUENCE_EDITOR": "true"},
        check=True,
        capture_output=True,
    )
    assert git(repo.path, "log", "--format=%s", "-1").stdout.strip() == "docs: add a"
    decision, said = checked(repo, "openspec/changes/add-thing/design.md")
    assert decision == guard.ALLOW
    assert NOT_CHECKED not in said
    assert runs(log) == ["--scope docs", "--scope docs"]


# Rule: commit-message, text release notes read as markup (guard-markup-in-commit-messages).
# Each case was measured through release-please 17.6.0's changelog writer and its parse, write-back
# and parse of a merged release pull request's body (troupe-run/troupe#484).


@pytest.mark.parametrize(
    ("message", "quoted"),
    [
        ("fix(runtimes): the actor's model beats TROUPE_RUNTIME_<NAME>_MODEL", "<NAME>"),
        ("fix: read `Vec<u8>`", "<u8>"),
        ("fix: a <b", "<b"),
        ("fix: close </details>", "</details>"),
        ("fix: read <details>", "<details>"),
        ("fix: hide <!-- this -->", "<!--"),
        ("fix: read &lt;NAME&gt;", "&lt"),
        ("fix: read &#60;b", "&#"),
        ("fix: read &amp;lt;b", "&amp"),
        ("fix: read &amplt;b>", "&amp"),
        ("fix: a\x0b<b> after a vertical tab", "<b>"),
        ("fix: a\u2028<b> after a line separator", "<b>"),
        ("feat!: drop <Old>", "<Old>"),
        ("fixup! fix: read <details>", "<details>"),
        ("feat: x\n\nBREAKING CHANGE: runners now read <config>", "<config>"),
        ("feat: x\n\nBREAKING-CHANGE: one\nand <two> on the next line", "<two>"),
        ("feat: x\n\nBREAKING CHANGE: y\n## <NAME> as a heading line", "<NAME>"),
        ("fix: a <b\u00a0c, a no-break space is whitespace to the parser", "<b"),
        ("fix: a <b\u3000c, an ideographic space", "<b"),
        ("fix: a <b\ufeffc, a byte order mark", "<b\ufeff"),  # str.strip() keeps U+FEFF
    ],
)
def test_text_release_notes_read_as_markup_is_refused_quoting_it(message: str, quoted: str) -> None:
    decision = guard.commit_message(message)
    assert decision.rule == "commit-message"
    assert f"'{quoted}'" in decision.problem
    assert "TROUPE_RUNTIME_{NAME}_MODEL" in decision.fix
    assert "backticks" in decision.fix.lower()


@pytest.mark.parametrize(
    "message",
    [
        "fix: a < b",
        "fix: a <= b",
        "fix: 1<2",
        "fix: <3",
        "fix: a -> b",
        "fix: R&D",
        "fix: see <https://example.com>",
        "fix: TROUPE_RUNTIME_{NAME}_MODEL",
        "fix: x\n\nThe body may say <NAME>: release notes never carry it.",
        "feat: x\n\nBREAKING CHANGE: plain\nCo-Authored-By: Claude <noreply@anthropic.com>\n"
        "Signed-off-by: A Person <a@example.com>",
        "feat: x\n\nBREAKING CHANGE: plain\n\nA later paragraph with <NAME>.",
        "fix: x\n\nSigned-off-by: A Person <a@example.com>",
        "fix: a long s, <\u017fb>, isn't an ASCII letter to the parser",
        "fix: nor is a Kelvin sign, <\u212ab>",
        "fix: nor a dotted capital I, <\u0130>",
        "fix: a <b\x85c, which JavaScript's \\s doesn't count as whitespace",
        "fix: a <b\x1cc, likewise",
    ],
)
def test_angle_brackets_release_notes_keep_as_text_are_accepted(message: str) -> None:
    assert guard.commit_message(message) == guard.ALLOW


MARKUP_PIECES = st.sampled_from(
    ["<", ">", "/", "!--", "b", "B1", " ", "&lt", "&amp", "&#", ";", "\x0b", "\u2028"]
)
"""Fragments that make or nearly make markup, mixed with any text, so most examples aren't plain."""


@given(
    kind=st.sampled_from(guard.COMMIT_TYPES),
    subject=st.lists(MARKUP_PIECES | st.text(max_size=3), min_size=1).map("".join),
)
def test_a_conventional_subject_is_refused_only_for_the_markup_it_contains(
    kind: str, subject: str
) -> None:
    line = f"{kind}: {subject}"
    # Git ends a subject only at "\n" (and a "\r" before it): every other separator, such as
    # "\x0b" or "\u2028", is part of the subject release-please reads (found by the review).
    if not guard.COMMIT_PATTERN.match(line) or "\n" in subject or "\r" in subject:
        return
    refused = guard.commit_message(line).refused
    assert refused == (guard.MARKUP.search(line) is not None)


def test_a_pull_request_title_with_markup_is_refused_with_the_markup_fix() -> None:
    decision = guard.pr_title("fix: read <details>")
    assert decision.rule == "commit-message"
    assert "'<details>'" in decision.problem
    assert "isn't a Conventional Commit" not in decision.problem
    assert "gh pr edit" in decision.fix
    assert "backticks" in decision.fix.lower()
