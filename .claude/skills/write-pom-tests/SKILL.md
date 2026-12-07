---
name: write-pom-tests
description: Implement Page Objects and pytest-playwright specs for approved test cases in docs/TEST_PLAN.md, following this repo's strict POM and locator rules, then verify in Docker. Use when asked to implement, write or add tests for planned cases (e.g. "implement F-18..F-20", "write the tests from the plan"). Requires an approved plan; if there is none, use explore-and-plan first.
---

# Write POM tests

## Inputs
- The approved case IDs to implement. If they aren't in `docs/TEST_PLAN.md` or haven't been approved, stop and ask.

## Before writing
1. Read `CLAUDE.md`, the plan section, `tests/conftest.py`, `tests/test_data.py`, `tests/pytest.ini`, the page objects in `tests/pages/`, and the existing specs for the same area.
2. Read the relevant templates in `app/templates/` to confirm roles, labels and test ids. Don't edit `app/`.
3. Give a short file-by-file outline: new locators and methods, new constants, new tests by case ID, fixtures, markers. Wait for approval if the outline adds a new file, fixture or module, or changes an existing public method.

## Page objects (`tests/pages/`)
- One class per page. It subclasses `BasePage` and sets `path`.
- Locators are attributes set in `__init__`. Use `get_by_role` first, then `get_by_label`, then `get_by_test_id`. Never use XPath, CSS chains or `nth-child`. Add `exact=True` when a name could match more than one element.
- Methods are **actions** (fill, click, open) or **readers** that return data (`-> list[str]`, `-> bool`, `-> Response`). No `expect` and no `assert` in page objects.
- Readers built on `.all()`, `inner_text()` or `evaluate()` don't retry. Say so in a docstring or comment.
- Use URL helpers like `open_with_filters()` only for input the UI can't produce.
- To check an HTTP status, add an action that wraps `page.expect_response(...)` and returns the `Response`.

## Specs (`tests/e2e/`)
- One file per area, `test_<area>.py`, with `pytestmark = pytest.mark.<area>`. Register new markers in `tests/pytest.ini`.
- Get pages through fixtures (`login_page`, `items_page`). Put new shared fixtures in `tests/conftest.py`. Never import from `conftest.py` or from another spec module.
- Put the case ID as a comment at the end of the `def` line, e.g. `# F-18`. Give parametrized cases readable `id=`s.
- Assert with `expect(...)`, which retries. Before calling a non-retrying reader, wait on a retrying `expect` that can only pass once the page has reached its new state (for example, the result count text). A plain `assert` is fine for values already captured, such as a `Response.status` or a reader's output after that wait.
- No magic numbers and no repeated strings:
  - Catalog facts and credentials go in `tests/test_data.py`. Derive counts (`ITEMS_BELOW_BOUNDARY + 1`) instead of writing literals.
  - UI messages become module-level constants in the spec.
  - Status codes use `http.HTTPStatus`.
- Test each boundary just below, at, and just above, in one parametrized test.
- **Known or suspected defects:** assert the correct behaviour and pass a message that names the defect (`expect(locator, BUG_001)`), then let the test fail. Never use `xfail` or `skip`, looser matchers, longer timeouts, or changed expected values to make it pass.
- **Documented defects** (an entry in `docs/SEEDED_BUGS.md`): also add `@pytest.mark.known_bug(BUG_00N_ID)`, on the failing `pytest.param` only (`marks=`), with the ID constant from `tests/test_data.py`. The marker only moves the test from CI's gate to its known-bug check, which requires the failure message to name that ID. A suspected defect that isn't documented yet gets no marker, so it fails the gate until it is triaged.

## Verify
1. Run the full suite: `docker compose run --rm tests`.
2. Compare the failures with the plan's expected-failures list. They must match exactly, with the expected messages.
3. For any other failure, use the `triage-failure` skill before changing anything.
4. Update `docs/TEST_PLAN.md`: the Files table and any changed IDs.
5. Report the files changed, the pass/fail counts, and the expected failures with their messages. Don't commit unless asked.
