"""Item search and filters, F-01..F-17 in docs/TEST_PLAN.md.

F-11 and F-16 fail against the current app because of the seeded defect
BUG-001 (docs/SEEDED_BUGS.md). Their assertions describe the correct,
inclusive behaviour. Do not weaken them or mark them xfail.

They carry `known_bug("BUG-001")`. That marker only selects them: CI runs them
in a separate step and requires each one to fail with a message naming
BUG-001 (.github/scripts/verify_known_bugs.py). The assertions are unchanged.
"""

import pytest
from playwright.sync_api import expect

from pages.items_page import ItemsPage
from test_data import (
    BOOKS_CATEGORY,
    BOOKS_COUNT,
    BOUNDARY_ITEM,
    BOUNDARY_PRICE,
    BUG_001,
    BUG_001_ID,
    ITEMS_ABOVE_BOUNDARY,
    ITEMS_BELOW_BOUNDARY,
    PRICE_STEP,
    TOTAL_ITEMS,
)

pytestmark = pytest.mark.filters

INVALID_PRICE = "Prices must be non-negative numbers."
EMPTY_STATE = "No items found"
NEGATIVE_PRICE = "-5"

# Price inputs just below, at and just above the boundary ("49.99", "50.00", "50.01").
BELOW_BOUNDARY = f"{BOUNDARY_PRICE - PRICE_STEP:.2f}"
AT_BOUNDARY = f"{BOUNDARY_PRICE:.2f}"
ABOVE_BOUNDARY = f"{BOUNDARY_PRICE + PRICE_STEP:.2f}"


def count_text(count: int) -> str:
    return f"{count} item{'' if count == 1 else 's'} found"


def test_search_ignores_case_and_surrounding_whitespace(items_page: ItemsPage) -> None:  # F-01
    expected = ["The Pragmatic Tester"]

    items_page.filter(query="  TESTER ")

    expect(items_page.result_count).to_have_text(count_text(len(expected)))
    assert items_page.result_names() == expected


def test_category_filter_shows_only_that_category(items_page: ItemsPage) -> None:  # F-02
    items_page.filter(category=BOOKS_CATEGORY)

    expect(items_page.result_count).to_have_text(count_text(BOOKS_COUNT))
    assert set(items_page.result_categories()) == {BOOKS_CATEGORY}


def test_search_and_category_combine_and_persist(items_page: ItemsPage) -> None:  # F-03
    expected = [
        "Wireless Mouse",
        "Mechanical Keyboard",
        "Noise Cancelling Headphones",
        "27-inch Monitor",
    ]

    items_page.filter(query="o", category="Electronics")

    expect(items_page.result_count).to_have_text(count_text(len(expected)))
    assert items_page.result_names() == expected
    expect(items_page.search_input).to_have_value("o")
    expect(items_page.category_select).to_have_value("Electronics")


def test_clear_filters_resets_the_view(items_page: ItemsPage) -> None:  # F-04
    items_page.filter(category=BOOKS_CATEGORY)
    expect(items_page.result_count).to_have_text(count_text(BOOKS_COUNT))

    items_page.clear_link.click()

    expect(items_page.page).to_have_url(ItemsPage.url_pattern())
    expect(items_page.result_count).to_have_text(count_text(TOTAL_ITEMS))
    expect(items_page.category_select).to_have_value("")


def test_no_match_shows_empty_state(items_page: ItemsPage) -> None:  # F-05
    items_page.filter(query="zzz-no-match")

    expect(items_page.result_count).to_have_text(count_text(0))
    expect(items_page.empty_state).to_have_text(EMPTY_STATE)
    expect(items_page.results_table).to_be_hidden()


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"min_price": NEGATIVE_PRICE}, id="negative-min"),
        pytest.param({"max_price": "abc"}, id="non-numeric-max"),
    ],
)
def test_invalid_price_shows_error(items_page: ItemsPage, params: dict[str, str]) -> None:  # F-06..07
    items_page.open_with_filters(**params)

    expect(items_page.error_message).to_have_text(INVALID_PRICE)
    expect(items_page.result_count).to_have_text(count_text(0))
    expect(items_page.empty_state).to_be_hidden()
    expect(items_page.results_table).to_be_hidden()


