"""What each guard target receives, from tofu/guard_delivery.tf's own locals evaluated by OpenTofu
(spec: mutation-testing, "The repositories that get coverage and mutation testing are named in one
place"; quality-scope design D3).

The evaluation is scripts/delivery_preview.py's, the one CI's delivery preview reads (spec:
guard-delivery; delivery-preview design D1), so this test and the preview can't disagree.
"""

import json
from typing import Any

import pytest
from conftest import REPO

import delivery_preview
import tofu_text

# dependabot, claude_plugins: OpenTofu reads tofu/dependabot/ and tofu/claude-settings/ in its own
# process, which guard_pytest can't see.
pytestmark = [
    pytest.mark.tofu,
    pytest.mark.mutation,
    pytest.mark.dependabot,
    pytest.mark.claude_plugins,
]

TARGETS = {
    "module.repo_troupe.name": "troupe",
    "module.repo_website.name": "website",
    "module.repo_claude_plugins.name": "claude-plugins",
}
LIST = ".github/guard-delivery.json"


@pytest.fixture(scope="module")
def deliveries() -> dict[str, Any]:
    return delivery_preview.evaluate(REPO)


def files(deliveries: dict[str, Any], repository: str) -> set[str]:
    return {d["file"] for d in deliveries["deliveries"].values() if d["repository"] == repository}


def report_files() -> set[str]:
    return set(tofu_text.mutation_report_files(tofu_text.GUARD_DELIVERY_TF.read_text("utf-8")))


def listed() -> set[str]:
    return set(json.loads((REPO / "scripts" / "mutation.json").read_text("utf-8"))["repositories"])


def test_every_target_gets_the_guards_files_and_its_list(deliveries: dict[str, Any]) -> None:
    common = set(tofu_text.guard_files(tofu_text.GUARD_DELIVERY_TF.read_text("utf-8")))
    assert {"scripts/quality_gates.py", "scripts/quality_audit.py"} <= common
    for repository in TARGETS.values():
        assert common | {LIST} <= files(deliveries, repository), repository


def test_only_the_listed_targets_get_the_pull_request_report(deliveries: dict[str, Any]) -> None:
    """troupe is listed and website and claude-plugins aren't (#332, #494), so only troupe receives
    the report's files."""
    for repository in TARGETS.values():
        received = files(deliveries, repository) & report_files()
        assert received == (report_files() if repository in listed() else set()), repository
    assert "troupe" in listed()
    assert "website" not in listed()
    assert "claude-plugins" not in listed()


def test_the_targets_are_exactly_troupe_website_and_claude_plugins(
    deliveries: dict[str, Any],
) -> None:
    """claude-plugins joined once its main could run the guard (#494); nothing else receives it."""
    receiving = {d["repository"] for d in deliveries["deliveries"].values()}
    assert receiving == set(TARGETS.values())


def test_each_targets_list_names_exactly_what_it_receives(deliveries: dict[str, Any]) -> None:
    for repository in TARGETS.values():
        written = json.loads(deliveries["lists"][repository])
        assert written["source"] == "troupe-run/infrastructure"
        assert written["files"] == sorted(
            files(deliveries, repository) | {".github/dependabot.yml"}
        )
        [delivered] = [
            d["content"]
            for d in deliveries["deliveries"].values()
            if (d["repository"], d["file"]) == (repository, LIST)
        ]
        assert delivered == deliveries["lists"][repository]


def test_each_delivery_is_keyed_by_repository_and_file_and_carries_its_source(
    deliveries: dict[str, Any],
) -> None:
    for key, delivery in deliveries["deliveries"].items():
        assert key == f"{delivery['repository']}:{delivery['file']}"
        if delivery["file"] == ".claude/settings.json":
            # Each target's own generated copy (spec: claude-plugins).
            copy = REPO / "tofu" / "claude-settings" / f"{delivery['repository']}.json"
            assert delivery["content"] == copy.read_text(encoding="utf-8"), key
        elif delivery["file"] != LIST:
            source = (REPO / delivery["file"]).read_text(encoding="utf-8")
            assert delivery["content"] == source, key
