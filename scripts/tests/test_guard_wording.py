"""The delivered-wording rule finds a target's test copying a delivered sentence (spec:
guard-delivery; delivered-wording design D3, D4)."""

from collections.abc import Callable, Iterable

import guard_wording as gw

CAPACITY = '''\
NO_RUNNER = "no runner (GitHub capacity)"


def next_step(leg, now):
    """The next step, for an aggregate's message."""
    if leg.event == "merge_group":
        return (
            f"the merge queue drops this entry, and auto-merge re-queues #{leg.number}; if it says "
            f"it didn't, re-queue with {leg.command}"
        )
    return f"re-run automatically as attempt {leg.attempt + 1} of 3 if nothing else failed"


def _hidden():
    return "a private sentence that a target copied"


class CheckPathsError(ValueError):
    def decision(self):
        return f"{self.path} is malformed beyond any repair: {self.problem}"


BANNER = "this module-level sentence is a constant"
'''

MERGE_GROUP_TEST = """\
def test_merge_group(out, command):
    assert out == (
        f"::error::the merge queue drops this entry, and auto-merge re-queues #608; "
        f"if it says it didn't, re-queue with {command}"
    )
"""

DELIVERED = frozenset({"scripts/runner_capacity.py", ".github/workflows/guard.yml"})


def reader(files: dict[str, str]) -> Callable[[str], str | None]:
    return files.get


def find(test: str, own: dict[str, str] | None = None) -> list[gw.WordingCopy]:
    path = "tests/test_x.py"
    files = {"scripts/runner_capacity.py": CAPACITY, path: test, **(own or {})}

    def listed() -> Iterable[str]:
        return list(files)

    return gw.wording_copies([path], reader(files), DELIVERED, listed)


def test_a_merge_group_assertion_copying_next_step_is_flagged_with_the_shared_run() -> None:
    [copy] = find(MERGE_GROUP_TEST)
    assert copy.path == "tests/test_x.py"
    assert copy.line == 3
    assert copy.source == "scripts/runner_capacity.py"
    assert copy.owner == "next_step"
    # "::error::the" is one word, so the run starts at "merge".
    assert " ".join(copy.words) == "merge queue drops this entry, and auto-merge re-queues"


def test_the_flag_names_the_file_line_words_source_and_import() -> None:
    text = gw.wording_decision(find(MERGE_GROUP_TEST)).text()
    assert text == (
        'guard: delivered-wording: tests/test_x.py:3 copies "merge queue drops this entry, and '
        'auto-merge re-queues" from scripts/runner_capacity.py (next_step), so rewording it '
        "in troupe-run/infrastructure fails this test.\n"
        "  fix: Build the expected text from the delivered script: `from runner_capacity import "
        "next_step`, called with this test's values (docs/delivery-preview.md, \"Testing a "
        'delivered script in a target").'
    )


def test_the_rule_refuses_by_default() -> None:
    assert gw.WORDING_REFUSES is True


def test_the_warning_text_says_warning() -> None:
    found = gw.wording_decision(find(MERGE_GROUP_TEST))
    warning = gw.wording_warning(found)
    assert warning.startswith("guard: delivered-wording (warning): tests/test_x.py:3 ")


def test_an_expectation_built_from_the_script_is_not_flagged() -> None:
    test = (
        "def test_merge_group(out, leg, now):\n"
        "    assert out == runner_capacity.leg_line(NAME, runner_capacity.next_step(leg, now))\n"
    )
    assert find(test) == []


def test_a_docstring_quoting_a_delivered_sentence_is_not_flagged() -> None:
    test = (
        '"""Checks that re-run automatically as attempt 2 of 3 if nothing else failed."""\n\n\n'
        "def test_a():\n"
        '    """re-run automatically as attempt 2 of 3 if nothing else failed"""\n'
    )
    assert find(test) == []


def test_a_four_word_copy_is_not_flagged() -> None:
    assert find('def test_a(out):\n    assert "if nothing else failed" in out\n') == []


def test_five_words_are_flagged() -> None:
    [copy] = find('def test_a(out):\n    assert "of 3 if nothing else failed" in out\n')
    assert copy.words == ("of", "3", "if", "nothing", "else", "failed")


def test_a_five_word_run_whose_four_words_are_the_repositorys_own_is_not_flagged() -> None:
    own = {"scripts/check.py": 'print("if nothing else failed")\n'}
    assert find('def test_a(out):\n    assert "3 if nothing else failed" in out\n', own) == []


