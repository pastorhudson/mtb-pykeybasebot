web: /app/.venv/bin/gunicorn --bind "0.0.0.0:${PORT:-5000}" webhook_bot:app
bot: /app/.venv/bin/python morethanmarvin.py
release: bash /app/release-task.sh