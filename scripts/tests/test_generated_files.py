"""scripts/generated_files.py writes .gitattributes from each generator's GENERATES, and each
declaration covers exactly the files its generator writes (spec: pr-review;
review-skips-generated-copies design D4)."""

from pathlib import Path

import pytest
from conftest import REPO, clean_env, git

import claude_settings
import dependabot_config
import generated_files

# The real files


def test_gitattributes_is_up_to_date() -> None:
    text = generated_files.render(generated_files.declarations())
    assert generated_files.stale(generated_files.ATTRIBUTES, text) == []


def test_the_generators_found_are_the_two_that_write_files_whole() -> None:
    """Found by their GENERATES, not listed: .claude/settings.json's hooks are edited by hand, so
    only the copies are declared."""
    assert generated_files.declarations() == {
        "scripts/claude_settings.py": ("tofu/claude-settings/*.json",),
        "scripts/dependabot_config.py": ("tofu/dependabot/*.yml",),
    }


@pytest.mark.claude_plugins
@pytest.mark.tofu
def test_claude_settings_declares_exactly_the_copies_it_writes() -> None:
    outputs = claude_settings.outputs(claude_settings.generated())
    assert "tofu/claude-settings/troupe.json" in outputs
    assert (
        generated_files.mismatches(REPO, "scripts/claude_settings.py", outputs, clean_env()) == []
    )


@pytest.mark.dependabot
@pytest.mark.labels
@pytest.mark.tofu
@pytest.mark.mutation
def test_dependabot_config_declares_exactly_the_files_it_writes() -> None:
    outputs = dependabot_config.outputs(dependabot_config.generated())
    assert "tofu/dependabot/troupe.yml" in outputs
    script = "scripts/dependabot_config.py"
    assert generated_files.mismatches(REPO, script, outputs, clean_env()) == []


def test_every_generator_found_says_what_it_writes() -> None:
    """Each generator has the generated() and outputs() its declaration test calls; a third one
    found also fails the test above until it has a test like the two before this."""
    for script in generated_files.declarations():
        module = __import__(Path(script).stem)
        assert callable(module.generated), script
        assert callable(module.outputs), script


def test_the_policy_and_the_hand_edited_settings_aren_t_marked() -> None:
    found = generated_files.marked(
        REPO, ["tofu/claude-plugins.json", ".claude/settings.json", "tofu/review.tf"], clean_env()
    )
    assert found == {}


# mismatches(), on a repository of its own


def repository(tmp_path: Path, attributes: str, files: list[str]) -> Path:
    git(tmp_path, "init", "-q")
    (tmp_path / ".gitattributes").write_text(attributes, encoding="utf-8")
    for name in files:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("x\n", encoding="utf-8")
    git(tmp_path, "add", "-A")
    return tmp_path


def test_a_written_file_the_declaration_misses_is_named(tmp_path: Path) -> None:
    repo = repository(tmp_path, "out/*.json generated-by=g.py\n", ["out/a.json", "out/b.yml"])
    assert generated_files.mismatches(repo, "g.py", ["out/a.json", "out/b.yml"], clean_env()) == [
        "out/b.yml: g.py writes it, but its GENERATES doesn't cover it"
    ]


def test_a_declaration_wider_than_what_is_written_is_named(tmp_path: Path) -> None:
    repo = repository(tmp_path, "out/* generated-by=g.py\n", ["out/a.json", "out/by-hand.json"])
    assert generated_files.mismatches(repo, "g.py", ["out/a.json"], clean_env()) == [
        "out/by-hand.json: g.py's GENERATES covers it, but g.py doesn't write it"
    ]


def test_a_file_marked_for_another_generator_counts_as_missed(tmp_path: Path) -> None:
    repo = repository(tmp_path, "out/*.json generated-by=other.py\n", ["out/a.json"])
    assert generated_files.mismatches(repo, "g.py", ["out/a.json"], clean_env()) == [
        "out/a.json: g.py writes it, but its GENERATES doesn't cover it"
    ]


def test_an_attribute_with_no_value_isn_t_a_mark(tmp_path: Path) -> None:
    attributes = "a.json generated-by\nb.json -generated-by\nc.json generated-by=\n"
    repo = repository(tmp_path, attributes, ["a.json", "b.json", "c.json"])
    assert generated_files.marked(repo, ["a.json", "b.json", "c.json"], clean_env()) == {}


# stale(), render() and declared()


def test_a_hand_edited_gitattributes_is_out_of_date(tmp_path: Path) -> None:
    text = generated_files.render({"scripts/g.py": ("out/*.json",)})
    path = tmp_path / ".gitattributes"
    path.write_text(text + "scripts/x.py generated-by=scripts/g.py\n", encoding="utf-8")
    assert generated_files.stale(path, text) == [
        ".gitattributes is out of date: run `uv run scripts/generated_files.py`"
    ]
    path.write_text(text, encoding="utf-8")
    assert generated_files.stale(path, text) == []
    assert generated_files.stale(tmp_path / "missing", text) != []


def test_render_names_each_pattern_s_generator_in_pattern_order() -> None:
    text = generated_files.render({"s/b.py": ("z/*",), "s/a.py": ("a/*.yml", "m/x.json")})
    assert text.startswith(generated_files.HEADER)
    assert text[len(generated_files.HEADER) :] == (
        "a/*.yml generated-by=s/a.py\nm/x.json generated-by=s/a.py\nz/* generated-by=s/b.py\n"
    )


def test_a_pattern_two_generators_declare_is_refused() -> None:
    with pytest.raises(
        generated_files.DeclarationError, match=r"declared by both s/a\.py and s/b\.py"
    ):
        generated_files.render({"s/a.py": ("out/*",), "s/b.py": ("out/*",)})


@pytest.mark.parametrize(
    "line",
    [
        "GENERATES = ()",
        'GENERATES = "out/*"',
        'GENERATES = ["out/*"]',
        'GENERATES = ("out/a b",)',
        'GENERATES = ("",)',
        "GENERATES = (PATTERN,)",
        'GENERATES = ("a/*",)\nGENERATES = ("b/*",)',
        'GENERATES: tuple[str, ...] = ("a/*",)',
        'GENERATES = ("a/*",)\nGENERATES += ("b/*",)',
        'GENERATES = ("#a/*",)',
        'GENERATES = ("!a/*",)',
        'GENERATES = ("[attr]a",)',
        'GENERATES = ("\\\\a",)',
        "GENERATES = ('\"a\"',)",
    ],
)
def test_a_malformed_declaration_is_refused_naming_the_script(tmp_path: Path, line: str) -> None:
    path = tmp_path / "g.py"
    path.write_text(f"PATTERN = 'x'\n{line}\n", encoding="utf-8")
    with pytest.raises(generated_files.DeclarationError, match=r"g\.py: GENERATES"):
        generated_files.declared(path, root=tmp_path)


def test_a_script_with_no_declaration_is_no_generator(tmp_path: Path) -> None:
    path = tmp_path / "g.py"
    path.write_text("OUT = ('out/*',)\ndef f():\n    GENERATES = ('x',)\n", encoding="utf-8")
    assert generated_files.declared(path, root=tmp_path) is None
