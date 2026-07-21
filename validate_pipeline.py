#!/usr/bin/env python3
"""Validate the pipeline's own artifacts against the contract it prescribes.

This repository asks agents to respect declared roles, versioned prompts and
self-contained contracts. This script applies the same discipline to the
repository itself. It is the quality gate for the quality gates.

Checks:
  1. JSON templates parse.
  2. Prompt filenames follow PROMPT_NN_<slug>_vN.md and are numbered without gaps.
  3. Each prompt declares a title line carrying its version, and an Obiettivo.
  4. Cross-references between prompts point at the version actually on disk.
  5. Relative Markdown links resolve to existing files.

Exit code 0 = all gates pass. Non-zero = at least one gate failed.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"

# Human-readable agent name -> prompt number, used for cross-reference checks.
AGENT_NAMES = {
    "Discovery Interview": 1,
    "Repo Seed Generator": 2,
    "Planner Agent": 3,
    "Executor Agent": 4,
    "Reviewer Agent": 5,
    "Complexity Manager": 6,
    "Integration Guard": 7,
}

FILENAME_RE = re.compile(r"^PROMPT_(\d{2})_([a-z0-9_]+)_v(\d+)\.md$")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")

failures: list[str] = []
checks_run = 0


def fail(gate: str, message: str) -> None:
    failures.append(f"[{gate}] {message}")


def check_json_templates() -> None:
    """Gate 1 — every JSON artifact must parse."""
    global checks_run
    for path in sorted(ROOT.rglob("*.json")):
        if ".git" in path.parts:
            continue
        checks_run += 1
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            fail("JSON", f"{path.relative_to(ROOT)}: {exc}")


def load_prompts() -> dict[int, tuple[Path, int]]:
    """Gate 2 — filenames are well formed and numbering has no gaps."""
    global checks_run
    found: dict[int, tuple[Path, int]] = {}

    for path in sorted(PROMPTS.glob("*.md")):
        checks_run += 1
        match = FILENAME_RE.match(path.name)
        if not match:
            fail("NAMING", f"{path.name}: expected PROMPT_NN_<slug>_vN.md")
            continue

        number, _, version = int(match.group(1)), match.group(2), int(match.group(3))
        if number in found:
            fail("NAMING", f"duplicate prompt number {number:02d}")
            continue
        found[number] = (path, version)

    if found:
        expected = set(range(1, max(found) + 1))
        for missing in sorted(expected - set(found)):
            fail("NAMING", f"prompt {missing:02d} is missing — numbering has a gap")

    return found


def check_prompt_structure(prompts: dict[int, tuple[Path, int]]) -> None:
    """Gate 3 — each prompt states its version in the title and declares an Obiettivo."""
    global checks_run
    for number, (path, version) in sorted(prompts.items()):
        text = path.read_text(encoding="utf-8")
        first_line = text.split("\n", 1)[0].strip()

        checks_run += 1
        if not re.search(rf"\bv{version}\b", first_line):
            fail(
                "STRUCTURE",
                f"{path.name}: title line does not carry version v{version} "
                f"(found: {first_line[:60]!r})",
            )

        checks_run += 1
        if not re.search(r"^Obiettivo\s*:", text, re.MULTILINE):
            fail("STRUCTURE", f"{path.name}: no 'Obiettivo:' declaration found")


def check_cross_references(prompts: dict[int, tuple[Path, int]]) -> None:
    """Gate 4 — a prompt referring to another agent must cite the version on disk.

    This is the drift catcher: prompts are versioned independently, and a
    reference such as "Reviewer Agent v2" silently rots the moment the
    Reviewer is bumped to v3.
    """
    global checks_run
    versions = {number: version for number, (_, version) in prompts.items()}

    for _, (path, _) in sorted(prompts.items()):
        text = path.read_text(encoding="utf-8")
        for agent, target_number in AGENT_NAMES.items():
            expected = versions.get(target_number)
            if expected is None:
                continue
            for cited in re.findall(rf"{re.escape(agent)}\s*(?:\([^)]*\)\s*)?v(\d+)", text):
                checks_run += 1
                if int(cited) != expected:
                    fail(
                        "DRIFT",
                        f"{path.name}: refers to '{agent} v{cited}' "
                        f"but prompt {target_number:02d} on disk is v{expected}",
                    )


def check_relative_links() -> None:
    """Gate 5 — relative Markdown links must resolve."""
    global checks_run
    for path in sorted(ROOT.rglob("*.md")):
        if ".git" in path.parts:
            continue
        for target in MD_LINK_RE.findall(path.read_text(encoding="utf-8")):
            target = target.split("#", 1)[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            checks_run += 1
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                fail("LINK", f"{path.relative_to(ROOT)} -> {target} does not exist")


def main() -> int:
    check_json_templates()
    prompts = load_prompts()
    check_prompt_structure(prompts)
    check_cross_references(prompts)
    check_relative_links()

    print(f"Ran {checks_run} checks across {len(prompts)} prompts.\n")

    if failures:
        print(f"FAILED — {len(failures)} problem(s):\n")
        for line in failures:
            print(f"  {line}")
        return 1

    print("PASS — all gates green.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
