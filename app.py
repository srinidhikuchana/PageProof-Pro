import base64
import json
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from dotenv import load_dotenv
from rag import ask, connect, index

load_dotenv()
HOST = "127.0.0.1:8000"


class App(BaseHTTPRequestHandler):
    def reply(self, data, status=200):
        html = isinstance(data, bytes)
        body = data if html else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.reply(Path("index.html").read_bytes())
        else:
            self.send_error(404)

    def do_POST(self):
        if self.headers.get("Host") != HOST or self.headers.get("Content-Type") != "application/json" or self.headers.get("Origin", "http://"+HOST) != "http://"+HOST:
            return self.reply({"error": "Use http://"+HOST}, 403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 7500000:
                return self.reply({"error": "Use a file under 5 MB."}, 413)
            obj = json.loads(self.rfile.read(size))
            with closing(connect()) as db:
                if self.path == "/ask":
                    return self.reply(ask(db, obj["question"][:500], obj.get("online") is True, obj.get("history", [])))
                if self.path == "/upload":
                    index(db, obj["name"], base64.b64decode(obj["data"], validate=True))
                elif self.path == "/remove":
                    with db:
                        db.execute("DELETE FROM notes WHERE file=?", (obj["name"],))
                elif self.path != "/list":
                    return self.reply({"error": "Unknown route"}, 404)
                self.reply({"files": db.execute("SELECT file,count(*) FROM notes GROUP BY file").fetchall()})
        except RuntimeError:
            return self.reply({"error":"Hybrid search failed. Check advanced.txt, model access and terminal logs."}, 503)
        except Exception:
            self.reply({"error": "Request failed. Use a readable, unlocked text PDF or UTF-8 notes. Check SQLite FTS5 support."}, 400)


if __name__ == "__main__":
    print("Open http://" + HOST)
    HTTPServer(("127.0.0.1", 8000), App).serve_forever()
