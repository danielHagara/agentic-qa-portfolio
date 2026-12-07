---
name: qa-review
description: "Audit the test suite under tests/ for Page Object Model separation, locator compliance, test isolation, and flaky checks that don't auto-wait, plus assertion integrity and magic numbers. Use when asked to review, audit or check test quality, before committing test changes, or after write-pom-tests. Read-only: reports findings with file:line and doesn't edit files."
---

# QA review

A read-only audit. Report each finding with `file:line`, and change nothing until the user approves fixes.

## Scope
`tests/pages/`, `tests/e2e/`, `tests/conftest.py`, `tests/test_data.py`, `tests/pytest.ini`. Review the whole suite, or only the test files changed on this branch (`git diff --name-only main...HEAD -- tests/`) if the user asks for that.

The searches below find candidates. Read each match in context, because a match isn't automatically a violation.

## 1. POM separation
- No assertions in page objects: `grep -nE 'expect\(|assert ' tests/pages/`.
- No locators in specs, since they belong in page objects: `grep -nE '\.(get_by_[a-z_]+|locator)\(' tests/e2e/`.
- Page object methods are actions or readers. Flag any that decide pass or fail, such as returning "ok" or comparing with expected values.
- Expected values and test data live in specs or `tests/test_data.py`, not in page objects.

## 2. Locator compliance
- Banned patterns: `grep -nE "xpath=|['\"]//|css=|>>|nth-child|:has\(" tests/`, plus any `.locator(` given a CSS selector.
- Priority is `get_by_role`, then `get_by_label`, then `get_by_test_id`. For each `get_by_test_id`, `get_by_text`, `get_by_placeholder` or `get_by_title`, check the template in `app/templates/`. Flag it if a role or label would work.
- Flag names that could match several elements and lack `exact=True`.

## 3. Test isolation
- Fixture scopes: `grep -nE 'scope="(session|package|module|class)"' tests/`. Only immutable values like `base_url` may be shared. A shared `page`, browser context or logged-in state is a finding.
- Module-level state that can change: lists, dicts or sets that tests modify, and any `global`.
- Specs importing other spec modules: `grep -nE '^from (e2e|test_[a-z_]+) import' tests/e2e/`, ignoring `test_data`.
- Dependence on test order: confirm a suspected case by running that test alone with `docker compose run --rm tests pytest -k "<name>"`.
- Tests that change server state without restoring it.

## 4. Flaky, non-auto-waiting checks
- Non-retrying reads used in assertions: `grep -nE '\.(all|inner_text|text_content|input_value|get_attribute|is_visible|is_hidden|is_enabled|is_checked|count|evaluate)\(' tests/`. Each is fine only if an earlier retrying `expect` in the same test guarantees the page is already in its new state. Otherwise, propose the `expect(...)` equivalent (`to_have_text`, `to_have_count`, `to_be_visible`, …) or a wait step.
- Then find where specs call those readers (`grep -nE '<reader names>\(' tests/e2e/`) and check each call site.
- `assert locator.is_visible()` and similar: always replace with `expect(locator).to_be_visible()`.
- Fixed waits: `grep -nE 'time\.sleep|wait_for_timeout' tests/`.
- Checks that can pass too early. Example: `to_have_url` for the current URL right after a click, used as the *only* proof that nothing happened.

## 5. Assertion integrity and test data
- `grep -nE 'xfail|pytest\.skip|mark\.skip|assert True|except .*:\s*pass|# *expect\(' tests/`.
- Every `known_bug("BUG-NNN")` marker (`grep -n 'known_bug' tests/`): the ID has an entry in `docs/SEEDED_BUGS.md`, the marker is on the failing case only (not a whole parametrized test whose other cases pass), and each `expect` in the test passes a message that names the ID.
- Literal numbers, prices, counts and repeated UI strings in specs that belong in `tests/test_data.py` or a named constant.

## Report
Give one table, sorted by severity:

| Severity | File:line | Check | Finding | Suggested fix |
|---|---|---|---|---|

- **Blocker:** a banned locator, an assertion in a page object, a weakened or skipped assertion.
- **Major:** shared mutable state, an unsynced non-retrying read, a fixed wait.
- **Minor:** a locator that could use a higher-priority method, a magic number, naming.

End with a one-line verdict and ask which findings to fix. Don't edit files.
