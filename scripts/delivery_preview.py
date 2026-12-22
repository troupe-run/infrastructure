"""Check what a delivery would write to each guard target against that target's main (spec:
guard-delivery, "A delivery is checked against each target's main before it's applied";
delivery-preview design).

Usage (each under `uv run --no-config --no-project --python 3.15`):
    scripts/delivery_preview.py deliveries [--from REV]
    scripts/delivery_preview.py changed [--from REV]
    scripts/delivery_preview.py run --target NAME [--from REV]
        [--target-ref REF | --target-dir DIR] [--entry-point-from FILE]

`deliveries` prints, as JSON, every file the apply would write to each target, with its content
and whether it's executable. It evaluates the OpenTofu locals the apply reads
(tofu/guard_delivery.tf and tofu/dependabot.tf) with `tofu console` in a scratch module, because
`tofu console` on tofu/ reads the encrypted state (design D1). No list of files is kept here.

`changed` prints `targets=<JSON list>` for $GITHUB_OUTPUT: the targets whose main the delivery
would change (design D2, D4). `run` writes the delivery over a target's main and runs the target's
own entry point, `uv run scripts/check.py --delivery`, from its root (design D3). Exit 0 is a pass.

`result PREVIEWS DELIVERIES TARGETS` judges the required `delivery preview` check from the matrix's
result, the `deliveries` job's result and its answer (design D4).

`--from REV` evaluates another revision of this repository, and `--target-ref` checks out another
revision of the target, to replay a delivery (design D7). `--entry-point-from` is for replays only:
it copies a scripts/check.py in before running it, for a target revision older than its entry
point.

Standard library only: CI runs it without installing the project, on the supported Python (spec:
python-pin). It needs `tofu` and `git` on the PATH, and `uv` for `run`.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import runner_capacity  # noqa: E402  (beside this script: what each result means)
import tofu_text  # noqa: E402  (beside this script)

ORG = "troupe-run"
LIST = ".github/guard-delivery.json"
ENTRY_POINT = ["uv", "run", "scripts/check.py", "--delivery"]
ENTRY_POINT_TEXT = "uv run scripts/check.py --delivery"
SPEC = "spec: guard-delivery"

# The directories the delivered sources are read from, linked into the scratch module's root so
# its file() calls read them (as test_delivery_targets.py did before this script).
SOURCE_DIRS = ("scripts", ".githooks", ".claude", ".github", ".agents")

# The generated files under tofu/ that the locals read: the Dependabot configurations
# (tofu/dependabot.tf) and each target's Claude settings (spec: claude-plugins).
GENERATED_DIRS = ("dependabot", "claude-settings")

# Variables from this script's own uv environment, which would point the target's `uv run` at it.
FOREIGN_ENV = ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "PYTHONPATH")


class PreviewError(Exception):
    """A preview that can't go on: the message says what and how to fix it."""


@dataclass(frozen=True)
class File:
    content: str
    executable: bool


Delivery = dict[str, dict[str, File]]
"""Each target's delivered files by path."""


@dataclass(frozen=True)
class Changes:
    changed: tuple[str, ...]
    dropped: tuple[str, ...]

    @property
    def empty(self) -> bool:
        return not self.changed and not self.dropped


def locals_block(text: str, name: str) -> str:
    """The first top-level `locals { ... }` block of a .tf file's text."""
    start = text.find("locals {")
    end = text.find("\n}\n", start)
    if start < 0 or end < 0:
        raise PreviewError(f"tofu/{name} has no top-level locals block for the preview to evaluate")
    return text[start : end + 3]


def scratch_module(source: Path) -> str:
    """The locals the apply reads, with each target's module reference replaced by its name."""
    guard_tf = (source / "tofu" / "guard_delivery.tf").read_text(encoding="utf-8")
    repositories_tf = (source / "tofu" / "repositories.tf").read_text(encoding="utf-8")
    dependabot_tf = (source / "tofu" / "dependabot.tf").read_text(encoding="utf-8")
    guard = locals_block(guard_tf, "guard_delivery.tf")
    for key, name in tofu_text.module_names(repositories_tf).items():
        guard = guard.replace(f"module.{key}.name", json.dumps(name))
    return guard + "\n" + locals_block(dependabot_tf, "dependabot.tf")


