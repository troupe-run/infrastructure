"""No scheduled workflow here starts on the hour, when GitHub's load peaks and it delays or drops
the most scheduled runs (#664; event-driven-backstops design D6). Each cron's minute field is read
from every workflow under .github/workflows, so a new schedule is held to it too."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import REPO

WORKFLOWS = REPO / ".github" / "workflows"


def crons(text: str) -> list[str]:
    loaded = yaml.safe_load(text)
    if not isinstance(loaded, dict):
        return []
    # YAML 1.1 reads the key `on` as true.
    on: Any = loaded.get(True, loaded.get("on"))
    if not isinstance(on, dict):
        return []
    return [str(entry.get("cron")) for entry in on.get("schedule") or []]


def on_the_hour(cron: str) -> bool:
    """Whether any of the cron's minutes is 0: `0`, `*`, `*/n`, or `0` in a list or range."""
    minute = cron.split()[0]
    for part in minute.split(","):
        start = part.split("/")[0].split("-")[0]
        if start in {"0", "*"}:
            return True
    return False


SCHEDULED = sorted(path for path in WORKFLOWS.glob("*.y*ml") if crons(path.read_text("utf-8")))


def test_the_scheduled_workflows_are_found() -> None:
    names = {path.name for path in SCHEDULED}
    assert {"auto-merge.yml", "rerun-capacity.yml", "schedules.yml", "tofu.yml"} <= names


@pytest.mark.parametrize("path", SCHEDULED, ids=lambda path: path.name)
def test_no_schedule_starts_on_the_hour(path: Path) -> None:
    found = [cron for cron in crons(path.read_text("utf-8")) if on_the_hour(cron)]
    assert found == [], f"{path.name} starts on the hour: {found}"


@pytest.mark.parametrize(
    ("cron", "expected"),
    [
        ("0 6 * * *", True),
        ("0 12 * * *", True),
        ("* * * * *", True),
        ("*/15 * * * *", True),
        ("7,0 * * * *", True),
        ("0-5 * * * *", True),
        ("17 6 * * *", False),
        ("7,22,37,52 * * * *", False),
        ("41 * * * *", False),
        ("10 0 * * *", False),
    ],
)
def test_on_the_hour_reads_each_form_of_the_minute(cron: str, expected: bool) -> None:
    assert on_the_hour(cron) is expected


def test_a_mutated_schedule_is_caught() -> None:
    text = (WORKFLOWS / "tofu.yml").read_text("utf-8").replace('"17 6 * * *"', '"0 6 * * *"')
    assert any(on_the_hour(cron) for cron in crons(text))
