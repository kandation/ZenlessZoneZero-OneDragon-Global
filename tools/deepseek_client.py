"""Minimal DeepSeek chat client (stdlib only).

API: https://api-docs.deepseek.com/
- base_url: https://api.deepseek.com
- endpoint: /chat/completions (OpenAI-compatible)
- default model: deepseek-v4-flash (non-thinking; replaces deprecated deepseek-chat)
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

_API_BASE = 'https://api.deepseek.com'
_API_URL = f'{_API_BASE}/chat/completions'
_DEFAULT_MODEL = 'deepseek-v4-flash'
_MAX_RETRIES = 3


def get_model() -> str:
    return os.environ.get('DEEPSEEK_MODEL', _DEFAULT_MODEL).strip() or _DEFAULT_MODEL

def load_api_key() -> str:
    root = Path(__file__).resolve().parents[1]
    for name in ('.env.local', '.env'):
        path = root / name
        if not path.is_file():
            continue
        for line in path.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            if key.strip() == 'DEEPSEEK_API_KEY':
                token = value.strip().strip('"').strip("'")
                if token:
                    return token
    env_val = os.environ.get('DEEPSEEK_API_KEY', '').strip()
    if env_val:
        return env_val
    raise RuntimeError('DEEPSEEK_API_KEY not found in .env.local, .env, or environment')


def chat_json(
    system_prompt: str,
    user_prompt: str,
    *,
    model: str | None = None,
    temperature: float = 0.2,
    timeout_sec: int = 120,
) -> dict:
    """Call DeepSeek and parse a JSON object from the assistant reply."""
    api_key = load_api_key()
    resolved_model = model or get_model()
    payload = {
        'model': resolved_model,
        'messages': [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_prompt},
        ],
        'temperature': temperature,
        'response_format': {'type': 'json_object'},
        'stream': False,
    }
    data = json.dumps(payload).encode('utf-8')
    request = urllib.request.Request(
        _API_URL,
        data=data,
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}',
        },
        method='POST',
    )

    last_err: Exception | None = None
    for attempt in range(_MAX_RETRIES):
        try:
            with urllib.request.urlopen(request, timeout=timeout_sec) as resp:
                body = json.loads(resp.read().decode('utf-8'))
            content = body['choices'][0]['message']['content']
            return json.loads(content)
        except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError, KeyError) as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f'DeepSeek request failed after {_MAX_RETRIES} tries: {last_err}')
