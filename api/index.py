"""Vercel serverless entrypoint exposing the FastAPI application."""

from __future__ import annotations

from pathlib import Path
import sys
from urllib.parse import parse_qsl, urlencode

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app as fastapi_app  # noqa: E402


async def app(scope, receive, send):
    """Restore the original /api/* path when Vercel rewrites to /api/index.py."""
    if scope.get("type") in {"http", "websocket"}:
        raw_qs = scope.get("query_string", b"").decode("latin-1")
        params = parse_qsl(raw_qs, keep_blank_values=True)
        forwarded_path = None
        remaining = []
        for key, value in params:
            if key == "__path" and forwarded_path is None:
                forwarded_path = value
            else:
                remaining.append((key, value))
        if forwarded_path is not None:
            restored = f"/api/{forwarded_path.lstrip('/')}"
            scope = {
                **scope,
                "path": restored,
                "raw_path": restored.encode("utf-8"),
                "query_string": urlencode(remaining).encode("latin-1"),
            }
    await fastapi_app(scope, receive, send)
