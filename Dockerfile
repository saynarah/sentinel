FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md ./
COPY src ./src

RUN uv sync --locked --no-dev --no-editable

RUN useradd --create-home --uid 10001 sentinel

USER sentinel

EXPOSE 8000

CMD ["/app/.venv/bin/uvicorn", "sentinel.api.main:app", "--host", "0.0.0.0", "--port", "8000"]