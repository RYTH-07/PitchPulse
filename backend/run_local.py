"""Local API on http://localhost:8000 running the same handler as Lambda (no AWS needed)."""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from api_lambda import handler

env_file = Path(__file__).resolve().parent / ".env"
if env_file.exists():
    for line in env_file.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        out = handler({"queryStringParameters": dict(parse_qsl(urlsplit(self.path).query))}, None)
        self.send_response(out["statusCode"])
        self.send_header("content-type", "application/json")
        self.end_headers()
        self.wfile.write(out["body"].encode())


if __name__ == "__main__":
    if not os.environ.get("OPENAQ_API_KEY"):
        raise SystemExit("Set OPENAQ_API_KEY or put it in backend/.env")
    print("API on http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
