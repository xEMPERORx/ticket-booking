

# important Commands

### to run uvicorn
    `uv run uvicorn app.main:app --reload`

### to run celery worker
    `uv run celery -A app.queue.celery worker --loglevel=info`

