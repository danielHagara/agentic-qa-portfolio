# Official Playwright image: Python 3.12 + browsers + OS deps preinstalled.
# Keep this tag in sync with `playwright==` in requirements.txt.
FROM mcr.microsoft.com/playwright/python:v1.65.3-noble

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
CMD ["pytest"]
