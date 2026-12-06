import os

import pytest
from playwright.sync_api import Page

from pages.items_page import ItemsPage
from pages.login_page import LoginPage

STANDARD_USER = ("standard_user", "secret123")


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