def test_a_run_the_repositorys_own_code_also_holds_is_not_flagged() -> None:
    own = {"scripts/check.py": 'print("the merge queue drops this entry, and auto-merge")\n'}
    test = 'def test_a(out):\n    assert "merge queue drops this entry, and auto-merge" in out\n'
    assert find(test, own) == []


def test_only_the_runs_the_own_code_holds_are_excused() -> None:
    own = {"scripts/check.py": 'print("the merge queue drops this")\n'}
    [copy] = find(MERGE_GROUP_TEST, own)
    assert copy.words[0] == "queue"  # "merge queue drops this" is check.py's own


def test_another_test_holding_the_run_doesnt_excuse_it() -> None:
    own = {"tests/test_other.py": 'X = "the merge queue drops this entry, and auto-merge"\n'}
    assert len(find(MERGE_GROUP_TEST, own)) == 1


def test_a_copy_of_a_module_level_constant_names_the_constant() -> None:
    [copy] = find('def test_a(out):\n    assert "this module-level sentence is a" in out\n')
    assert copy.owner == "BANNER"
    assert "`from runner_capacity import BANNER`" in gw.wording_decision([copy]).fix


def test_a_copy_from_a_method_names_the_class_and_method() -> None:
    [copy] = find('def test_a(out):\n    assert "is malformed beyond any repair:" in out\n')
    assert copy.owner == "CheckPathsError.decision"
    assert "`from runner_capacity import CheckPathsError` (its `CheckPathsError.decision`)" in (
        gw.wording_decision([copy]).fix
    )


def test_a_copy_from_a_private_function_says_its_private_and_how_to_reach_it() -> None:
    [copy] = find('def test_a(out):\n    assert "a private sentence that a" in out\n')
    fix = gw.wording_decision([copy]).fix
    assert "`_hidden` in scripts/runner_capacity.py is private" in fix
    assert "call the public function that returns its text with this test's inputs" in fix


def test_a_delivered_file_isnt_judged_as_a_test() -> None:
    assert not gw.is_test_file("scripts/runner_capacity.py", DELIVERED)
    assert gw.is_test_file("scripts/tests/unit/test_capacity_legs.py", DELIVERED)
    assert gw.is_test_file("conftest.py", DELIVERED)
    assert gw.is_test_file("pkg/thing_test.py", DELIVERED)
    assert not gw.is_test_file("scripts/check.py", DELIVERED)
    assert not gw.is_test_file("tests/unit/ci.test.ts", DELIVERED)


def test_a_repository_with_no_delivered_list_gets_no_flag() -> None:
    files = {"scripts/runner_capacity.py": CAPACITY, "tests/test_x.py": MERGE_GROUP_TEST}
    assert gw.wording_copies(["tests/test_x.py"], reader(files), frozenset(), lambda: files) == []


def test_a_test_that_doesnt_parse_is_skipped_with_a_note() -> None:
    files = {"scripts/runner_capacity.py": CAPACITY, "tests/test_x.py": "def broken(:\n"}
    notes: list[str] = []
    found = gw.wording_copies(["tests/test_x.py"], reader(files), DELIVERED, lambda: files, notes)
    assert found == []
    [note] = notes
    assert note.startswith("guard: delivered-wording: skipped tests/test_x.py, which doesn't parse")


def test_the_own_files_arent_listed_when_no_test_string_shares_delivered_words() -> None:
    unmatched = 'def test_a(out):\n    assert "nothing here matches any delivered text" in out\n'
    files = {"scripts/runner_capacity.py": CAPACITY, "tests/test_x.py": unmatched}

    def listed() -> list[str]:
        raise AssertionError("listed with no candidate copy")

    assert gw.wording_copies(["tests/test_x.py"], reader(files), DELIVERED, listed) == []


def test_the_own_files_are_listed_once_however_many_strings_share_delivered_words() -> None:
    files = {
        "scripts/runner_capacity.py": CAPACITY,
        "tests/test_x.py": MERGE_GROUP_TEST,
        "tests/test_y.py": MERGE_GROUP_TEST,
    }
    calls: list[int] = []

    def listed() -> list[str]:
        calls.append(1)
        return list(files)

    found = gw.wording_copies(
        ["tests/test_x.py", "tests/test_y.py"], reader(files), DELIVERED, listed
    )
    assert [copy.path for copy in found] == ["tests/test_x.py", "tests/test_y.py"]
    assert calls == [1]


def test_no_decision_without_a_copy() -> None:
    assert not gw.wording_decision([]).refused
