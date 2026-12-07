# Agentic QA Portfolio

[![CI](https://github.com/danielHagara/agentic-qa-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/danielHagara/agentic-qa-portfolio/actions/workflows/ci.yml)

A Playwright + Pytest end-to-end suite for a small FastAPI app, built with an AI
agent (Claude Code) that works under written QA guardrails. Everything runs in
Docker, locally and in CI. The app has a deliberately seeded defect, and the
pipeline proves on every PR that the suite still catches it.

## What this demonstrates

- **Test architecture:** strict Page Object Model; accessible locators only
  (`get_by_role` > `get_by_label` > `get_by_test_id`, no XPath or CSS chains);
  retrying `expect()` assertions; no fixed waits.
- **Test design:** cases planned from live exploration; boundary-value analysis
  (just below, at, just above); UI and server-side validation tested as separate
  layers; isolated tests with a fresh browser context each time.
- **Defect handling:** known bugs stay failing with honest assertions. CI checks
  that they fail *for the documented reason*, and flags the day they start passing.
- **Reproducible infrastructure:** Docker Compose with healthchecks and pinned
  versions; GitHub Actions uploads Playwright traces and screenshots on failure.
- **Agentic QA with guardrails:** Claude Code drives a real browser through the
  Playwright MCP and follows four repo-defined skills. A `CLAUDE.md` it can't
  ignore forbids weakening assertions to get a green build.

## Architecture

```mermaid
flowchart LR
    subgraph Agent["Claude Code (developer machine)"]
        R["CLAUDE.md<br/>guardrails"]
        S[".claude/skills/<br/>4 QA workflows"]
        M["Playwright MCP<br/>(.mcp.json)"]
    end
    subgraph Compose["Docker Compose"]
        W["web<br/>FastAPI app :8000"]
        T["tests<br/>pytest + Playwright<br/>(Page Object Model)"]
    end
    S -- explore live app --> M -- accessibility snapshots --> W
    S -- plan, write, review, triage --> T
    T -- e2e over HTTP --> W
    CI["GitHub Actions<br/>gate + known-bug check"] -- runs --> Compose
```

| Path | What's there |
|---|---|
| `app/` | App under test: FastAPI + Jinja2, server-rendered, in-memory data, signed-cookie sessions |
| `tests/pages/` | Page objects: locators, actions and readers. No assertions |
| `tests/e2e/` | Specs: smoke, login (L-01..L-09), item filters (F-01..F-17) |
| `tests/test_data.py` | Credentials, catalog facts and bug IDs. No magic numbers in specs |
| `docs/TEST_PLAN.md` | Living test plan: what was seen in the browser → case IDs → specs |
| `docs/SEEDED_BUGS.md` | Answer key for the intentional defect(s) |
| `docs/ARCHITECTURE.md` | Routes, testability contract, Docker and CI design |
| `.github/workflows/ci.yml` | CI pipeline |
| `.claude/skills/`, `CLAUDE.md`, `.mcp.json` | Agent configuration |

## Quick start

Requires Docker with Compose v2.

```bash
# Run the whole suite. Builds images and waits for the app's healthcheck.
docker compose run --rm --build tests

# The same two steps CI runs
docker compose run --rm tests pytest -m "not known_bug"   # regression gate: must pass
docker compose run --rm tests pytest -m known_bug         # documented bugs: must fail

# One feature, or one test
docker compose run --rm tests pytest -m filters -v
docker compose run --rm tests pytest -k "max_price" -v

# Just the app, at http://localhost:8000
docker compose up --build web
```

Demo accounts: `standard_user` / `secret123` (can log in) and `locked_user` /
`secret123` (account locked).

Traces and screenshots of failed tests go to `tests/test-results/`. Open a trace
with `npx playwright show-trace <trace.zip>` or at https://trace.playwright.dev.

The full suite currently reports **26 passed, 2 failed**. Both failures are
BUG-001 (see below), and that is the expected result.

## CI and the known-bug strategy

BUG-001: the max-price filter is exclusive (`price < max`) when it should be
inclusive. Two boundary tests catch it. Most suites would mark these `xfail` or
let CI stay red. This one does neither:

1. The failing cases carry `@pytest.mark.known_bug("BUG-001")`. Their assertions
   are unchanged and still describe the correct behaviour.
2. **Regression gate:** `pytest -m "not known_bug"`. Any failure here fails the PR.
3. **Known-bug check:** `pytest -m known_bug`. Then
   [`verify_known_bugs.py`](.github/scripts/verify_known_bugs.py) reads the
   JUnit XML and fails CI if a known-bug test:
   - **passes**: the bug looks fixed, so remove the marker and update the docs;
   - **fails without naming its bug ID**: it broke for another reason (a timeout,
     a login error) and no longer proves anything;
   - errors, is skipped, or doesn't run at all.

That last group is where it beats `xfail(strict=True)`, which accepts *any*
failure. The bug ID gets into the report through a small `conftest.py` hook. The
assertion messages name the ID (`expect(locator, BUG_001)`).

Each run uploads:

| Artifact | When |
|---|---|
| `playwright-gate-failures` (traces, screenshots) | Only when the gate fails |
| `known-bug-evidence` (BUG-001 traces, screenshots) | Always |
| `junit-reports` | Always |

A summary table (gate counts, then each known bug as caught / fixed? / wrong
reason) is written to the Actions run page.

## Working with the AI agent

### Guardrails: `CLAUDE.md`

Claude Code loads [`CLAUDE.md`](CLAUDE.md) into every session. Each rule is there
to stop a specific way agents tend to go wrong:

| Rule | What it prevents |
|---|---|
| Strict POM: `tests/pages/` vs `tests/e2e/` | Locators spread through specs, and assertions hidden in page objects |
| Locator priority role > label > test id; never XPath or CSS chains | Brittle selectors. Also pushes the app towards accessible markup |
| **Never weaken, remove or bypass an assertion; flag app defects** | The main risk with an agent: "fixing" a red test by changing what it expects |
| Verify through `docker compose` | "Works on my machine" claims. Verification runs where CI runs |
| Explain the plan and wait for approval on architecture | Unreviewed structural changes |

### Playwright MCP

[`.mcp.json`](.mcp.json) registers the
[Playwright MCP server](https://github.com/microsoft/playwright-mcp)
(`@playwright/mcp`, pinned, headless Chromium) for this project. Claude Code
picks it up on first launch in the repo and asks you to approve it. You need
Node.js for `npx`. Then:

```bash
docker compose up -d --build web   # the agent explores http://localhost:8000
claude                             # check with /mcp: "playwright" should show as connected
```

The agent reads the page through **accessibility snapshots** (roles and
accessible names) rather than screenshots. That makes the step from exploration
to `get_by_role` locators direct: what the agent observed is what the test uses.
Snapshot and console output goes to `.playwright-mcp/` (gitignored).

### The four QA skills

[`.claude/skills/`](.claude/skills/) defines four workflows. Ask for one in plain
language, or type it as a slash command (`/explore-and-plan`). Together they form
a pipeline, and each step stops for human approval:

```mermaid
flowchart LR
    A[explore-and-plan] -->|approved plan| B[write-pom-tests]
    B --> C[qa-review]
    B -->|unexpected failures| D[triage-failure]
    D -->|test defect| B
```

| Skill | Does | Hard limits |
|---|---|---|
| **explore-and-plan** | Drives the live app through the Playwright MCP: happy paths, error paths, boundaries, UI vs URL validation, auth. Drafts cases into `docs/TEST_PLAN.md` | Never writes test code. **Not allowed to open `SEEDED_BUGS.md`**, so it has to find defects without the answer key |
| **write-pom-tests** | Implements approved case IDs as page objects + specs, then runs them in Docker and matches failures against the plan's expected failures | Approved IDs only. No `xfail`, `skip`, looser matchers or longer timeouts |
| **qa-review** | Audits `tests/`: POM separation, locator compliance, isolation, non-retrying reads, assertion integrity, magic numbers, `known_bug` hygiene. Reports findings with `file:line` and a severity | Read-only. Fixes only after approval |
| **triage-failure** | Runs the suite, reproduces each failure in the browser, and classifies it: known seeded bug / new app defect / test defect / flaky / environment, with evidence | Never edits `app/`, never weakens an assertion. Proposes, doesn't apply |

## Test design highlights

- **Testability contract:** every input has a `<label for>`, errors use
  `role="alert"`, the empty state uses `role="status"`, and the results table is
  named. `data-testid` is used only for `result-count`, where no role fits.
- **Two validation layers:** a negative price is blocked by the browser (`min="0"`,
  checked with the form's `checkValidity()`). The same value sent by URL reaches the
  server-side check. Each layer has its own test.
- **Deterministic data:** an in-memory catalog with derived counts
  (`ITEMS_BELOW_BOUNDARY + 1`), so every run starts from the same state.
- **No early passes:** non-retrying readers (`result_prices()`) are called only
  after a retrying `expect` has confirmed the page reached its new state.

See [`docs/TEST_PLAN.md`](docs/TEST_PLAN.md) for every case and why it exists,
and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the design.
