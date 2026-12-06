import math

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.auth import current_user
from app.data import CATEGORIES, ITEMS, Item
from app.templating import templates

router = APIRouter()


def _parse_price(raw: str) -> float | None:
    raw = raw.strip()
    if not raw:
        return None
    value = float(raw)
    if not math.isfinite(value) or value < 0:
        raise ValueError("invalid price")
    return value


def filter_items(
    items: list[Item],
    query: str = "",
    category: str = "",
    min_price: float | None = None,
    max_price: float | None = None,
) -> list[Item]:
    query = query.strip().lower()
    results = []
    for item in items:
        if query and query not in item.name.lower():
            continue
        if category and item.category != category:
            continue
        if min_price is not None and item.price < min_price:
            continue
        if max_price is not None and not item.price < max_price:
            continue
        results.append(item)
    return results


@router.get("/items", response_class=HTMLResponse)
def list_items(
    request: Request,
    q: str = "",
    category: str = "",
    min_price: str = "",
    max_price: str = "",
):
    user = current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=303)

    error = None
    try:
        min_value = _parse_price(min_price)
        max_value = _parse_price(max_price)
    except ValueError:
        error = "Prices must be non-negative numbers."
        min_value = max_value = None

    if category and category not in CATEGORIES:
        category = ""

    results = [] if error else filter_items(ITEMS, q, category, min_value, max_value)

    return templates.TemplateResponse(
        request,
        "items.html",
        {
            "user": user,
            "items": results,
            "categories": CATEGORIES,
            "error": error,
            "filters": {
                "q": q,
                "category": category,
                "min_price": min_price,
                "max_price": max_price,
            },
        },
    )
