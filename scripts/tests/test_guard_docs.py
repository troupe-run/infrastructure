"""The rules doc (docs/development-workflow.md) lists exactly the guard's rules, and names the
review's required check."""

import re

import pytest
import yaml
from conftest import REPO

import guard

pytestmark = pytest.mark.docs

DOC = REPO / "docs" / "development-workflow.md"
COMMIT_DOC = REPO / "docs" / "commit-checks.md"
"""What a commit runs, split from DOC (archive-in-last-commit design D7)."""
ROW = re.compile(r"^\| `([a-z-]+)` \| (git|Claude|GitHub) \|", re.MULTILINE)


def test_the_docs_list_exactly_the_guard_s_rules() -> None:
    documented = ROW.findall(DOC.read_text(encoding="utf-8"))
    assert sorted(rule for rule, _ in documented) == sorted(guard.RULES)


def test_the_docs_say_the_tamper_rule_can_t_be_overridden() -> None:
    row = next(
        line
        for line in DOC.read_text(encoding="utf-8").splitlines()
        if f"`{guard.TAMPER_RULE}`" in line
    )
    assert "No override unlocks this rule" in row


def test_the_docs_state_the_check_timeout() -> None:
    """The doc is how people learn the limit, so it must move with it (#445)."""
    minutes = guard.CHECK_TIMEOUT_SECONDS / 60
    assert minutes == int(minutes), "the doc states the limit in whole minutes"
    phrase = f"the commit refused after {int(minutes)} minutes (`CHECK_TIMEOUT_SECONDS`"
    assert phrase in COMMIT_DOC.read_text(encoding="utf-8")


def test_the_docs_example_declaration_is_one_the_guard_reads() -> None:
    text = COMMIT_DOC.read_text(encoding="utf-8")
    example = text.split("```toml\nversion = 1\n", 1)[1].split("```", 1)[0]
    declaration = guard.check_paths("version = 1\n" + example)
    assert ("vcs_git", ("packages/troupe-vcs-git/tests/**", "packages/troupe/tests/**")) in (
        declaration.tests
    )


def test_the_docs_name_the_checked_tree_record_and_the_ci_paths_script() -> None:
    """archive-in-last-commit design D2, D4: the doc names the record and the script by the names
    the code gives them, and the workflow doc points at it."""
    text = COMMIT_DOC.read_text(encoding="utf-8")
    assert f"`{guard.CHECKED_TREES}`" in text
    assert f"{guard.HEAD_UNCHECKED}" in text
    assert "`scripts/ci_paths.py`" in text
    assert "[commit-checks.md](commit-checks.md)" in DOC.read_text(encoding="utf-8")


def test_the_docs_name_the_review_s_required_check_and_how_to_re_run_it() -> None:
    """review-completed-check (#242): where the docs say to act on the review of the last push,
    they name the job that holds a pull request until that review completed, by the name its
    workflow gives it, and how to re-run a review that didn't."""
    workflow = yaml.safe_load(
        (REPO / ".github" / "workflows" / "claude-review.yml").read_text(encoding="utf-8")
    )
    name = workflow["jobs"]["completed"]["name"]
    text = DOC.read_text(encoding="utf-8")
    section = text[text.index("## Claude's review") :]
    section = section[: section.index("\n## ", 1)]
    assert f"`{name}`" in section
    assert "gh run rerun <id>" in section
    assert "review of the last push has completed" in section


def test_the_docs_say_a_fixed_must_fix_gets_no_reply_and_a_discussion_comes_before_the_push() -> (
    None
):
    """review-completed-check (owner, 2026-11-01): a "fixed" reply posted while the push's review
    runs cancels it, and only the push's run counts for `claude review completed`."""
    text = DOC.read_text(encoding="utf-8")
    section = text[text.index("## Claude's review") :]
    section = section[: section.index("\n## ", 1)]
    assert "A must-fix fixed by a push needs no reply" in section
    assert "reply first, then push" in section


def test_the_docs_say_what_a_passing_review_means() -> None:
    """review-covers-the-diff (#268), review-splits-large-prs (#279): "Claude's review" says what a
    passing check means, which files are which kind, how a large pull request's reading is split,
    what it doesn't mean, what isn't listed, what a warning means, and what to do when it fails for
    coverage, naming the check as its workflow does. The split and the check's judgment are in
    docs/review-reading.md, which the section links (review-keeps-reading design D5)."""
    workflow = yaml.safe_load(
        (REPO / ".github" / "workflows" / "claude-review.yml").read_text(encoding="utf-8")
    )
    name = workflow["jobs"]["completed"]["name"]
    text = DOC.read_text(encoding="utf-8")
    section = text[text.index("## Claude's review") :]
    section = section[: section.index("\n## ", 1)]
    assert "[review-reading.md](review-reading.md)" in section
    reading = (REPO / "docs" / "review-reading.md").read_text(encoding="utf-8")
    section = " ".join((section + "\n" + reading).split())
    assert "A passing review means the review read the code; it doesn't mean the code is right" in (
        section
    )
    # Every source and test file read, across the run's sessions (review-splits-large-prs D9).
    assert (
        f"`{name}` fails when, after the follow-ups, a changed source or test file wasn't read in "
        "full" in section
    )
    assert "its sessions together read every changed source and test file in full" in section
    assert (
        "Prose that wasn't read in full is named in a warning on the check, which still passes"
        in (section)
    )
    # The kinds, and the split (review-splits-large-prs D1 to D3, D10).
    assert "left to the code and tests that use it (decision #278)" in section
    assert "is read as source and test, since nothing uses it" in section
    # A generated copy (review-skips-generated-copies D2, D3).
    assert "What the base's `.gitattributes` marks `generated-by` is data" in section
    assert (
        "split into parts of at most 100 Reads, about what one session reliably reads, up to three "
        "parts" in section
    )
    assert "goes to a follow-up session, and what that leaves to a second follow-up" in section
    assert "So several `claude review (...)` jobs in a run are one review" in section
    assert "make the pull request smaller" not in section
    assert "When the check passes with a warning, it has passed" in section
    assert "It doesn't mean the code has no bugs, that the review checked the callers" in section
    # A lock file is skipped only beside its owner (limits-exclude-by-kind D3).
    assert "beside its owner (`uv.lock` and `pyproject.toml`, `package-lock.json` and" in section
    assert "When the check fails for coverage, the pull request hasn't been reviewed" in section
    # The lead, the passes and what a re-run repeats (review-keeps-reading design D1 to D4, D6).
    assert "When the code needs more than one part, the lead holds none of it" in section
    assert "A session that stops early keeps reading in its own job" in section
    assert "A re-run reads only what's left" in section
    assert "`--failed` repeats only the check" in section
    assert "A new push is a new run, which restores nothing and reads everything" in section