EXPRESSION = (
    "jsonencode({targets = local.guard_targets, "
    "deliveries = {for k, v in local.guard_deliveries : k => "
    "{repository = v.repository, file = v.file, content = v.content}}, "
    "lists = local.guard_lists, "
    "dependabot = local.dependabot_files, dependabot_path = local.dependabot_path})\n"
)


def evaluate(source: Path) -> dict[str, object]:
    """The delivery locals of the repository tree at `source`, evaluated by OpenTofu."""
    tofu = shutil.which("tofu")
    if tofu is None:
        raise PreviewError("tofu isn't on the PATH. Fix: install OpenTofu (README)")
    with tempfile.TemporaryDirectory(prefix="delivery-") as scratch:
        root = Path(scratch)
        (root / "tofu").mkdir()
        for entry in SOURCE_DIRS:
            (root / entry).symlink_to(source / entry, target_is_directory=True)
        for generated in GENERATED_DIRS:
            (root / "tofu" / generated).symlink_to(
                source / "tofu" / generated, target_is_directory=True
            )
        (root / "tofu" / "main.tf").write_text(scratch_module(source), encoding="utf-8")
        done = subprocess.run(
            [tofu, "console"],
            cwd=root / "tofu",
            input=EXPRESSION,
            capture_output=True,
            text=True,
            check=False,
        )
    failed = PreviewError(f"tofu console couldn't evaluate the delivery:\n{done.stderr}")
    if done.returncode != 0:
        raise failed
    # tofu console exits 0 when a local can't be evaluated, such as a file() of a missing file,
    # and prints "(known after apply)" with the error on stderr (plugin-settings-531 task 2.2).
    try:
        evaluated: dict[str, object] = json.loads(json.loads(done.stdout.strip()))
    except json.JSONDecodeError:
        raise failed from None
    return evaluated


def executable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def delivery_of(source: Path) -> Delivery:
    """Each target's files, from the evaluated locals: the guard's deliveries, its list, and the
    target's Dependabot configuration, which tofu/dependabot.tf delivers."""
    evaluated = evaluate(source)
    targets = sorted(str(name) for name in evaluated["targets"])  # type: ignore[attr-defined]
    result: Delivery = {name: {} for name in targets}
    deliveries: Mapping[str, Mapping[str, str]] = evaluated["deliveries"]  # type: ignore[assignment]
    for item in deliveries.values():
        path = item["file"]
        result[item["repository"]][path] = File(item["content"], executable(source / path))
    dependabot: Mapping[str, str] = evaluated["dependabot"]  # type: ignore[assignment]
    for name in targets:
        if name in dependabot:
            result[name][str(evaluated["dependabot_path"])] = File(dependabot[name], False)
    return result


def tree_at(revision: str, into: Path) -> Path:
    """This repository's tree at `revision`, extracted under `into`."""
    archive = into / "source.tar"
    with archive.open("wb") as out:
        done = subprocess.run(
            ["git", "archive", "--format=tar", revision],
            cwd=REPO,
            stdout=out,
            stderr=subprocess.PIPE,
            check=False,
        )
    if done.returncode != 0:
        raise PreviewError(f"git archive {revision} failed: {done.stderr.decode().strip()}")
    tree = into / "source"
    with tarfile.open(archive) as tar:
        tar.extractall(tree, filter="tar")
    return tree


def load_delivery(revision: str | None) -> Delivery:
    if revision is None:
        return delivery_of(REPO)
    with tempfile.TemporaryDirectory(prefix="delivery-from-") as scratch:
        return delivery_of(tree_at(revision, Path(scratch)))


def listed(target: Path) -> set[str]:
    """The files the target's current delivery list names, or none before its first delivery."""
    path = target / LIST
    if not path.is_file():
        return set()
    try:
        return set(json.loads(path.read_text(encoding="utf-8"))["files"])
    except (ValueError, KeyError, TypeError) as error:
        raise PreviewError(f"{LIST} in the target isn't a delivery list ({error})") from error


