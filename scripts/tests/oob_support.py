"""The drift check's CI run and its policy token in tests (drift-policy-token design D3), in a
module of its own so test_oob.py stays readable in one go. Import no_policies_token into a test
module to make each test a hand run unless it says otherwise."""

from pathlib import Path

import pytest

import oob


@pytest.fixture(autouse=True)
def no_policies_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """A hand run unless a test says otherwise: the shell's OOB_POLICIES_TOKEN never leaks in."""
    monkeypatch.delenv(oob.POLICIES_TOKEN, raising=False)


def ci_token(
    monkeypatch: pytest.MonkeyPatch,
    fetch: oob.Fetch,
    token: str = "policy-token",  # noqa: S107 (a stand-in, never sent to GitHub)
) -> list[str]:
    """Set the policy token as tofu.yml's oob job does, and read with `fetch` for it too; returns
    the tokens oob asked token_gh for."""
    asked: list[str] = []

    def token_gh(given: str) -> oob.Fetch:
        asked.append(given)
        return fetch

    monkeypatch.setenv(oob.POLICIES_TOKEN, token)
    monkeypatch.setattr(oob, "token_gh", token_gh)
    return asked


def ci_main(
    oob_dir: Path, monkeypatch: pytest.MonkeyPatch, fetch: oob.Fetch, argv: list[str] | None = None
) -> tuple[int, Path]:
    """main as tofu.yml's oob job runs it (--ci unless argv says otherwise), with the policy token
    set and every read answered by `fetch`; returns the exit code and the run summary's path."""
    summary = oob_dir / "summary.md"
    monkeypatch.setattr(oob, "OOB", oob_dir)
    monkeypatch.setattr(oob, "ROOT", oob_dir)
    monkeypatch.setattr(oob, "gh", fetch)
    ci_token(monkeypatch, fetch)
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    return oob.main(["--ci"] if argv is None else argv), summary
