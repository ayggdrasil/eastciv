"""Static dev server for web/ that tells the browser not to cache (so edits show on reload)."""
import functools
import http.server
import sys
from pathlib import Path


class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def log_message(self, *a):
        pass


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8096
web = Path(__file__).resolve().parents[1] / "web"
with http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(NoCache, directory=str(web))) as srv:
    print(f"serving {web} at http://127.0.0.1:{port}", flush=True)
    srv.serve_forever()
