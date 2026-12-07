"""scripts/claude_settings.py generates each governed repository's .claude/settings.json from the
guard's hooks and one plugin policy (spec: claude-plugins; plugin-settings-531 design D1 to D3)."""

import copy
import json
from pathlib import Path
from typing import Any

import pytest

import claude_settings

BASE: dict[str, Any] = {
    "$schema": "https://json.schemastore.org/claude-code-settings.json",
    "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "guard"}]}]},
}

POLICY: dict[str, Any] = {
    "marketplace": {"name": "troupe-run", "repo": "troupe-run/claude-plugins", "autoUpdate": True},
    "repositories": {
        "claude-plugins": ["troupe-coordination"],
        "infrastructure": ["troupe-coordination"],
        "troupe": ["troupe-coordination", "troupe-decisions"],
        "website": ["troupe-coordination"],
    },
}
TARGETS = ["claude-plugins", "troupe", "website"]


def policy(**changes: object) -> dict[str, Any]:
    result = copy.deepcopy(POLICY)
    result.update(changes)
    return result


def generate(policy: dict[str, Any] = POLICY) -> dict[str, dict[str, Any]]:
    return {
        name: json.loads(text)
        for name, text in claude_settings.generate(BASE, policy, TARGETS).items()
    }


def refusal(policy: dict[str, Any], targets: list[str] = TARGETS) -> str:
    with pytest.raises(claude_settings.PolicyError) as raised:
        claude_settings.generate(BASE, policy, targets)
    return str(raised.value)


# The renderer moves no hook line (task 1.1)


def test_this_repositorys_settings_round_trip_through_the_renderer_byte_for_byte() -> None:
    text = claude_settings.SETTINGS.read_text(encoding="utf-8")
    assert claude_settings.render(json.loads(text)) == text


# What each repository gets


def test_troupe_enables_coordination_and_decisions_from_the_marketplace_and_nothing_else() -> None:
    troupe = generate()["troupe"]
    assert troupe["extraKnownMarketplaces"] == {
        "troupe-run": {
            "source": {"source": "github", "repo": "troupe-run/claude-plugins"},
            "autoUpdate": True,
        }
    }
    assert troupe["enabledPlugins"] == {
        "troupe-coordination@troupe-run": True,
        "troupe-decisions@troupe-run": True,
    }


@pytest.mark.parametrize("name", ["infrastructure", "website", "claude-plugins"])
def test_the_other_repositories_enable_only_coordination(name: str) -> None:
    assert generate()[name]["enabledPlugins"] == {"troupe-coordination@troupe-run": True}


def test_every_repository_keeps_the_hooks_and_the_schema_first() -> None:
    for settings in generate().values():
        assert settings["hooks"] == BASE["hooks"]
        assert list(settings) == ["$schema", "extraKnownMarketplaces", "enabledPlugins", "hooks"]


def test_plugin_keys_already_in_the_source_are_replaced_not_merged() -> None:
    base = {**BASE, "enabledPlugins": {"stray@elsewhere": True}}
    generated = json.loads(claude_settings.generate(base, POLICY, TARGETS)["website"])
    assert generated["enabledPlugins"] == {"troupe-coordination@troupe-run": True}


def test_auto_update_is_left_out_when_the_policy_leaves_it_out() -> None:
    marketplace = {k: v for k, v in POLICY["marketplace"].items() if k != "autoUpdate"}
    entry = generate(policy(marketplace=marketplace))["troupe"]["extraKnownMarketplaces"]
    assert entry == {
        "troupe-run": {"source": {"source": "github", "repo": "troupe-run/claude-plugins"}}
    }


def test_every_repository_turns_auto_update_on_for_the_marketplace() -> None:
    for name, settings in generate().items():
        assert settings["extraKnownMarketplaces"]["troupe-run"]["autoUpdate"] is True, name


def test_the_repositories_generated_are_this_one_and_each_target() -> None:
    assert sorted(generate()) == ["claude-plugins", "infrastructure", "troupe", "website"]


# What the policy refuses


def test_a_plugin_named_for_a_marketplace_is_named_with_its_repository() -> None:
    repositories = {**POLICY["repositories"], "website": ["other@elsewhere"]}
    assert "website names other@elsewhere" in refusal(policy(repositories=repositories))


def test_a_guard_target_with_no_entry_is_named() -> None:
    repositories = {k: v for k, v in POLICY["repositories"].items() if k != "website"}
    assert "website is governed but has no entry" in refusal(policy(repositories=repositories))


def test_an_entry_for_an_ungoverned_repository_is_named() -> None:
    repositories = {**POLICY["repositories"], ".github": ["troupe-coordination"]}
    assert ".github has an entry but is neither" in refusal(policy(repositories=repositories))


