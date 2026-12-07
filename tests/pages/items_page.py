from typing import Self
from urllib.parse import urlencode

from playwright.sync_api import Locator, Page

from pages.base_page import BasePage


# Column order of the Items table.
NAME_COLUMN, CATEGORY_COLUMN, PRICE_COLUMN = 0, 1, 2


class ItemsPage(BasePage):
    path = "/items"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="Items")
        self.account_nav = page.get_by_role("navigation", name="Account")
        self.filter_form = page.get_by_role("search", name="Filter items")
        self.search_input = page.get_by_label("Search")
        self.category_select = page.get_by_label("Category")
        self.min_price_input = page.get_by_label("Min price")
        self.max_price_input = page.get_by_label("Max price")
        self.apply_button = page.get_by_role("button", name="Apply filters")
        self.clear_link = page.get_by_role("link", name="Clear filters")
        self.logout_button = page.get_by_role("button", name="Log out")
        self.error_message = page.get_by_role("alert")
        self.empty_state = page.get_by_role("status")
        self.result_count = page.get_by_test_id("result-count")
        self.results_table = page.get_by_role("table", name="Items")
        # Data rows only: the header row has columnheaders, not cells.
        self.result_rows = self.results_table.get_by_role("row").filter(
            has=page.get_by_role("cell")
        )

    def filter(
        self,
        query: str = "",
        category: str = "",
        min_price: str = "",
        max_price: str = "",
    ) -> None:
        self.search_input.fill(query)
        self.category_select.select_option(value=category)
        self.min_price_input.fill(min_price)
        self.max_price_input.fill(max_price)
        self.apply_button.click()

    def open_with_filters(self, **params: str) -> Self:
        """Open a filtered view straight from the URL. Needed for values the
        number inputs won't accept (negative numbers, non-numeric text)."""
        self.page.goto(f"{self.path}?{urlencode(params)}")
        return self

    def is_submit_blocked_by_browser(self) -> bool:
        """Whether the browser's own validation would stop the filter form
        from submitting: validation is on (no `novalidate`) and a field is
        invalid. Reads the state directly, so it is correct the moment it's
        called, unlike checks on the URL or page content, which describe the
        page before a submit just as well as after a blocked one. Doesn't read
        the tooltip text, which differs between browsers and languages."""
        return self.filter_form.evaluate("form => !form.noValidate && !form.checkValidity()")

    def result_row(self, name: str) -> Locator:
        """The data row whose Name cell is exactly `name`."""
        return self.result_rows.filter(
            has=self.page.get_by_role("cell", name=name, exact=True)
        )

    # The helpers below read the rows once (`.all()` doesn't retry).
    # Specs should first wait on an auto-retrying `expect`, such as the
    # result count, before calling them.
    def _column(self, index: int) -> list[str]:
        return [row.get_by_role("cell").nth(index).inner_text() for row in self.result_rows.all()]

    def result_names(self) -> list[str]:
        return self._column(NAME_COLUMN)

    def result_categories(self) -> list[str]:
        return self._column(CATEGORY_COLUMN)

    def result_prices(self) -> list[float]:
        return [float(price.removeprefix("$")) for price in self._column(PRICE_COLUMN)]

    def logout(self) -> None:
        self.logout_button.click()
