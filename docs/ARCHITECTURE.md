# Architecture — Milestone 1

## Goals
- A small, realistic web app to test: login plus item search and filtering.
- A Playwright + Pytest suite using a strict Page Object Model.
- One command, through Docker Compose, that runs the whole stack.
- A deliberately seeded defect for later test milestones to find (see [SEEDED_BUGS.md](SEEDED_BUGS.md)).

## Folder structure

```
agentic-qa-portfolio/
├── CLAUDE.md                 # project rules for the AI agent
├── README.md                 # how to run
├── docker-compose.yml
├── docs/
│   ├── ARCHITECTURE.md       # this file
│   └── SEEDED_BUGS.md        # answer key for the intentional defect(s)
├── app/                      # app under test (FastAPI)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py               # app factory, session middleware, /health, /
│   ├── auth.py               # GET/POST /login, POST /logout, demo users
│   ├── items.py              # GET /items, filter logic
│   ├── data.py               # in-memory catalog (20 items, 4 categories)
│   ├── templating.py         # shared Jinja2 environment
│   ├── templates/            # base.html, login.html, items.html
│   └── static/style.css
└── tests/                    # test runner (Playwright Python)
    ├── Dockerfile
    ├── requirements.txt
    ├── pytest.ini
    ├── conftest.py           # base_url from $BASE_URL, auth fixtures
    ├── pages/                # POM: locators + actions, no assertions
    │   ├── base_page.py
    │   ├── login_page.py
    │   └── items_page.py
    └── e2e/                  # specs: use page objects + expect()
        └── test_smoke.py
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

## Conventions
- Page objects hold locators and actions. Assertions (`expect`) live only in specs.
- No XPath and no CSS chains.
- Never weaken an assertion to make a test pass. Report app defects instead.
