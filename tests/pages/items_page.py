from playwright.sync_api import Page

from pages.base_page import BasePage


class ItemsPage(BasePage):
    path = "/items"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="Items")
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

    def result_names(self) -> list[str]:
        return [row.get_by_role("cell").first.inner_text() for row in self.result_rows.all()]

    def logout(self) -> None:
        self.logout_button.click()
