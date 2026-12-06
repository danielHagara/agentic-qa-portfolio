"""Login flow, L-01..L-09 in docs/TEST_PLAN.md."""

import re
from http import HTTPStatus

import pytest
from playwright.sync_api import expect

from pages.items_page import ItemsPage
from pages.login_page import LoginPage
from test_data import LOCKED_USER, STANDARD_USER, UNKNOWN_USER, WRONG_PASSWORD

pytestmark = pytest.mark.login

INVALID_CREDENTIALS = "Invalid username or password."
MISSING_FIELDS = "Username and password are required."
ACCOUNT_LOCKED = "This account is locked."


def test_standard_user_can_log_in(login_page: LoginPage) -> None:  # L-01
    login_page.login(*STANDARD_USER)

    items_page = ItemsPage(login_page.page)
    expect(login_page.page).to_have_url(re.compile(r"/items$"))
    expect(items_page.heading).to_be_visible()
    expect(items_page.account_nav).to_contain_text(f"Signed in as {STANDARD_USER.username}")


def test_wrong_password_is_rejected(login_page: LoginPage) -> None:  # L-02
    response = login_page.login_and_capture_response(STANDARD_USER.username, WRONG_PASSWORD)

    assert response.status == HTTPStatus.UNAUTHORIZED
    expect(login_page.page).to_have_url(re.compile(r"/login$"))
    expect(login_page.error_message).to_have_text(INVALID_CREDENTIALS)
    expect(login_page.username_input).to_have_value(STANDARD_USER.username)
    expect(login_page.password_input).to_have_value("")


def test_unknown_user_gets_same_error_as_wrong_password(login_page: LoginPage) -> None:  # L-03
    response = login_page.login_and_capture_response(*UNKNOWN_USER)

    assert response.status == HTTPStatus.UNAUTHORIZED
    expect(login_page.error_message).to_have_text(INVALID_CREDENTIALS)


def test_locked_user_is_rejected(login_page: LoginPage) -> None:  # L-04
    response = login_page.login_and_capture_response(*LOCKED_USER)

    assert response.status == HTTPStatus.FORBIDDEN
    expect(login_page.page).to_have_url(re.compile(r"/login$"))
    expect(login_page.error_message).to_have_text(ACCOUNT_LOCKED)


@pytest.mark.parametrize(
    ("username", "password"),
    [
        pytest.param("", "", id="both-empty"),
        pytest.param(STANDARD_USER.username, "", id="password-missing"),
        pytest.param("", STANDARD_USER.password, id="username-missing"),
    ],
)
def test_missing_fields_are_rejected(
    login_page: LoginPage, username: str, password: str
) -> None:  # L-05..07
    response = login_page.login_and_capture_response(username, password)

    assert response.status == HTTPStatus.BAD_REQUEST
    expect(login_page.error_message).to_have_text(MISSING_FIELDS)


def test_logout_ends_the_session(items_page: ItemsPage) -> None:  # L-08
    items_page.logout()

    page = items_page.page
    expect(page).to_have_url(re.compile(r"/login$"))

    ItemsPage(page).open()
    expect(page).to_have_url(re.compile(r"/login$"))
    expect(LoginPage(page).heading).to_be_visible()


def test_logged_in_user_visiting_login_is_redirected(items_page: ItemsPage) -> None:  # L-09
    LoginPage(items_page.page).open()

    expect(items_page.page).to_have_url(re.compile(r"/items$"))
    expect(items_page.heading).to_be_visible()
