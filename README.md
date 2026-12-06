# Agentic QA Portfolio

A small FastAPI web app (`app/`) and a Playwright + Pytest test suite (`tests/`)
that runs against it, both in Docker.

## Quick start

```bash
# Start the app on http://localhost:8000
docker compose up --build web

# Run the test suite (starts web if needed and waits until it is healthy)
docker compose run --rm --build tests

# CI-style: build, run everything, exit with the tests' status code
docker compose --profile test up --build --abort-on-container-exit --exit-code-from tests
```

Pass pytest arguments after the service name, for example
`docker compose run --rm tests pytest -m smoke -v`.

Traces and screenshots from failed tests go to `tests/test-results/`.
Open a trace with `npx playwright show-trace <trace.zip>` or at https://trace.playwright.dev.

## Demo accounts

| Username        | Password    | Behaviour       |
|-----------------|-------------|-----------------|
| `standard_user` | `secret123` | Can log in      |
| `locked_user`   | `secret123` | Account locked  |

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the design.