def changes(files: Mapping[str, File], target: Path) -> Changes:
    """What the delivery would change in the tree at `target` (design D2)."""
    changed = []
    for path, wanted in sorted(files.items()):
        there = target / path
        if (
            not there.is_file()
            or there.read_bytes() != wanted.content.encode("utf-8")
            or executable(there) != wanted.executable
        ):
            changed.append(path)
    dropped = sorted(p for p in listed(target) - set(files) if (target / p).exists())
    return Changes(tuple(changed), tuple(dropped))


def overlay(files: Mapping[str, File], found: Changes, target: Path) -> None:
    """Write the changed files with their source's mode and delete the dropped ones."""
    for path in found.changed:
        there = target / path
        there.parent.mkdir(parents=True, exist_ok=True)
        there.write_bytes(files[path].content.encode("utf-8"))
        there.chmod(0o755 if files[path].executable else 0o644)
    for path in found.dropped:
        (target / path).unlink()


def git(cwd: Path, *args: str) -> None:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise PreviewError(f"git {' '.join(args)} failed: {done.stderr.strip()}")


def clone(name: str, ref: str, into: Path) -> Path:
    """The target at `ref` (a branch or a commit), fetched shallowly from GitHub."""
    tree = into / name
    tree.mkdir()
    git(tree, "init", "--quiet")
    git(tree, "fetch", "--quiet", "--depth", "1", f"https://github.com/{ORG}/{name}.git", ref)
    git(tree, "checkout", "--quiet", "FETCH_HEAD")
    return tree


def annotate(kind: str, message: str, env: Mapping[str, str]) -> str:
    return f"::{kind}::{message}" if env.get("GITHUB_ACTIONS") == "true" else message


def entry_point_env(env: Mapping[str, str]) -> dict[str, str]:
    return {key: value for key, value in env.items() if key not in FOREIGN_ENV}


def check_target(name: str, target: Path, env: Mapping[str, str]) -> int:
    """Run the target's entry point on the overlaid tree; 0 when it passed."""
    if not (target / "scripts" / "check.py").is_file():
        message = f"{name}: no scripts/check.py, so the delivery can't be checked ({SPEC})"
        print(annotate("error", message, env), flush=True)
        return 1
    uv = shutil.which("uv", path=env.get("PATH"))
    if uv is None:
        raise PreviewError(
            "uv isn't on the PATH, and the entry point runs under it. Fix: install uv"
        )
    print(f"==> {name}: {ENTRY_POINT_TEXT}", flush=True)
    done = subprocess.run([uv, *ENTRY_POINT[1:]], cwd=target, env=entry_point_env(env), check=False)
    if done.returncode != 0:
        message = f"{name}: {ENTRY_POINT_TEXT} failed (exit {done.returncode})"
        print(annotate("error", message, env), flush=True)
        return 1
    print(f"{name}: {ENTRY_POINT_TEXT} passed", flush=True)
    return 0


def describe(name: str, found: Changes) -> str:
    parts = [f"changes {', '.join(found.changed)}"] if found.changed else []
    parts += [f"removes {', '.join(found.dropped)}"] if found.dropped else []
    return f"{name}: the delivery {'; '.join(parts)}"


def unchanged(name: str) -> str:
    return f"{name}: the delivery changes nothing on its main, so it isn't checked"


@dataclass(frozen=True)
class RunOptions:
    name: str
    source: str | None
    ref: str
    directory: Path | None
    entry_point_from: Path | None


def run_in(options: RunOptions, delivery: Delivery, target: Path, env: Mapping[str, str]) -> int:
    files = delivery[options.name]
    found = changes(files, target)
    if found.empty:
        print(annotate("notice", unchanged(options.name), env), flush=True)
        return 0
    print(describe(options.name, found), flush=True)
    overlay(files, found, target)
    if options.entry_point_from is not None:
        print(f"replay: scripts/check.py from {options.entry_point_from}", flush=True)
        shutil.copyfile(options.entry_point_from, target / "scripts" / "check.py")
    return check_target(options.name, target, env)


