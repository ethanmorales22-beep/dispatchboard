"""DispatchBoard — a time-critical shipment dispatch tracker.

REST API + a small vanilla-JS dashboard, built on the Python standard
library only (http.server + sqlite3). No pip installs needed.

Run:
    python3 seed.py          # optional: load demo shipments
    python3 app.py           # serves http://localhost:8000

API:
    GET    /api/shipments            list, in dispatch order (?status= filter)
    POST   /api/shipments            create {origin, destination, pickup_by,
                                            priority?, driver?, notes?}
    GET    /api/shipments/<id>       one shipment
    PATCH  /api/shipments/<id>       {status} to advance the workflow, or
                                     {driver} to (re)assign a driver
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import core
import db

BASE = Path(__file__).parent
STATIC = BASE / "static"
DB_PATH = BASE / "dispatchboard.db"


class Handler(BaseHTTPRequestHandler):
    conn = None  # injected in main()

    # -- helpers ---------------------------------------------------------
    def _json(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        return json.loads(self.rfile.read(length) or b"{}")

    def log_message(self, *args):  # keep the console readable
        pass

    # -- routes ----------------------------------------------------------
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/shipments":
            status = parse_qs(parsed.query).get("status", [None])[0]
            shipments = db.list_shipments(self.conn, status)
            for s in shipments:
                s["overdue"] = core.is_overdue(s)
            return self._json(core.dispatch_order(shipments))
        if parsed.path.startswith("/api/shipments/"):
            shipment = db.get_shipment(self.conn, int(parsed.path.rsplit("/", 1)[1]))
            if shipment is None:
                return self._json({"error": "not found"}, 404)
            shipment["overdue"] = core.is_overdue(shipment)
            return self._json(shipment)
        # static dashboard
        name = "index.html" if parsed.path == "/" else parsed.path.lstrip("/")
        file = STATIC / name
        if file.is_file() and STATIC in file.resolve().parents:
            data = file.read_bytes()
            ctype = {".html": "text/html", ".js": "text/javascript",
                     ".css": "text/css"}.get(file.suffix, "application/octet-stream")
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        return self._json({"error": "not found"}, 404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/shipments":
            return self._json({"error": "not found"}, 404)
        data = self._body()
        errors = core.validate_shipment(data)
        if errors:
            return self._json({"errors": errors}, 422)
        return self._json(db.create_shipment(self.conn, data), 201)

    def do_PATCH(self):
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/shipments/"):
            return self._json({"error": "not found"}, 404)
        shipment_id = int(parsed.path.rsplit("/", 1)[1])
        shipment = db.get_shipment(self.conn, shipment_id)
        if shipment is None:
            return self._json({"error": "not found"}, 404)
        data = self._body()
        if "status" in data:
            if not core.can_transition(shipment["status"], data["status"]):
                return self._json(
                    {"error": f"cannot move {shipment['status']} -> {data['status']}"},
                    409,
                )
            shipment = db.update_status(self.conn, shipment_id, data["status"])
        if "driver" in data:
            shipment = db.assign_driver(self.conn, shipment_id, data["driver"])
        shipment["overdue"] = core.is_overdue(shipment)
        return self._json(shipment)


def main(port: int = 8000):
    Handler.conn = db.connect(DB_PATH)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"DispatchBoard running at http://localhost:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
