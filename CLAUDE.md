# Agentic QA Portfolio Rules
- Stack: Python 3.12, Pytest, Playwright (`pytest-playwright`), FastAPI, Docker & Docker Compose.
- Architecture: Strict Page Object Model (POM) under `tests/pages/`, test specs under `tests/e2e/`, sample target app under `app/`.
- Locator Priority: `get_by_role` > `get_by_label` > `get_by_test_id`. Never use XPath or brittle CSS chains.
- Integrity Rule: Never weaken, remove, or bypass an assertion to make a failing test pass. Flag real app defects instead.
- Known-bug exception (approved, Milestone 4): a test that fails because of a defect documented in `docs/SEEDED_BUGS.md` may carry `@pytest.mark.known_bug("BUG-NNN")` on the failing case only. It leaves CI's regression gate (`-m "not known_bug"`) but is not bypassed: CI runs it separately and `.github/scripts/verify_known_bugs.py` fails the build unless it fails with that ID in its assertion message. Its assertions stay unchanged. This is the only approved way to keep a failing test out of the gate; never `xfail` or `skip` instead.
- Verification: Always verify changes by building and running tests via `docker compose`.
- Teaching Mode: Before editing or creating files, briefly explain the plan and wait for my approval on architectural decisions.
