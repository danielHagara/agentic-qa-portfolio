import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app import auth, items

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="QA Sandbox Shop")
app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get("SESSION_SECRET", "dev-only-secret-change-me"),
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.include_router(auth.router)
app.include_router(items.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/")
def index(request: Request) -> RedirectResponse:
    target = "/items" if request.session.get("user") else "/login"
    return RedirectResponse(target, status_code=303)
