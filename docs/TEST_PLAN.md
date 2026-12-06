# Test Plan — Milestone 2 (Login & Item Filters)

This plan is based on exploring the live app (`docker compose up -d web`) with
the Playwright MCP browser, using accessibility snapshots. Each case below was
seen in the browser first. The specs then check the **specified** behaviour,
which is not always what the app currently does
(see [SEEDED_BUGS.md](SEEDED_BUGS.md)).

## 1. What we saw in the live app

### Login (`/login`)
| Case | Seen in the browser |
|---|---|
| `/` while logged out | Redirects to `/login` |
| Empty submit | **400**, alert "Username and password are required." |
| `standard_user` + wrong password | **401**, alert "Invalid username or password."; username kept, password cleared |
| `locked_user` + correct password | **403**, alert "This account is locked." |
| `standard_user` / `secret123` | Goes to `/items`. The "Account" navigation shows "Signed in as standard_user" and a **Log out** button |
| Log out, then open `/items?category=Books` | Redirects to `/login` (the session is cleared) |

### Item filters (`/items`, 20 items unfiltered)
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
filtering the `Items` table for rows that contain `cell`s. The only console
errors are the expected 4xx responses and a harmless `/favicon.ico` 404.

## 2. Test cases

**Via** column: **UI** means the test fills inputs and clicks buttons the way a
user does (`filter()`, `login()`). **URL** means the test opens a URL
directly. It's used only for input the UI can't produce, or when the URL
behaviour itself is what's being tested. Every test starts by opening a page
(`/login` via the fixture). The column describes the step under test.

### `tests/e2e/test_login.py` (marker `login`)
| ID | Test | Via | Expected |
|---|---|---|---|
| L-01 | Standard user logs in | UI | Goes to `/items`; Account nav shows "Signed in as standard_user" |
| L-02 | Wrong password | UI | **401**; alert text; username kept; password empty |
| L-03 | Unknown user | UI | **401**; *same* message as L-02 (doesn't reveal which usernames exist) |
| L-04 | Locked account | UI | **403**; "This account is locked." |
| L-05..07 | Missing fields (both / username only / password only) | UI | **400**; "Username and password are required." |
| L-08 | Logout ends the session | UI, then URL | Clicks **Log out** → `/login`; opening `/items` again redirects to `/login` |
| L-09 | Logged-in user opens `/login` | URL | Redirects to `/items` |

The HTTP status is read from the `POST /login` response, captured with
`page.expect_response`.

### `tests/e2e/test_item_filters.py` (marker `filters`)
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
| F-17 | Negative min price, **browser-side check** | UI | Input invalid (`rangeUnderflow`); form not submitted (URL stays `/items`); no server alert; 20 items |

### Why some tests use the URL
| Test | Why the UI can't do it |
|---|---|
| F-06 `min_price=-5` | `min="0"` makes the browser refuse to submit (see F-17), so the server check can only be reached by URL |
| F-07 `max_price=abc` | A number input won't accept letters |
| F-09 `category=Toys` | The dropdown has no such option |
| L-08 (second step), L-09, smoke redirect test | The redirect on opening a URL directly is what's being tested |

### Negative prices: two validation layers
| Layer | Triggered by | What the user sees | Test |
|---|---|---|---|
| Browser (HTML `min="0"`) | Typing −5 in the form | Native tooltip "Value must be greater than or equal to 0." (wording depends on the browser and language); nothing is submitted | **F-17** checks `validity.rangeUnderflow`, not the tooltip text |
| Server (`_parse_price`) | A hand-edited URL or a direct request | `role="alert"` "Prices must be non-negative numbers." | **F-06** |

Both layers are needed. The browser check gives users quick feedback. The
server check protects the app when the form is skipped. If someone deleted
`min="0"` from the template, F-17 would fail.

### Expected failures (honest)
**F-11** (max = 50) and **F-16** (min = max = 50) **fail against the current
app** because of BUG-001. Their assertions describe the correct, inclusive
behaviour. They are not marked `xfail` and must not be weakened. Each
failure message points to `docs/SEEDED_BUGS.md`.

## 3. Files
| File | Change |
|---|---|
| `tests/test_data.py` | **New.** Credentials (`STANDARD_USER`, `LOCKED_USER`, …) and catalog facts used by the specs |
| `tests/conftest.py` | Imports `STANDARD_USER` from `test_data` |
| `tests/pages/items_page.py` | Adds `account_nav`, `open_with_filters()`, `is_field_range_underflow()`, `result_row()`, `result_prices()`, `result_categories()` |
| `tests/pages/login_page.py` | Adds `login_and_capture_response()` (wraps `page.expect_response`; no assertions) |
| `tests/e2e/test_login.py` | **New.** L-01..L-09 |
| `tests/e2e/test_item_filters.py` | **New.** F-01..F-17 |
| `tests/pytest.ini` | Adds `login`, `filters` markers |
| `.gitignore` | Ignores `.playwright-mcp/` (MCP snapshot/log output) |

## 4. Decisions
1. Test constants live in `tests/test_data.py`, not in `conftest.py`.
2. The login error tests check HTTP status codes through `page.expect_response`.
3. The unknown-category fallback was checked in the browser before its test (F-09) was added.

## 5. How to run
```bash
docker compose run --rm tests
```
