@echo off
cd /d "%~dp0.."
uv run --env-file .env python tools/i18n_tracker/serve.py %*
