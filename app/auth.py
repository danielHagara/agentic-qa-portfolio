from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.templating import templates

router = APIRouter()

# Demo accounts. Plain-text passwords are fine for a local test sandbox only.
USERS: dict[str, dict] = {
    "standard_user": {"password": "secret123", "locked": False},
    "locked_user": {"password": "secret123", "locked": True},
}


def current_user(request: Request) -> str | None:
    return request.session.get("user")


@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    if current_user(request):
        return RedirectResponse("/items", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"error": None, "username": ""})


@router.post("/login", response_class=HTMLResponse)
def login(request: Request, username: str = Form(""), password: str = Form("")):
    username = username.strip()
    error, status = None, 200

    if not username or not password:
        error, status = "Username and password are required.", 400
    else:
        user = USERS.get(username)
        if user is None or user["password"] != password:
            error, status = "Invalid username or password.", 401
        elif user["locked"]:
            error, status = "This account is locked.", 403

    if error:
        return templates.TemplateResponse(
            request, "login.html", {"error": error, "username": username}, status_code=status
        )

    request.session["user"] = username
    return RedirectResponse("/items", status_code=303)


@router.post("/logout")
def logout(request: Request) -> RedirectResponse:
    request.session.clear()
    return RedirectResponse("/login", status_code=303)
