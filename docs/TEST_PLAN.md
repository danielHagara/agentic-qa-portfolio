# Test Plan

A living plan for the whole suite, organised by feature. Each feature's cases
come from exploring the live app (`docker compose up -d web`) with the
Playwright MCP browser, using accessibility snapshots. Each case was seen in the
browser first. The specs then check the **specified** behaviour, which is not
always what the app currently does (see [SEEDED_BUGS.md](SEEDED_BUGS.md)).

| Feature | IDs | Spec | Marker | Added in |
|---|---|---|---|---|
| [Login](#login) | `L-` | `tests/e2e/test_login.py` | `login` | Milestone 2 |
| [Item filters](#item-filters) | `F-` | `tests/e2e/test_item_filters.py` | `filters` | Milestone 2 |

## How to run
```bash
docker compose run --rm tests                      # whole suite
docker compose run --rm tests pytest -m filters    # one feature, by marker
docker compose run --rm tests pytest -m "not known_bug"   # CI's regression gate
```

## Conventions
- **Via** column: **UI** means the test fills inputs and clicks buttons the
  way a user does (`filter()`, `login()`). **URL** means the test opens a URL
  directly. It's used only for input the UI can't produce, or when the URL
  behaviour itself is what's being tested. Every test starts by opening a page
  (`/login` via the fixture). The column describes the step under test.
- **Case IDs** use one prefix per feature and are never reused. A case that is
  removed stays in its feature's table, marked *retired*, so an ID in a test
  comment (`# F-11`) always points to the right row. Changing or retiring a
  case needs approval.
- **Expected failures** check the correct behaviour. They are not marked
  `xfail` and must not be weakened. Each failure message names the defect.
  Once the defect is in `docs/SEEDED_BUGS.md`, the failing case gets
  `known_bug("BUG-NNN")`. CI runs those cases separately and fails if one
  passes or fails without naming its ID (see the README's CI section).
- **Test data:** constants live in `tests/test_data.py`, not in `conftest.py`.
- **Console:** across all flows, the only console errors seen are the expected
  4xx responses and a harmless `/favicon.ico` 404.

## Login

### Observations (`/login`)
| Case | Seen in the browser |
|---|---|
| `/` while logged out | Redirects to `/login` |
| Empty submit | **400**, alert "Username and password are required." |
| `standard_user` + wrong password | **401**, alert "Invalid username or password."; username kept, password cleared |
| `locked_user` + correct password | **403**, alert "This account is locked." |
| `standard_user` / `secret123` | Goes to `/items`. The "Account" navigation shows "Signed in as standard_user" and a **Log out** button |
| Log out, then open `/items?category=Books` | Redirects to `/login` (the session is cleared) |

### Test cases
| ID | Test | Via | Expected |
|---|---|---|---|
| L-01 | Standard user logs in | UI | Goes to `/items`; Account nav shows "Signed in as standard_user" |
| L-02 | Wrong password | UI | **401**; alert text; username kept; password empty |
| L-03 | Unknown user | UI | **401**; *same* message as L-02 (doesn't reveal which usernames exist) |
| L-04 | Locked account | UI | **403**; "This account is locked." |
| L-05..07 | Missing fields (both / username only / password only) | UI | **400**; "Username and password are required." |
| L-08 | Logout ends the session | UI, then URL | Clicks **Log out** → `/login`; opening `/items` again redirects to `/login` |
| L-09 | Logged-in user opens `/login` | URL | Redirects to `/items` |

Retired IDs: none.

### Why some tests use the URL
| Test | Why the UI can't do it |
|---|---|
| L-08 (second step), L-09, smoke redirect test | The redirect on opening a URL directly is what's being tested |

### Expected failures
None.

### Decisions
- The login error tests check HTTP status codes. The status is read from the
  `POST /login` response, captured with `page.expect_response`.

## Item filters

### Observations (`/items`, 20 items unfiltered)
| Case | Seen in the browser |
|---|---|
| Max = 49.99 / **50** / 50.01 | 11 / **11** / 12 items. **BUG-001: at 50, *Learning Docker* ($50.00) is missing** |
| Min = 50 | 9 items, *Learning Docker* included (min is inclusive) |
| Min = Max = 50 | **0 items**, "No items found". BUG-001 again |
| Search `"  TESTER "` + category Books | "1 item found" (singular): *The Pragmatic Tester*. Ignores case and surrounding spaces; values stay filled in |
| Min = −5 **typed in the form** | Form **not submitted**. Browser tooltip "Value must be greater than or equal to 0." (`min="0"`, `validity.rangeUnderflow`); URL stays `/items`; no `role="alert"` |
| Min = −5, or Max = `abc` (**by URL**) | Server alert "Prices must be non-negative numbers.", 0 items, no "No items found" status |
| Min 100 > Max 20 | Empty list with no validation message (UX gap, not a documented defect) |
| No-match search | "0 items found", `status` "No items found" |
| `?category=Toys` (unknown) | Falls back to "All categories", 20 items, no alert |
| Clear filters | Back to `/items`, 20 items |

Accessibility notes: data rows have no accessible name. Rows are found by
filtering the `Items` table for rows that contain `cell`s.

### Test cases
| ID | Test | Via | Expected |
|---|---|---|---|
| F-01 | Search ignores case and surrounding spaces (`"  TESTER "`) | UI | 1 item: *The Pragmatic Tester* |
| F-02 | Category Books | UI | 4 items, all Books |
| F-03 | Search `o` + category Electronics | UI | 4 items; the values stay in the form |
| F-04 | Clear filters | UI | Back to `/items`, 20 items, category reset |
| F-05 | No match | UI | "0 items found" + status "No items found", no table |
| F-06..07 | Invalid price (`min=-5`, `max=abc`), **server-side check** | URL | Server alert shown, 0 items, no empty-state status |
| F-08 | Min > max | UI | 0 items, empty state |
| F-09 | Unknown category `Toys` | URL | Falls back to all, 20 items |
| F-10..12 | **Max price** 49.99 / **50** / 50.01 | UI | 11 / **12** / 12 items; *Learning Docker* hidden / **shown** / shown; every price ≤ max |
| F-13..15 | **Min price** 49.99 / 50 / 50.01 | UI | 9 / 9 / 8 items; *Learning Docker* shown / shown / hidden; every price ≥ min |
| F-16 | **Min = Max = 50** | UI | Exactly `["Learning Docker"]` |
| F-17 | Negative min price, **browser-side check** | UI | Browser blocks the submit (validation on, form invalid: `!form.noValidate && !form.checkValidity()`); URL stays `/items`; no server alert; 20 items |

Retired IDs: none.

### Why some tests use the URL
| Test | Why the UI can't do it |
|---|---|
| F-06 `min_price=-5` | `min="0"` makes the browser refuse to submit (see F-17), so the server check can only be reached by URL |
| F-07 `max_price=abc` | A number input won't accept letters |
| F-09 `category=Toys` | The dropdown has no such option |

### Negative prices: two validation layers
| Layer | Triggered by | What the user sees | Test |
|---|---|---|---|
| Browser (HTML `min="0"`) | Typing −5 in the form | Native tooltip "Value must be greater than or equal to 0." (wording depends on the browser and language); nothing is submitted | **F-17** checks that the browser blocks the submit (`novalidate` absent, `checkValidity()` false), not the tooltip text |
| Server (`_parse_price`) | A hand-edited URL or a direct request | `role="alert"` "Prices must be non-negative numbers." | **F-06** |

Both layers are needed. The browser check gives users quick feedback. The
server check protects the app when the form is skipped. If someone deleted
`min="0"` from the template, or added `novalidate` to the form, F-17 would fail.
F-17 checks the blocking condition first, because the URL, alert and count
checks look the same before a submit as after a blocked one.

### Expected failures
**F-11** (max = 50) and **F-16** (min = max = 50) **fail against the current
app** because of BUG-001. Their assertions describe the correct, inclusive
behaviour. Each failure message points to `docs/SEEDED_BUGS.md`. Both cases
(F-11 is the `at-boundary` param of `test_max_price_is_inclusive`) carry
`known_bug("BUG-001")`.

### Decisions
- The unknown-category fallback was checked in the browser before its test
  (F-09) was added.

## Files
One table for the whole suite. Update rows in place when a feature adds to a file.

| File | Contains |
|---|---|
| `tests/test_data.py` | Credentials (`STANDARD_USER`, `LOCKED_USER`, …), catalog facts used by the specs, bug IDs and messages (`BUG_001_ID`, `BUG_001`) |
| `tests/conftest.py` | Fixtures: `base_url`, `login_page`, `items_page` (imports `STANDARD_USER` from `test_data`). Hook that records each `known_bug` ID in the JUnit report |
| `tests/pages/base_page.py` | `BasePage`: `path`, `open()`, `url_pattern()` (derived from each page's `path`, for `to_have_url` checks) |
| `tests/pages/login_page.py` | Login form locators, `login()`, `login_and_capture_response()` (wraps `page.expect_response`; no assertions) |
| `tests/pages/items_page.py` | Filter form and results locators (incl. `account_nav`, `filter_form`), `filter()`, `open_with_filters()`, `is_submit_blocked_by_browser()`, `result_row()`, `result_names()`, `result_prices()`, `result_categories()`, `logout()` |
| `tests/e2e/test_smoke.py` | Smoke checks (marker `smoke`) |
| `tests/e2e/test_login.py` | L-01..L-09 |
| `tests/e2e/test_item_filters.py` | F-01..F-17 |
| `tests/pytest.ini` | Markers: `smoke`, `login`, `filters`, `known_bug(bug_id)`; `--strict-markers` |
| `.github/scripts/verify_known_bugs.py` | CI check: every `known_bug` test failed with its bug ID in the message |
| `.gitignore` | Ignores `.playwright-mcp/` (MCP snapshot/log output) |
