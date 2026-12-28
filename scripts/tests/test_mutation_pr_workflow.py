"""The pull request mutation report runs once, when a pull request is ready: a later push only
marks its comment as measuring an older head, and the `mutate` label asks for a fresh run (spec:
mutation-testing, labels; #553; mutation-once-at-ready design D1-D6)."""

import json
import re
import subprocess
from pathlib import Path

import pytest
from conftest import REPO
from test_dependabot_issues_workflow import steps_using
from test_mutation_workflows import PR, fake_gh, load, step_script
from test_tofu_merge_group import evaluate

import mutation_pr as pr
import tofu_text

pytestmark = [pytest.mark.mutation, pytest.mark.oob, pytest.mark.tofu, pytest.mark.schedules]


# What each event runs (spec: mutation-testing; mutation-once-at-ready design D1, D2)

HEAD_REPO = "troupe-run/troupe"


def event(
    action: str, *, draft: bool = False, label: str = "", fork: bool = False, closed: bool = False
) -> dict[str, str]:
    """A pull_request run's context, as the jobs' conditions read it ('' is false, as on GitHub)."""
    return {
        "github.event_name": "pull_request",
        "github.event.action": action,
        "github.event.pull_request.draft": "true" if draft else "",
        "github.event.pull_request.state": "closed" if closed else "open",
        "github.event.label.name": label,
        "github.repository": "troupe-run/troupe",
        "github.event.pull_request.head.repo.full_name": "someone/troupe" if fork else HEAD_REPO,
        "github.event.pull_request.number": "7",
        "github.run_id": "4242",
        # The listed repository's gate, and a mutate job that succeeded, for the jobs after them.
        "needs.listed.outputs.listed": "true",
        "needs.mutate.result": "success",
    }


def jobs_run(context: dict[str, str]) -> set[str]:
    """The jobs a run with this context runs: each whose condition holds and whose needs ran."""
    jobs = load(PR)["jobs"]
    ran: set[str] = set()
    for name, job in jobs.items():  # each job comes after those it needs
        needs = job.get("needs", [])
        needs = [needs] if isinstance(needs, str) else list(needs)
        condition = job.get("if", "true")
        if all(need in ran for need in needs) and evaluate(str(condition), context):
            ran.add(name)
    return ran


MUTATION = {"listed", "mutate", "comment"}


@pytest.mark.parametrize(
    ("context", "expected"),
    [
        (event("opened"), MUTATION),
        (event("ready_for_review"), MUTATION),
        (event("labeled", label="mutate"), MUTATION | {"unlabel"}),
        (event("opened", draft=True), set()),
        (event("synchronize"), {"mark"}),
        (event("synchronize", draft=True), {"mark"}),
        (event("reopened"), {"mark"}),
        (event("labeled", label="mutate", draft=True), {"unlabel"}),
        (event("labeled", label="auto-merged"), set()),
        (event("labeled", label="hold"), set()),
        # A fork's token can't write: its report is in the run's summary only.
        (event("ready_for_review", fork=True), {"listed", "mutate"}),
        (event("synchronize", fork=True), set()),
        (event("labeled", label="mutate", fork=True), {"listed", "mutate"}),
        # A merged or closed pull request isn't mutated: its merge may be gone.
        (event("labeled", label="mutate", closed=True), {"unlabel"}),
    ],
    ids=lambda value: value["github.event.action"] if isinstance(value, dict) else None,
)
def test_a_pull_request_is_mutated_once_when_its_ready_and_a_push_only_marks_the_report(
    context: dict[str, str], expected: set[str]
) -> None:
    assert jobs_run(context) == expected


def concurrency_group(context: dict[str, str]) -> str:
    group = str(load(PR)["concurrency"]["group"])
    prefix, expression = group.rsplit("-${{", 1)
    number = "${{ github.event.pull_request.number }}"
    assert prefix == f"mutation-pr-{number}", prefix
    return f"mutation-pr-7-{evaluate('${{' + expression, context)}"


