from typing import Self

from playwright.sync_api import Page


class BasePage:
    """Shared behaviour for page objects. Page objects expose locators and
    actions only; assertions belong in the test specs."""

    path = "/"

    def __init__(self, page: Page) -> None:
        self.page = page

    def open(self) -> Self:
        self.page.goto(self.path)
        return self
