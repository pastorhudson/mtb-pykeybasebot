#!/bin/bash

port="${PORT:-5000}"
exec /app/.venv/bin/gunicorn --bind "0.0.0.0:${port}" webhook_bot:app