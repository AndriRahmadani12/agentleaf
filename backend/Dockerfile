FROM python:3.12-slim
WORKDIR /srv
# an empty package lets the dependency layer stay cached when only the code changes
COPY pyproject.toml ./
RUN mkdir app && touch app/__init__.py && pip install --no-cache-dir -e .
COPY . .
USER nobody
CMD ["sh", "-c", "python -m alembic upgrade head && exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --timeout-graceful-shutdown 5"]