def test_browser_blocks_negative_min_price(items_page: ItemsPage) -> None:  # F-17
    """The UI layer: `min="0"` makes the browser refuse to submit the form.
    F-06 covers the server check that catches the same value sent by URL.
    The first assertion is the real proof: the checks after it look the same
    before a submit as after a blocked one."""
    items_page.filter(min_price=NEGATIVE_PRICE)

    assert items_page.is_submit_blocked_by_browser()
    expect(items_page.page).to_have_url(ItemsPage.url_pattern())
    expect(items_page.error_message).to_be_hidden()
    expect(items_page.result_count).to_have_text(count_text(TOTAL_ITEMS))


def test_min_price_above_max_price_returns_nothing(items_page: ItemsPage) -> None:  # F-08
    items_page.filter(min_price="100", max_price="20")

    expect(items_page.result_count).to_have_text(count_text(0))
    expect(items_page.empty_state).to_have_text(EMPTY_STATE)


def test_unknown_category_falls_back_to_all(items_page: ItemsPage) -> None:  # F-09
    items_page.open_with_filters(category="Toys")

    expect(items_page.result_count).to_have_text(count_text(TOTAL_ITEMS))
    expect(items_page.category_select).to_have_value("")
    expect(items_page.error_message).to_be_hidden()


# --- Price boundaries (BUG-001) -------------------------------------------
# One item, BOUNDARY_ITEM, costs exactly BOUNDARY_PRICE. Each bound is tested
# just below, at, and just above that price.


@pytest.mark.parametrize(
    ("max_price", "expected_count", "boundary_item_listed"),
    [
        pytest.param(BELOW_BOUNDARY, ITEMS_BELOW_BOUNDARY, False, id="just-below"),
        pytest.param(
            AT_BOUNDARY,
            ITEMS_BELOW_BOUNDARY + 1,
            True,
            id="at-boundary",
            marks=pytest.mark.known_bug(BUG_001_ID),
        ),
        pytest.param(ABOVE_BOUNDARY, ITEMS_BELOW_BOUNDARY + 1, True, id="just-above"),
    ],
)
def test_max_price_is_inclusive(
    items_page: ItemsPage, max_price: str, expected_count: int, boundary_item_listed: bool
) -> None:  # F-10..12
    items_page.filter(max_price=max_price)

    expect(items_page.result_count, BUG_001).to_have_text(count_text(expected_count))
    expect(items_page.result_row(BOUNDARY_ITEM), BUG_001).to_have_count(
        1 if boundary_item_listed else 0
    )
    assert all(price <= float(max_price) for price in items_page.result_prices())


@pytest.mark.parametrize(
    ("min_price", "expected_count", "boundary_item_listed"),
    [
        pytest.param(BELOW_BOUNDARY, ITEMS_ABOVE_BOUNDARY + 1, True, id="just-below"),
        pytest.param(AT_BOUNDARY, ITEMS_ABOVE_BOUNDARY + 1, True, id="at-boundary"),
        pytest.param(ABOVE_BOUNDARY, ITEMS_ABOVE_BOUNDARY, False, id="just-above"),
    ],
)
def test_min_price_is_inclusive(
    items_page: ItemsPage, min_price: str, expected_count: int, boundary_item_listed: bool
) -> None:  # F-13..15
    items_page.filter(min_price=min_price)

    expect(items_page.result_count, BUG_001).to_have_text(count_text(expected_count))
    expect(items_page.result_row(BOUNDARY_ITEM), BUG_001).to_have_count(
        1 if boundary_item_listed else 0
    )
    assert all(price >= float(min_price) for price in items_page.result_prices())


@pytest.mark.known_bug(BUG_001_ID)
def test_equal_min_and_max_returns_item_at_that_price(items_page: ItemsPage) -> None:  # F-16
    items_page.filter(min_price=AT_BOUNDARY, max_price=AT_BOUNDARY)

    expect(items_page.result_count, BUG_001).to_have_text(count_text(1))
    assert items_page.result_names() == [BOUNDARY_ITEM]