def test_an_auto_update_that_isnt_a_boolean_is_named() -> None:
    marketplace = {**POLICY["marketplace"], "autoUpdate": "yes"}
    assert "`autoUpdate` must be true or false" in refusal(policy(marketplace=marketplace))


def test_an_unknown_marketplace_key_is_named() -> None:
    marketplace = {**POLICY["marketplace"], "ref": "main"}
    assert "unknown marketplace key `ref`" in refusal(policy(marketplace=marketplace))


def test_a_marketplace_with_no_repo_is_named() -> None:
    assert "marketplace `repo` must be" in refusal(policy(marketplace={"name": "troupe-run"}))


def test_a_missing_marketplace_is_named() -> None:
    assert "`marketplace` must be an object" in refusal({"repositories": POLICY["repositories"]})


def test_missing_repositories_are_named() -> None:
    assert "`repositories` must be an object" in refusal({"marketplace": POLICY["marketplace"]})


def test_plugins_that_arent_a_list_of_names_are_named() -> None:
    repositories = {**POLICY["repositories"], "troupe": "troupe-coordination"}
    assert "troupe's plugins must be a list" in refusal(policy(repositories=repositories))


def test_a_plugin_listed_twice_is_named() -> None:
    repositories = {**POLICY["repositories"], "troupe": ["troupe-decisions", "troupe-decisions"]}
    assert "troupe lists a plugin twice" in refusal(policy(repositories=repositories))


def test_every_problem_is_named_at_once() -> None:
    repositories = {"infrastructure": ["a@b"], ".github": []}
    message = refusal(policy(repositories=repositories))
    assert "troupe is governed but has no entry" in message
    assert ".github has an entry" in message
    assert "infrastructure names a@b" in message


# The real files


@pytest.mark.claude_plugins
@pytest.mark.tofu
def test_the_real_policy_is_the_expected_one_with_auto_update_on() -> None:
    real = json.loads(claude_settings.POLICY.read_text(encoding="utf-8"))
    assert real == POLICY
    assert sorted(real["repositories"]) == sorted(["infrastructure", *claude_settings.targets()])


@pytest.mark.claude_plugins
@pytest.mark.tofu
def test_the_generated_files_are_up_to_date() -> None:
    files = claude_settings.generated()
    assert claude_settings.stale(claude_settings.SETTINGS, claude_settings.OUT, files) == []


# stale() and write()


def files() -> dict[str, str]:
    return {"infrastructure": "own\n", "troupe": "troupe\n", "website": "website\n"}


def test_a_stale_or_missing_or_extra_file_is_named_with_the_command(tmp_path: Path) -> None:
    settings = tmp_path / "settings.json"
    settings.write_text("old\n", encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    (out / "troupe.json").write_text("old\n", encoding="utf-8")
    (out / "gone.json").write_text("x\n", encoding="utf-8")
    run = "run `uv run scripts/claude_settings.py`"
    assert claude_settings.stale(settings, out, files()) == [
        f".claude/settings.json is out of date: {run}",
        f"tofu/claude-settings/troupe.json is out of date: {run}",
        f"tofu/claude-settings/website.json is out of date: {run}",
        f"tofu/claude-settings/gone.json is no longer generated: {run}",
    ]


def test_a_hand_enabled_plugin_in_a_copy_is_named(tmp_path: Path) -> None:
    generated = claude_settings.generate(BASE, POLICY, TARGETS)
    settings = tmp_path / "settings.json"
    out = tmp_path / "out"
    claude_settings.write(settings, out, generated)
    website = json.loads((out / "website.json").read_text(encoding="utf-8"))
    website["enabledPlugins"]["troupe-decisions@troupe-run"] = True
    (out / "website.json").write_text(claude_settings.render(website), encoding="utf-8")
    assert claude_settings.stale(settings, out, generated) == [
        "tofu/claude-settings/website.json is out of date: run `uv run scripts/claude_settings.py`"
    ]


def test_writing_writes_this_repositorys_own_file_and_one_copy_per_target(tmp_path: Path) -> None:
    settings = tmp_path / "settings.json"
    out = tmp_path / "out"
    out.mkdir()
    (out / "gone.json").write_text("x\n", encoding="utf-8")
    claude_settings.write(settings, out, files())
    assert settings.read_text(encoding="utf-8") == "own\n"
    assert sorted(p.name for p in out.iterdir()) == ["troupe.json", "website.json"]
    assert claude_settings.stale(settings, out, files()) == []


def test_main_refuses_a_bad_policy_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def bad() -> dict[str, str]:
        raise claude_settings.PolicyError("troupe is governed but has no entry")

    monkeypatch.setattr(claude_settings, "generated", bad)
    monkeypatch.setattr(claude_settings, "OUT", tmp_path / "out")
    assert claude_settings.main() == 1
    assert "troupe is governed but has no entry" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()
