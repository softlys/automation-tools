"""Simulated webhook with one transient and one permanent error."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/webhook":
            return self.send_error(404)
        event = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        key = event["update_id"]
        if key == 101 and not self.server.failed_once:
            self.server.failed_once = True
            status = 503
        else:
            status = 422 if key == 105 else 204
        self.send_response(status)
        self.end_headers()


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 8765), Receiver) as server:
        server.failed_once = False
        print("Test webhook listening on 127.0.0.1:8765")
        server.serve_forever()
