import re
from typing import Self

from playwright.sync_api import Page


class BasePage:
    """Shared behaviour for page objects. Page objects expose locators and
    actions only; assertions belong in the test specs."""

    path = "/"

    def __init__(self, page: Page) -> None:
        self.page = page

    @classmethod
    def url_pattern(cls) -> re.Pattern[str]:
        """Matches a URL that ends with this page's path and has no query
        string, for `expect(page).to_have_url(...)`."""
        return re.compile(rf"{re.escape(cls.path)}$")

    def open(self) -> Self:
        self.page.goto(self.path)
        return self
