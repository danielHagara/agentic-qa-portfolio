import re

import pytest
from playwright.sync_api import Page, expect

from pages.items_page import ItemsPage
from pages.login_page import LoginPage
from test_data import TOTAL_ITEMS

pytestmark = pytest.mark.smoke


def test_unauthenticated_user_is_redirected_to_login(page: Page) -> None:
    ItemsPage(page).open()

    expect(page).to_have_url(re.compile(r"/login$"))
    expect(LoginPage(page).heading).to_be_visible()


def test_standard_user_can_log_in_and_see_items(items_page: ItemsPage) -> None:
    expect(items_page.page).to_have_url(re.compile(r"/items$"))
    expect(items_page.heading).to_be_visible()
    expect(items_page.result_count).to_have_text(f"{TOTAL_ITEMS} items found")
    expect(items_page.result_rows).to_have_count(TOTAL_ITEMS)
