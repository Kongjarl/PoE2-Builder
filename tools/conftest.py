import functools, http.server, json, os, subprocess, sys, threading, socketserver
import pytest
sys.path.insert(0, os.path.dirname(__file__))
HERE = os.path.dirname(os.path.abspath(__file__))


class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


@pytest.fixture
def serve():
    """serve(folder) -> base url; servers close after the test."""
    servers = []
    def start(folder):
        h = functools.partial(_Q, directory=folder)
        s = socketserver.TCPServer(("127.0.0.1", 0), h)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        servers.append(s)
        return f"http://127.0.0.1:{s.server_address[1]}/"
    yield start
    for s in servers: s.shutdown()


def render(url, png="-", w=1440, h=900, hash=""):
    r = subprocess.run(["node", os.path.join(HERE, "render.mjs"), url, png, str(w), str(h), hash],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1])
