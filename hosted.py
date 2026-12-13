"""Private, single-workspace deployment. Run with gunicorn hosted:application."""
import base64
import hmac
import json
import os
from contextlib import closing
from pathlib import Path

from rag import ask, connect, index


def application(env, start_response):
    def reply(value, status="200 OK", headers=()):
        raw = isinstance(value, bytes)
        body = value if raw else json.dumps(value).encode()
        start_response(status, [
            ("Content-Type", ("text/html" if raw else "application/json") + "; charset=utf-8"),
            ("Cache-Control", "no-store"), ("X-Frame-Options", "DENY"),
            ("X-Content-Type-Options", "nosniff"), *headers])
        return [body]

    path = env["PATH_INFO"]
    if path == "/health":
        return reply({"ok": True})
    password = os.getenv("APP_PASSWORD")
    if not password:
        return reply({"error": "Set APP_PASSWORD in Render."}, "503 Service Unavailable")
    expected = b"Basic " + base64.b64encode(("sri:" + password).encode())
    if not hmac.compare_digest(env.get("HTTP_AUTHORIZATION", "").encode(), expected):
        return reply({"error": "Sign in"}, "401 Unauthorized",
                     [("WWW-Authenticate", 'Basic realm="PageProof"')])
    if path == "/" and env["REQUEST_METHOD"] == "GET":
        return reply(Path("index.html").read_bytes())
    if env["REQUEST_METHOD"] != "POST" or env.get("CONTENT_TYPE") != "application/json":
        return reply({"error": "JSON POST required"}, "400 Bad Request")
    try:
        size = int(env.get("CONTENT_LENGTH") or 0)
        if not 0 < size <= 7500000:
            return reply({"error": "Choose a file under 5 MB."}, "413 Payload Too Large")
        obj = json.loads(env["wsgi.input"].read(size))
        with closing(connect()) as db:
            if path == "/ask":
                return reply(ask(db, obj["question"][:500], obj.get("online") is True, obj.get("history", [])))
            if path == "/upload":
                index(db, obj["name"], base64.b64decode(obj["data"], validate=True))
            elif path == "/remove":
                with db:
                    db.execute("DELETE FROM notes WHERE file=?", (obj["name"],))
            elif path != "/list":
                return reply({"error": "Unknown route"}, "404 Not Found")
            return reply({"files": db.execute("SELECT file,count(*) FROM notes GROUP BY file").fetchall()})
    except RuntimeError:
        return reply({"error":"Hybrid search failed. Check dependencies and model access."}, "503 Service Unavailable")
    except Exception:
        return reply({"error": "Check your file format. Use unlocked text PDFs or UTF-8 notes."}, "400 Bad Request")
