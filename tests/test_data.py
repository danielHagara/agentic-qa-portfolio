"""Test constants shared by the specs. These mirror the app's seeded,
in-memory data (`app/auth.py`, `app/data.py`), which resets on every start."""

from typing import NamedTuple


class Credentials(NamedTuple):
    username: str
    password: str


STANDARD_USER = Credentials("standard_user", "secret123")
LOCKED_USER = Credentials("locked_user", "secret123")
UNKNOWN_USER = Credentials("no_such_user", "secret123")
WRONG_PASSWORD = "wrong-password"

# Catalog facts
TOTAL_ITEMS = 20
BOOKS_CATEGORY = "Books"
BOOKS_COUNT = 4

# Price boundary: exactly one item sits at $50.00.
BOUNDARY_PRICE = 50.00
BOUNDARY_ITEM = "Learning Docker"
ITEMS_BELOW_BOUNDARY = 11  # priced under $50.00
ITEMS_ABOVE_BOUNDARY = 8  # priced over $50.00
PRICE_STEP = 0.01  # smallest price change the inputs allow (step="0.01")

BUG_001_ID = "BUG-001"
BUG_001 = f"{BUG_001_ID} (docs/SEEDED_BUGS.md): price bounds must be inclusive"
