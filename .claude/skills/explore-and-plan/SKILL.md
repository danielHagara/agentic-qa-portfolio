---
name: explore-and-plan
description: Explore a live flow of the sandbox app with the Playwright MCP browser and draft a test plan from what was observed. Use when asked to explore, investigate or plan tests for a page or feature (e.g. "explore the login flow", "plan tests for filters") before any test code exists. Presents the plan for approval, then writes it to docs/TEST_PLAN.md. Never writes test code.
---

# Explore and plan

Turn what the live app does into an approved test plan. Every planned test case must trace back to something seen in the browser or stated in the docs.

## Inputs
- The flow or feature to explore. Ask if it wasn't given.

## Rules
- Do not create or edit anything under `app/` or `tests/`.
- Do not open `docs/SEEDED_BUGS.md`. It is the answer key, and the point is to find defects without it. Take expected behaviour from `docs/ARCHITECTURE.md`, the UI text, and stated assumptions.
- Record what the app *does* separately from what it *should* do. Where they differ, mark it as a suspected defect.

## Steps
1. **Read the context:** `CLAUDE.md`, `docs/ARCHITECTURE.md` (routes, testability contract), `docs/TEST_PLAN.md` if it exists (don't plan cases that are already covered), and `tests/test_data.py` (known users and catalog facts).
2. **Start the app:** run `docker compose up -d --build web` and wait until `docker compose ps --format '{{.Health}}' web` prints `healthy`.
3. **Open the browser:** call `mcp__playwright__browser_navigate` with `http://localhost:8000/`. If it fails with "Chromium distribution 'chrome' is not found", stop and ask the user to add `--browser chromium` to the Playwright MCP config. Don't install browsers yourself.
4. **Map the page** with `mcp__playwright__browser_snapshot`. List each control's role and accessible name, live regions (`alert`, `status`), tables and their names, and anything reachable only by `data-testid`. Note elements with no accessible name, because they affect locator choice.
5. **Exercise the flow** and take a snapshot after each step. Cover:
   - The happy path.
   - Every error path: empty, wrong, locked or forbidden. Record the message text, the HTTP status (shown in the tool output), and which field values are kept.
   - **Boundaries** for every numeric or length limit: just below, at, and just above.
   - **Invalid input through the UI and through the URL, separately.** If the browser blocks a UI submit (`min`, `type=number`, `required`), read the field's state with `mcp__playwright__browser_evaluate` (`el => el.validity`). Then send the same value by URL to reach the server-side check. These are two validation layers, and each needs its own test.
   - Empty and no-result states, plus values the UI can't produce (for example, a category missing from the dropdown).
   - Auth and session: access while logged out, logout, visiting the login page while logged in.
   - The console: note any errors other than expected 4xx responses.
   Use URL navigation as a shortcut only for steps where the UI itself isn't under test.
6. **Draft the plan in the chat** as one feature section, in the format of `docs/TEST_PLAN.md` (see its Conventions):
   - **Observations:** a table `Case | Seen in the browser`.
   - **Test cases:** a table `ID | Test | Via | Expected`. Each feature has its own ID prefix (`L-`, `F-`, …). A new feature gets a new prefix; an existing feature continues its numbering. **Via** is `UI` or `URL`. Use URL only when the UI can't produce the input or the URL behaviour is what's being tested.
   - **Why some tests use the URL:** one row per URL test.
   - **Expected failures:** suspected defects, i.e. how the app differs from expected, with steps to reproduce. Their tests will check the *correct* behaviour and are expected to fail.
   - **Decisions** made while planning.
   - **Changes to existing cases**, if re-exploring showed one is wrong or the app changed: list each ID with the proposed edit or *retire*. Never delete a row or reuse an ID.
   - **Files:** page objects to update, specs to create, constants for `tests/test_data.py`.
   - **Open questions** for the user.
7. **Stop and wait for approval.** After approval, write the plan to `docs/TEST_PLAN.md`:
   - **The file doesn't exist:** create it with the same layout as described below, starting from `# Test Plan`, the features table, `## How to run` and `## Conventions`.
   - **A new feature:** add a `## <Feature>` section just before `## Files`, with the `###` subsections Observations, Test cases (ending with `Retired IDs: none.`), Why some tests use the URL, Expected failures, Decisions. Write `None.` in an empty subsection rather than leaving it out. Add a row for it to the features table at the top.
   - **An existing feature:** update its section in place. Add new observation and case rows; apply only the approved changes to existing cases. A retired case keeps its row, marked *retired* with the reason, and is listed after `Retired IDs:`.
   - **Shared parts:** update the single `## Files` table and `## Conventions` in place. Never add a second copy.
   Then hand off to the `write-pom-tests` skill.
