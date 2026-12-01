"""Small standard-library HTTP service for the DevOps take-home."""

import json
import os
import signal
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit


class RequestHandler(BaseHTTPRequestHandler):
    enable_crash = False

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/healthz":
            self._send_json(200, {"status": "ok"})
        elif path == "/hello":
            values = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
            name = values.get("name", [""])[0].strip() or "World"
            self._send_json(200, {"message": f"Hello, {name}!"})
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self):
        if urlsplit(self.path).path == "/crash" and self.enable_crash:
            # Deliberately bypass cleanup to simulate an abrupt process failure.
            os._exit(1)
        self._send_json(404, {"error": "not found"})

    def log_message(self, format, *args):
        # Keep the standard access log, which is useful in container logs.
        super().log_message(format, *args)


def make_server(host="0.0.0.0", port=8080, enable_crash=False):
    handler = type("ConfiguredRequestHandler", (RequestHandler,), {"enable_crash": enable_crash})
    return ThreadingHTTPServer((host, port), handler)


def main():
    port = int(os.environ.get("PORT", "8080"))
    enable_crash = os.environ.get("ENABLE_CRASH") == "1"
    server = make_server(port=port, enable_crash=enable_crash)

    def handle_sigterm(_signum, _frame):
        # shutdown() must run outside the serve_forever thread to avoid deadlock.
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, handle_sigterm)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
