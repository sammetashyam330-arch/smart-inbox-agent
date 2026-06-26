FROM python:3.11-slim

WORKDIR /app

# Install uv
RUN pip install uv

# Copy project files
COPY pyproject.toml .
COPY smart_inbox_agent/ ./smart_inbox_agent/
COPY .env.example .env

# Install dependencies
RUN uv sync --no-dev

EXPOSE 8080

CMD ["uv", "run", "uvicorn", "smart_inbox_agent.fast_api_app:app", "--host", "0.0.0.0", "--port", "8080"]
