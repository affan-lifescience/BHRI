"""Web server: JSON API plus the single-page frontend. Python standard library only."""
import json, logging, os, sqlite3, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from connectors import BadQuery, NotFound, SourceError, build

ROOT = Path(__file__).parent
log = logging.getLogger("app")
SOURCES = build()


def migrate(path):
    """Apply the schema once; later changes get a new user_version step."""
    db = sqlite3.connect(path)
    try:
        if db.execute("PRAGMA user_version").fetchone()[0] == 0:
            db.executescript((ROOT / "schema.sql").read_text())
            db.executemany("INSERT INTO source VALUES (?,?,?)",
                           [(k, c.name, c.licence) for k, c in SOURCES.items()])
            db.execute("PRAGMA user_version = 1")
            db.commit()
        return db.execute("SELECT COUNT(*) FROM source").fetchone()[0]
    finally:
        db.close()


def route(path):
    """Return (status, payload) for an API path."""
    url = urllib.parse.urlsplit(path)
    if url.path == "/api/health":
        return 200, {"status": "ok", "sources": list(SOURCES)}
    key = url.path.removeprefix("/api/search/")
    if key == url.path or key not in SOURCES:
        return 404, {"error": "Not found"}
    params = urllib.parse.parse_qs(url.query)
    query = params.get("q", [""])[0]
    try:
        return 200, SOURCES[key].search(query, params.get("cursor", [""])[0])
    except BadQuery as exc:
        return 400, {"error": str(exc)}
    except NotFound as exc:
        return 404, {"error": str(exc)}
    except SourceError as exc:
        return 502, {"error": str(exc)}


class Server(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        log.warning("a request failed")        # no visitor address in our logs


class Handler(BaseHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        # Path only: never the search text or the visitor's address.
        log.info("%s %s %s", self.command, self.path.split("?")[0], int(code))

    def log_message(self, format, *args):
        pass                                   # default messages include both

    def do_GET(self):
        if self.path.split("?")[0] in ("/", "/index.html"):
            self.send(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        else:
            status, payload = route(self.path)
            self.send(status, json.dumps(payload).encode(), "application/json")

    def send(self, status, body, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    log.info("database ready, %d sources", migrate(os.environ.get("DB_PATH", "bioresearch.db")))
    port = int(os.environ.get("PORT", "8000"))
    log.info("listening on port %d", port)
    Server(("0.0.0.0", port), Handler).serve_forever()
