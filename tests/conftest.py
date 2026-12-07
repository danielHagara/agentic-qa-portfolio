import os

import pytest
from playwright.sync_api import Page

from pages.items_page import ItemsPage
from pages.login_page import LoginPage
from test_data import STANDARD_USER


@pytest.fixture(scope="session")
def base_url() -> str:
    """Target app URL. Overrides pytest-base-url so Docker can inject BASE_URL."""
    return os.environ.get("BASE_URL", "http://localhost:8000")


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    return LoginPage(page).open()


@pytest.fixture
def items_page(login_page: LoginPage) -> ItemsPage:
    """An items page already authenticated as the standard user."""
    login_page.login(*STANDARD_USER)
    return ItemsPage(login_page.page)


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Copy each known_bug ID into the JUnit report so CI can check the failure reason."""
    for item in items:
        for mark in item.iter_markers("known_bug"):
            ids = [*mark.args, *([mark.kwargs["bug_id"]] if "bug_id" in mark.kwargs else [])]
            if len(ids) != 1 or set(mark.kwargs) - {"bug_id"}:
                raise pytest.UsageError(
                    f"{item.nodeid}: use known_bug('BUG-NNN') or known_bug(bug_id='BUG-NNN')"
                )
            item.user_properties.append(("known_bug", ids[0]))
