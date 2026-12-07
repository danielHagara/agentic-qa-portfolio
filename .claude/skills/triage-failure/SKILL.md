---
name: triage-failure
description: Run the pytest-playwright suite in Docker and classify each failing test as a known seeded bug, a new app defect, a test defect, a flaky test, or an environment problem, with evidence. Use when tests fail, when asked why a test fails, or when write-pom-tests produced unexpected failures. Never weakens assertions or edits app/ to make tests pass.
---

# Triage failures

## Rules
- Never weaken, remove, skip or xfail an assertion, and never change an expected value, to make a test pass. Change an expectation only when a documented source (`docs/ARCHITECTURE.md`, `docs/TEST_PLAN.md`, or the user) shows the test expected the wrong thing, and cite that source.
- Never edit `app/`. App defects are reported, not fixed.
- Tests marked `known_bug("BUG-NNN")` are already classified as known seeded bugs. Triage one only if it **passes** (the bug may be fixed: propose removing the marker and updating `docs/SEEDED_BUGS.md`) or fails with a message that doesn't name its ID (a test or environment problem hiding behind the marker).
- Propose fixes. Apply them only after the user approves.

## Steps
1. **Check the environment:** in `docker compose ps`, `web` must be `healthy`. If it isn't, run `docker compose up -d --build web` and read `docker compose logs web`.
2. **Run** the whole suite with `docker compose run --rm tests`, or only the failing tests with `docker compose run --rm tests pytest -k "<expr>"`. CI splits it in two: the gate (`-m "not known_bug"`) and the known-bug check (`-m known_bug` plus `.github/scripts/verify_known_bugs.py`).
3. **Collect evidence for each failure:**
   - The assertion message, the expected and actual values, and the Playwright call log (which locator, and how often it matched).
   - The files in `tests/test-results/<test-name>/`: `trace.zip` (the user can open it with `playwright show-trace`) and the failure screenshot.
   - The test's case ID and its row in `docs/TEST_PLAN.md`.
4. **Check for flakiness:** run that test alone 3 times. If it sometimes passes, it's flaky. Look for non-retrying reads, a missing wait before a reader, `time.sleep`, or dependence on other tests (running it alone with `-k` tells you).
5. **Reproduce it in the browser** with the Playwright MCP (`browser_navigate`, `browser_snapshot`), following the test's steps by hand. Compare what the app does with what the test expects.
6. **Classify it:**

   | Class | Evidence | Action |
   |---|---|---|
   | Known seeded bug | Matches an entry in `docs/SEEDED_BUGS.md` (read it at this step) | Report it as expected; change nothing |
   | New app defect | The browser shows the app breaking documented or clearly expected behaviour | Write a bug report; keep the test failing |
   | Test defect | The app is correct; the test's locator, wait, data or expectation is wrong | Propose a fix to the test or page object |
   | Flaky | Passes on some runs | Propose a proper wait; no retries and no longer timeouts |
   | Environment | Container down, image or browser version mismatch, port, permissions | Propose the infrastructure fix |

7. **Bug report** for a new app defect: title, steps to reproduce (UI and/or URL), expected vs actual, evidence (test ID, message, snapshot), the suspected location in `app/` (read only), and severity. Ask before saving it to a file.
8. **Report** a table `Test | Class | Evidence | Proposed action`, then wait for approval before changing anything.
