"""python serve.py -> http://localhost:8000"""
import json
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

from src.evaluator import report
from src.website import export_simulation as ex

ROOT = Path(__file__).resolve().parent
LOCK = threading.Lock()


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if not url.path.startswith("/api/"):
            return super().do_GET()
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        base = ROOT / "data" / q["set"]
        out = sorted(p.stem for p in (base / q["waveform"] / "inference").glob("scenario_*.npz"))
        if url.path == "/api/scenario":
            with LOCK, tempfile.TemporaryDirectory() as tmp:
                ex.DATA_ROOT = base
                out = json.loads(ex.export_scenario(q["waveform"], q["id"], tmp).read_text())
            X = report.load_scenario(base, q["waveform"], q["id"])[0]["X"]
            out["covariance_abs"] = np.abs(X @ X.conj().T / X.shape[1]).tolist()
        elif url.path == "/api/artifacts":
            with LOCK:
                out = report.scenario_artifacts(q["set"], q["waveform"], q["id"])
        body = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8000), partial(Handler, directory=str(ROOT))).serve_forever()