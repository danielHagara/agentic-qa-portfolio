# Seeded bugs (answer key)

These defects were put into the app on purpose so we can check whether the test
suite catches them. **Don't fix them in `app/`.** A test that finds one should
fail and point to this file.

## BUG-001: Max price filter excludes items priced exactly at the maximum

- **Location:** `app/items.py`, `filter_items()`, the max-price check.
- **Expected:** `max_price` is inclusive. Filtering with Max price = `50` includes items priced at $50.00.
- **Actual:** the comparison is strict (`price < max_price`), so items priced exactly at the maximum are left out.
- **Example:** Max price `50` should include *Learning Docker* ($50.00), but it is missing.
  Min price stays inclusive, so the two bounds behave differently.
- **How to catch it:** boundary-value tests on the price range (a value at the boundary, just below, just above).
- **Status:** open (intentional)
