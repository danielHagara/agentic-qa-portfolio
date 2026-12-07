# Architecture

How the app, the test suite, CI and the AI-agent tooling fit together.
For how to run things, see the [README](../README.md).

## Goals
- A small, realistic web app to test: login plus item search and filtering.
- A Playwright + Pytest suite using a strict Page Object Model.
- One command, through Docker Compose, that runs the whole stack, locally and in CI.
- A deliberately seeded defect that the suite must keep catching (see [SEEDED_BUGS.md](SEEDED_BUGS.md)).
- An AI agent (Claude Code) that explores, writes, reviews and triages tests under written guardrails.

## Folder structure

```
agentic-qa-portfolio/
├── CLAUDE.md                 # guardrails the agent must follow
├── README.md
├── .mcp.json                 # Playwright MCP server for Claude Code (pinned)
├── docker-compose.yml        # web (app) + tests (runner, "test" profile)
├── .claude/skills/           # agent workflows, one folder per skill
│   ├── explore-and-plan/     # live exploration → docs/TEST_PLAN.md
│   ├── write-pom-tests/      # approved cases → page objects + specs
│   ├── qa-review/            # read-only audit of tests/
│   └── triage-failure/       # classify failures with evidence
├── .github/
│   ├── workflows/ci.yml      # regression gate + known-bug check on PRs
│   └── scripts/verify_known_bugs.py
├── docs/
│   ├── ARCHITECTURE.md       # this file
│   ├── TEST_PLAN.md          # living plan: observations, case IDs, decisions
│   └── SEEDED_BUGS.md        # answer key for the intentional defect(s)
├── app/                      # app under test (FastAPI)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py               # app factory, session middleware, /health, /
│   ├── auth.py               # GET/POST /login, POST /logout, demo users
│   ├── items.py              # GET /items, filter logic (BUG-001 lives here)
│   ├── data.py               # in-memory catalog (20 items, 4 categories)
│   ├── templating.py         # shared Jinja2 environment
│   ├── templates/            # base.html, login.html, items.html
│   └── static/style.css
└── tests/                    # test runner (Playwright Python)
    ├── Dockerfile            # official Playwright image, version-pinned
    ├── requirements.txt      # playwright== must match the image tag
    ├── pytest.ini            # markers, tracing/screenshot on failure, --strict-markers
    ├── conftest.py           # base_url from $BASE_URL, auth fixtures, known_bug hook
    ├── test_data.py          # credentials, catalog facts, bug IDs
    ├── pages/                # POM: locators + actions/readers, no assertions
    │   ├── base_page.py
    │   ├── login_page.py
    │   └── items_page.py
    └── e2e/                  # specs: use page objects + expect()
        ├── test_smoke.py
        ├── test_login.py         # L-01..L-09
        └── test_item_filters.py  # F-01..F-17
```

## Application design

| Route          | Purpose |
|----------------|---------|
| `GET /`        | Redirects to `/items` when logged in, otherwise to `/login` |
| `GET /login`   | Login form |
| `POST /login`  | Checks the credentials. Errors: 400 missing fields, 401 wrong credentials, 403 locked account |
| `POST /logout` | Clears the session and redirects to `/login` |
| `GET /items`   | Item table with filters. Needs login. Filters: `q`, `category`, `min_price`, `max_price` |
| `GET /health`  | Liveness check used by the Docker healthcheck |

- **Server-rendered HTML (Jinja2).** No JavaScript framework, so the markup stays semantic and accessible.
- **Sessions:** Starlette `SessionMiddleware` (a signed cookie). The secret comes from `SESSION_SECRET`.
- **Data:** an in-memory list with no database. Every run starts from the same state, so tests are deterministic.
- **Filters use GET query params**, so a test can open a filtered view directly from a URL.

### Testability contract (locator priority: role > label > test id)
- Every form control has a `<label for>`, so tests use `get_by_label`.
- Buttons and links have clear accessible names, so tests use `get_by_role`.
- Errors render in `role="alert"`. The empty result renders in `role="status"`.
- The results table has `aria-label="Items"`. Data rows are found by role (rows that contain `cell`s).
- `data-testid` is used only where no role or label fits: `result-count`.

## Docker setup

| Service | Image | Role |
|---------|-------|------|
| `web`   | `python:3.12-slim` + uvicorn | Serves the app on port 8000 and has a `/health` healthcheck |
| `tests` | `mcr.microsoft.com/playwright/python:v1.65.3-noble` | Runs pytest against `http://web:8000` |

- `tests` waits for `web` with `depends_on: condition: service_healthy`, so there are no start-up races.
- `tests` is in the `test` profile, so `docker compose up` starts only the app.
- `./tests` is bind-mounted into the container, so test edits need no image rebuild.
- `tests` runs as the host UID/GID, so files in `tests/test-results/` are not owned by root.
- **Version pinning:** the Playwright image tag and `playwright==` in `tests/requirements.txt` must match, or the browser binaries won't line up with the library.

## CI and known defects

`.github/workflows/ci.yml` runs on pull requests and pushes to `main`, using the
same Compose services as a laptop:

1. **Regression gate:** `pytest -m "not known_bug"`. Must pass; this is what makes the PR green or red.
2. **Known-bug check:** `pytest -m known_bug`, then `verify_known_bugs.py` reads the JUnit XML.
   Each marked test must **fail with a message that names its bug ID**.
   - Passes → CI fails: the bug looks fixed, so the marker and `SEEDED_BUGS.md` must be updated.
   - Fails for another reason (timeout, setup error) → CI fails: the test no longer proves anything.

How the ID reaches the report: `conftest.py` copies each `known_bug("BUG-NNN")`
argument into the test's JUnit `<property>`, and the specs pass the same ID in
their `expect(..., BUG_001)` messages. The marker never touches an assertion; it
only decides which step runs the test. This is stricter than `xfail(strict=True)`,
which would also accept a failure for the wrong reason.

Artifacts: traces and screenshots of gate failures (only when the gate fails),
the known-bug traces (always, as evidence), and both JUnit reports. A summary
table is written to the run page.

## Agent tooling

| Piece | Role |
|---|---|
| `CLAUDE.md` | Rules loaded into every Claude Code session: stack, POM layout, locator priority, assertion integrity, Docker-only verification, approval before architectural changes |
| `.mcp.json` | Starts `@playwright/mcp` (headless Chromium) so the agent can drive the real app and read accessibility snapshots |
| `.claude/skills/` | Four workflows with hard limits; see the README for the pipeline |

The skills share the repo's documents as their contract: `explore-and-plan`
writes `docs/TEST_PLAN.md`, `write-pom-tests` implements only approved case IDs
from it, `qa-review` audits against the rules above, and `triage-failure` checks
failures against `docs/SEEDED_BUGS.md`. `explore-and-plan` is the only skill
barred from that file, so it has to find defects without the answer key. The
others read it to classify failures (`triage-failure`), to decide whether a
case gets a `known_bug` marker (`write-pom-tests`), and to check that every
marker has an entry (`qa-review`).

## Conventions
- Page objects hold locators and actions. Assertions (`expect`) live only in specs.
- No XPath and no CSS chains.
- Never weaken an assertion to make a test pass. Report app defects instead.
- Documented defects get `known_bug("BUG-NNN")`, never `xfail` or `skip`.
