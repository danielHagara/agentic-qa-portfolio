from playwright.sync_api import Page, Response

from pages.base_page import BasePage


class LoginPage(BasePage):
    path = "/login"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="Log in")
        self.username_input = page.get_by_label("Username")
        self.password_input = page.get_by_label("Password")
        self.submit_button = page.get_by_role("button", name="Log in")
        self.error_message = page.get_by_role("alert")

    def login(self, username: str, password: str) -> None:
        self.username_input.fill(username)
        self.password_input.fill(password)
        self.submit_button.click()

    def login_and_capture_response(self, username: str, password: str) -> Response:
        """Submit the form and return the `POST /login` response, so specs can
        check the HTTP status of a rejected login."""
        with self.page.expect_response(
            lambda r: r.request.method == "POST" and r.url.endswith("/login")
        ) as response_info:
            self.login(username, password)
        return response_info.value