@pytest.mark.parametrize(
    ("context", "group"),
    [
        (event("opened"), "mutation-pr-7-mutate"),
        (event("ready_for_review"), "mutation-pr-7-mutate"),
        (event("labeled", label="mutate"), "mutation-pr-7-mutate"),
        (event("synchronize"), "mutation-pr-7-mark"),
        (event("reopened"), "mutation-pr-7-mark"),
        (event("labeled", label="auto-merged"), "mutation-pr-7-4242"),
        # On a draft `mutate` mutates nothing, so it mustn't cancel a run still mutating.
        (event("labeled", label="mutate", draft=True), "mutation-pr-7-4242"),
    ],
    ids=lambda value: value["github.event.action"] if isinstance(value, dict) else None,
)
def test_a_push_never_cancels_a_mutation_and_another_label_cancels_nothing(
    context: dict[str, str], group: str
) -> None:
    """A run cancels the one in its group still running (D2): mutations replace mutations, a push's
    mark replaces an older push's, and any other label's run is alone in its group."""
    assert load(PR)["concurrency"]["cancel-in-progress"] is True
    assert concurrency_group(context) == group


def test_the_jobs_that_mark_and_unlabel_run_no_pull_request_code_and_hold_no_secret() -> None:
    jobs = load(PR)["jobs"]
    mark, unlabel = jobs["mark"], jobs["unlabel"]
    assert mark["permissions"] == {"contents": "read", "pull-requests": "write"}
    assert unlabel["permissions"] == {"pull-requests": "write"}
    for job in (mark, unlabel):
        assert "secrets." not in json.dumps(job)
        assert "environment" not in job
    [checkout] = steps_using(mark, "actions/checkout")
    assert checkout["with"] == {"ref": "${{ github.event.pull_request.base.sha }}"}
    assert steps_using(unlabel, "actions/checkout") == []
    # The marker it looks for is the one the comment starts with.
    [find] = [s for s in mark["steps"] if s.get("name") == "Find the report's comment"]
    assert find["env"]["MARKER"] == pr.MARKER
    # Only when it found one does it check out, set up and edit, and it edits the one it found.
    later = mark["steps"][1:]
    assert [step.get("if") for step in later] == ["${{ steps.find.outputs.comment != '' }}"] * 3
    assert later[-1]["env"]["COMMENT"] == "${{ steps.find.outputs.comment }}"


@pytest.mark.labels
def test_the_mutate_label_is_declared_with_the_workflows_labels_in_every_repository() -> None:
    """The label that asks for a fresh run is a workflow label, so every managed repository has it,
    with one colour and description (spec: labels; mutation-once-at-ready design D3)."""
    declared = json.loads((REPO / "tofu" / "labels" / "workflow.json").read_text(encoding="utf-8"))
    [label] = [entry for entry in declared if entry["name"] == "mutate"]
    assert set(label) == {"name", "color", "description"}
    assert len(label["description"]) <= 100  # GitHub's limit
    tf = (REPO / "tofu" / "repositories.tf").read_text(encoding="utf-8")
    blocks = re.split(r'\nmodule "', tf)[1:]
    assert len(blocks) == len(tofu_text.main_rulesets(tf)), [
        block.split('"')[0] for block in blocks
    ]
    for block in blocks:
        assert "local.workflow_labels," in block, block.split('"')[0]
    # The workflow takes off the label it's declared as.
    script = step_script(PR, "unlabel", "Take the label off")
    assert f'/labels/{label["name"]}"' in script
    assert f"github.event.label.name == '{label['name']}'" in str(load(PR)["jobs"]["unlabel"]["if"])


# The steps' own scripts, run with gh faked on the PATH


HEAD = "abc1234" + "0" * 33
LATER = "def5678" + "0" * 33


