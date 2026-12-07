#!/usr/bin/env python3
"""Check that every test marked known_bug still fails, and fails for its bug.

Usage: verify_known_bugs.py KNOWN_BUGS_JUNIT [--gate GATE_JUNIT]

KNOWN_BUGS_JUNIT is the JUnit XML from `pytest -m known_bug`. tests/conftest.py
writes each test's bug ID into it as a `known_bug` property. A test is
"caught" only if it failed an assertion whose message names that ID. Any other
result fails this check:

- passed: the bug looks fixed. Remove the marker and update docs/SEEDED_BUGS.md.
- failed without the ID in its failure message, errored (even alongside a
  failure) or skipped: the test broke for another
  reason (timeout, login, setup), so it no longer proves anything.

With --gate, the regression gate's counts are added to the summary.
The summary is printed and, on GitHub Actions, written to $GITHUB_STEP_SUMMARY.
Standard library only, so it runs on the bare CI runner.
"""

from __future__ import annotations

import argparse
import os
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Result:
    test: str
    bug_ids: list[str]
    status: str  # caught | fixed? | wrong reason | error | skipped | no marker
    detail: str

    @property
    def ok(self) -> bool:
        return self.status == "caught"


def test_name(case: ET.Element) -> str:
    return f"{case.get('classname', '')}::{case.get('name', '')}".lstrip(":")


def first_line(text: str | None) -> str:
    lines = (text or "").strip().splitlines()
    return lines[0][:160] if lines else ""


def classify(case: ET.Element) -> Result:
    bug_ids = [
        prop.get("value", "")
        for prop in case.iter("property")
        if prop.get("name") == "known_bug"
    ]
    name = test_name(case)
    if not bug_ids:
        return Result(name, [], "no marker", "selected by -m known_bug but no bug ID was recorded")

    # Checked before <failure>: pytest writes both when the test fails and its
    # setup or teardown also errors, and the error must not hide behind a catch.
    error = case.find("error")
    if error is not None:
        return Result(name, bug_ids, "error", first_line(error.get("message")))

    failure = case.find("failure")
    if failure is not None:
        # Only the message (the exception text), never failure.text: that is the
        # traceback, which quotes the test's source, so a literal "BUG-001" in a
        # decorator or comment would make any failure look like the right one.
        message = failure.get("message", "")
        missing = [bug for bug in bug_ids if bug not in message]
        if missing:
            return Result(
                name, bug_ids, "wrong reason",
                f"failed, but the failure message does not name {', '.join(missing)}: "
                f"{first_line(message)}",
            )
        return Result(name, bug_ids, "caught", first_line(message))

    skipped = case.find("skipped")
    if skipped is not None:
        return Result(name, bug_ids, "skipped", first_line(skipped.get("message")))

    return Result(
        name, bug_ids, "fixed?",
        "passed: the bug looks fixed. Remove the known_bug marker and update docs/SEEDED_BUGS.md",
    )


def gate_counts(path: Path) -> dict[str, int]:
    totals = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    for suite in ET.parse(path).getroot().iter("testsuite"):
        for key in totals:
            totals[key] += int(suite.get(key, 0))
    return totals


def summary(results: list[Result], gate: dict[str, int] | None) -> str:
    out = ["## Test results", ""]
    if gate is not None:
        not_passed = gate["failures"] + gate["errors"] + gate["skipped"]
        passed = gate["tests"] - not_passed
        out.append(
            f"**Regression gate:** {passed} passed, {gate['failures']} failed, "
            f"{gate['errors']} errors, {gate['skipped']} skipped"
        )
        out.append("")
    caught = sum(r.ok for r in results)
    out += [
        f"**Known defects:** {caught} of {len(results)} tests still catch their documented bug "
        "(`docs/SEEDED_BUGS.md`)",
        "",
        "| Result | Bug | Test | Detail |",
        "|---|---|---|---|",
    ]
    for r in results:
        icon = "✅" if r.ok else "❌"
        detail = r.detail.replace("|", "\\|")
        out.append(f"| {icon} {r.status} | {', '.join(r.bug_ids) or '-'} | `{r.test}` | {detail} |")
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("junit", type=Path, help="JUnit XML from `pytest -m known_bug`")
    parser.add_argument("--gate", type=Path, help="JUnit XML from the regression gate run")
    args = parser.parse_args()

    if not args.junit.is_file():
        print(f"::error::{args.junit} not found; did the known-bug run start?")
        return 1

    results = [classify(case) for case in ET.parse(args.junit).getroot().iter("testcase")]
    gate = gate_counts(args.gate) if args.gate and args.gate.is_file() else None

    text = summary(results, gate)
    print(text)
    if step_summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(step_summary, "a", encoding="utf-8") as fh:
            fh.write(text)

    if not results:
        print("::error::No known_bug tests ran. Was the marker removed or the selection wrong?")
        return 1
    for r in results:
        if not r.ok:
            print(f"::error title=Known bug check ({r.status})::{r.test}: {r.detail}")
    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