def run(options: RunOptions, env: Mapping[str, str]) -> int:
    delivery = load_delivery(options.source)
    if options.name not in delivery:
        raise PreviewError(
            f"{options.name} isn't a guard target; the targets are {', '.join(sorted(delivery))}"
        )
    if options.directory is not None:
        return run_in(options, delivery, options.directory, env)
    with tempfile.TemporaryDirectory(prefix="delivery-target-") as scratch:
        target = clone(options.name, options.ref, Path(scratch))
        return run_in(options, delivery, target, env)


Fetch = Callable[[str, str, Path], Path]
"""How a target's tree is fetched: its name, the ref, and a directory to fetch it under."""


def changed_targets(delivery: Delivery, env: Mapping[str, str], fetch: Fetch = clone) -> list[str]:
    """The targets whose main the delivery would change, saying which and what."""
    result = []
    with tempfile.TemporaryDirectory(prefix="delivery-targets-") as scratch:
        for name, files in sorted(delivery.items()):
            found = changes(files, fetch(name, "main", Path(scratch)))
            if found.empty:
                print(annotate("notice", unchanged(name), env), file=sys.stderr, flush=True)
            else:
                print(describe(name, found), file=sys.stderr, flush=True)
                result.append(name)
    return result


def result_problem(previews: str, deliveries: str, targets: str) -> str | None:
    """Why `delivery preview` fails, or None when it passes. Any result not named here fails, so a
    skip nobody asked for can't pass as one that was; runner_capacity says why (know-abandoned-legs
    design D2)."""
    if deliveries != "success":
        return (
            f"`deliveries` was {deliveries or 'not run'}, so nothing showed which targets the "
            "delivery changes; its log says why"
        )
    if previews == "success" and targets not in ("", "[]"):
        return None
    if previews == "skipped" and targets == "[]":
        return None
    if previews == "skipped":
        return (
            f"the previews were skipped, but `deliveries` answered targets={targets or '(nothing)'}"
        )
    if previews == "success":
        return (
            f"the previews passed, but `deliveries` answered targets={targets or '(nothing)'}, so "
            "none should have run"
        )
    return runner_capacity.result_problem("the previews'", previews)


def as_json(delivery: Delivery) -> str:
    return json.dumps(
        {
            name: {
                path: {"content": f.content, "executable": f.executable}
                for path, f in files.items()
            }
            for name, files in delivery.items()
        },
        indent=2,
        sort_keys=True,
    )


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="delivery_preview.py", description=__doc__.split("\n")[0])
    commands = top.add_subparsers(dest="command", required=True)
    for name in ("deliveries", "changed", "run"):
        sub = commands.add_parser(name)
        sub.add_argument("--from", dest="source", metavar="REV", help="this repository's revision")
    judge = commands.add_parser("result")
    for name in ("previews", "deliveries", "targets"):
        judge.add_argument(name)
    sub = commands.choices["run"]
    sub.add_argument("--target", required=True)
    where = sub.add_mutually_exclusive_group()
    where.add_argument("--target-ref", default="main", help="the target's branch or commit")
    where.add_argument("--target-dir", type=Path, help="a checkout to overlay in place")
    sub.add_argument(
        "--entry-point-from",
        type=Path,
        help="replays only: copy this scripts/check.py into the target before running it",
    )
    return top


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] = os.environ) -> int:
    args = parser().parse_args(argv)
    if args.command == "result":
        problem = result_problem(args.previews, args.deliveries, args.targets)
        if problem is None:
            print(f"delivery preview: passed (targets checked: {args.targets})")
            return 0
        print(annotate("error", f"delivery preview: {problem}", env))
        return 1
    try:
        if args.command == "deliveries":
            print(as_json(load_delivery(args.source)))
            return 0
        if args.command == "changed":
            print(f"targets={json.dumps(changed_targets(load_delivery(args.source), env))}")
            return 0
        options = RunOptions(
            args.target, args.source, args.target_ref, args.target_dir, args.entry_point_from
        )
        return run(options, env)
    except PreviewError as error:
        print(annotate("error", f"delivery preview: {error}", env), file=sys.stderr, flush=True)
        return 2


if __name__ == "__main__":
    sys.exit(main())