def scripted_gh(tmp_path: Path, cases: str) -> dict[str, str]:
    """gh faked: each call is logged to `calls`, and the body it sends (-F body=@file) to `bodies`,
    and it answers by the shell `case` arms given; `heads` answers successive reads of the pull
    request's head, one line each, the last repeated."""
    calls, bodies, count = tmp_path / "calls", tmp_path / "bodies", tmp_path / "count"
    return fake_gh(
        tmp_path,
        f'echo "$*" >> "{calls}"\n'
        'for a in "$@"; do case "$a" in body=@*) '
        f'cat "${{a#body=@}}" >> "{bodies}"; echo "---" >> "{bodies}";; esac; done\n'
        'case "$*" in\n'
        f'  *"/pulls/5 "*) n=$(( $(cat "{count}" 2>/dev/null || echo 0) + 1 )); '
        f'echo $n > "{count}"; h=$(sed -n "${{n}}p" "{tmp_path}/heads"); '
        f'[ -n "$h" ] || h=$(tail -n1 "{tmp_path}/heads"); echo "$h";;\n'
        f"{cases}"
        "esac\n",
    )


def run_step(
    tmp_path: Path, env: dict[str, str], job: str, name: str
) -> subprocess.CompletedProcess[str]:
    (tmp_path / "scripts").symlink_to(REPO / "scripts")
    summary = tmp_path / "summary.md"
    env |= {
        "GH_TOKEN": "x",
        "NUMBER": "5",
        "GITHUB_REPOSITORY": "troupe-run/troupe",
        "RUNNER_TEMP": str(tmp_path),
        "GITHUB_OUTPUT": str(tmp_path / "github-output"),
        "GITHUB_STEP_SUMMARY": str(summary),
    }
    return subprocess.run(
        ["bash", "-c", step_script(PR, job, name)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def logged(tmp_path: Path, name: str) -> list[str]:
    """The fake gh's calls, one a line, or the bodies it sent, each ended by a line `---`."""
    path = tmp_path / name
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    return text.split("---\n")[:-1] if name == "bodies" else text.splitlines()


def writes(tmp_path: Path) -> list[list[str]]:
    """The calls that change something: neither a read of comments nor of the pull request."""
    return [
        call.split()[:4]
        for call in logged(tmp_path, "calls")
        if "--paginate" not in call and "/pulls/" not in call and "--jq .body" not in call
    ]


def run_comment_step(
    tmp_path: Path, nothing: bool, existing: str, heads: tuple[str, ...] = (HEAD, HEAD)
) -> tuple[list[list[str]], list[str]]:
    (tmp_path / "heads").write_text("".join(f"{h}\n" for h in heads), encoding="utf-8")
    env = scripted_gh(
        tmp_path,
        f'  *"--paginate"*) printf "{existing}";;\n  *"issues/5/comments -F"*) echo 77;;\n',
    )
    (tmp_path / "out").mkdir()
    fields = {
        "version": 2,
        "head": HEAD,
        "repository": "troupe",
        "nothing": nothing,
        "finished": True,
        "mutants": 0,
        "caught": 0,
        "survivors": [],
        "timings": {"total": 1.0},
    }
    (tmp_path / "out" / "pr-report.json").write_text(json.dumps(fields), encoding="utf-8")
    done = run_step(tmp_path, env, "comment", "Keep one comment on the pull request")
    assert done.returncode == 0, done.stderr
    return writes(tmp_path), logged(tmp_path, "bodies")


def test_a_pull_request_with_nothing_to_mutate_and_no_comment_gets_none(tmp_path: Path) -> None:
    calls, _ = run_comment_step(tmp_path, nothing=True, existing="")
    assert calls == []


def test_a_pull_request_with_an_earlier_comment_has_it_edited_even_when_nothing_was_mutated(
    tmp_path: Path,
) -> None:
    calls, _ = run_comment_step(tmp_path, nothing=True, existing="99")
    assert calls == [["api", "-X", "PATCH", "repos/troupe-run/troupe/issues/comments/99"]]


def test_a_pull_request_with_mutants_gets_a_new_comment_naming_its_head(tmp_path: Path) -> None:
    calls, bodies = run_comment_step(tmp_path, nothing=False, existing="")
    assert [call[:2] for call in calls] == [["api", "repos/troupe-run/troupe/issues/5/comments"]]
    [body] = bodies
    assert "Measured at `abc1234`" in body
    assert "Not current" not in body


def test_a_pull_request_pushed_to_during_the_run_gets_a_comment_saying_so(tmp_path: Path) -> None:
    calls, bodies = run_comment_step(tmp_path, nothing=False, existing="99", heads=(LATER, LATER))
    assert calls == [["api", "-X", "PATCH", "repos/troupe-run/troupe/issues/comments/99"]]
    [body] = bodies
    assert "This report measured `abc1234`, and the pull request's head is now `def5678`" in body


def test_a_push_while_the_comment_is_written_is_seen_by_reading_the_head_again(
    tmp_path: Path,
) -> None:
    """The head is read again after writing (D6): a push in between edits the new comment, which
    the push's own mark run may have found no comment to mark."""
    calls, bodies = run_comment_step(tmp_path, nothing=False, existing="", heads=(HEAD, LATER))
    posted, edited = calls
    assert posted[:3] == ["api", "repos/troupe-run/troupe/issues/5/comments", "-F"]
    assert edited == ["api", "-X", "PATCH", "repos/troupe-run/troupe/issues/comments/77"]
    first, second = bodies
    assert "Not current" not in first
    assert "the pull request's head is now `def5678`" in second


# The mark job's steps (D5)


def run_mark(
    tmp_path: Path, existing: str, body: str | list[str], head: str
) -> tuple[list[list[str]], str]:
    """The mark job's steps, with gh faked: `body` is the comment's body, or its successive bodies
    as each read finds them (the last repeated)."""
    (tmp_path / "heads").write_text(f"{head}\n", encoding="utf-8")
    bodies = [body] if isinstance(body, str) else body
    for n, text in enumerate(bodies, 1):
        (tmp_path / f"comment.{n}.md").write_text(text, encoding="utf-8")
    reads = tmp_path / "reads"
    env = scripted_gh(
        tmp_path,
        f'  *"--paginate"*) printf "{existing}";;\n'
        f'  *"issues/comments/{existing} --jq .body"*) '
        f'n=$(( $(cat "{reads}" 2>/dev/null || echo 0) + 1 )); echo $n > "{reads}"; '
        f'[ $n -le {len(bodies)} ] || n={len(bodies)}; cat "{tmp_path}/comment.$n.md";;\n',
    )
    env["MARKER"] = pr.MARKER  # as the step's env sets it, which the test below pins
    found = run_step(tmp_path, dict(env), "mark", "Find the report's comment")
    assert found.returncode == 0, found.stderr
    output = (tmp_path / "github-output").read_text(encoding="utf-8")
    assert output == f"comment={existing}\n"
    if existing:
        (tmp_path / "scripts").unlink()
        env["COMMENT"] = existing  # the find step's output, as the step's env passes it
        said = run_step(tmp_path, dict(env), "mark", "Say the report measured an older head")
        assert said.returncode == 0, said.stderr
    summary = tmp_path / "summary.md"
    return writes(tmp_path), summary.read_text(encoding="utf-8") if summary.exists() else ""


def report_body(head: str | None = None) -> str:
    fields = {
        "version": 2, "head": HEAD, "repository": "troupe", "nothing": False, "finished": True,
        "mutants": 1, "caught": 1, "survivors": [], "timings": {"total": 1.0},
    }  # fmt: skip
    return pr.comment(pr.load_pr_report(json.dumps(fields)), head)


def test_a_push_after_the_report_marks_it_and_says_so_in_the_summary(tmp_path: Path) -> None:
    calls, summary = run_mark(tmp_path, "99", report_body(), LATER)
    assert calls == [["api", "-X", "PATCH", "repos/troupe-run/troupe/issues/comments/99"]]
    [body] = logged(tmp_path, "bodies")
    assert body == report_body(LATER)
    assert summary == (
        "This push (`def5678`) wasn't mutated: the report on the pull request measured `abc1234`. "
        "To mutate the current head, add the `mutate` label.\n"
    )


def test_a_report_already_marked_for_this_head_isnt_edited_again(tmp_path: Path) -> None:
    # GitHub gives the body back without its last newline.
    calls, summary = run_mark(tmp_path, "99", report_body(LATER).rstrip("\n"), LATER)
    assert calls == []
    assert "wasn't mutated" in summary


def test_a_head_pushed_back_to_the_measured_one_takes_the_notice_out(tmp_path: Path) -> None:
    calls, summary = run_mark(tmp_path, "99", report_body(LATER), HEAD)
    assert calls == [["api", "-X", "PATCH", "repos/troupe-run/troupe/issues/comments/99"]]
    assert logged(tmp_path, "bodies") == [report_body()]
    assert summary == (
        "This push (`abc1234`) wasn't mutated, but the report on the pull request measured this "
        "head, so it's current.\n"
    )


def test_a_report_rewritten_while_it_was_marked_isnt_overwritten_with_the_old_one(
    tmp_path: Path,
) -> None:
    """The comment job wrote a fresh report between the mark job's read and its write: the mark job
    marks the fresh one instead of writing the old one back (D6)."""
    fresh = report_body().replace(HEAD, LATER)  # a report that measured the head now
    old = report_body()
    calls, summary = run_mark(tmp_path, "99", [old, fresh, fresh], LATER)
    assert calls == []  # the fresh report is current: nothing to write
    assert "measured this head, so it's current" in summary


def test_a_report_marked_while_unchanged_is_written_once(tmp_path: Path) -> None:
    newer = "fedcba9" + "0" * 33
    calls, _ = run_mark(tmp_path, "99", [report_body(LATER), report_body(LATER)], newer)
    assert calls == [["api", "-X", "PATCH", "repos/troupe-run/troupe/issues/comments/99"]]
    assert logged(tmp_path, "bodies") == [report_body(newer)]


def test_a_push_with_no_report_edits_nothing_and_says_why(tmp_path: Path) -> None:
    calls, summary = run_mark(tmp_path, "", "", LATER)
    assert calls == []
    assert summary == (
        "This push wasn't mutated, and there's no report to mark: a pull request's changes are "
        "mutated once, when it's marked ready, or when the `mutate` label is added.\n"
    )


def test_a_report_from_before_heads_were_named_says_so_in_the_summary(tmp_path: Path) -> None:
    old = report_body().replace(f"<!-- mutation-pr-head: {HEAD} -->\n", "")
    calls, summary = run_mark(tmp_path, "99", old, LATER)
    assert len(calls) == 1
    assert "the report on the pull request doesn't name the head it measured" in summary


# The unlabel job (D3)


@pytest.mark.parametrize(
    ("answer", "code", "said"),
    [
        ("exit 0", 0, "Took the mutate label off"),
        ('echo "gh: Label does not exist (HTTP 404)" >&2; exit 1', 0, "already off"),
        ('echo "gh: Resource not accessible (HTTP 403)" >&2; exit 1', 1, ""),
    ],
)
def test_the_label_is_taken_off_and_only_a_label_already_gone_is_not_an_error(
    tmp_path: Path, answer: str, code: int, said: str
) -> None:
    env = scripted_gh(tmp_path, f"  *DELETE*) {answer};;\n")
    done = run_step(tmp_path, env, "unlabel", "Take the label off")
    assert done.returncode == code, done.stderr
    assert said in done.stdout
    assert logged(tmp_path, "calls") == [
        "api -X DELETE repos/troupe-run/troupe/issues/5/labels/mutate"
    ]
    if code:
        assert "HTTP 403" in done.stderr
