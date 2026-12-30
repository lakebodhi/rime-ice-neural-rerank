#!/usr/bin/env python3
"""Localhost rerank server for rime-ice neural candidates."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ime_lm import SentenceModel

HOST = "127.0.0.1"
PORT = int(os.environ.get("RIME_NEURAL_PORT", "18765"))
MARGIN = float(os.environ.get("RIME_NEURAL_MARGIN", "0.30"))
ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = Path(
    os.environ.get(
        "RIME_NEURAL_MODEL",
        str(ROOT / "models" / "sentence-model.safetensors"),
    )
)
MODEL = SentenceModel(MODEL_PATH)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        if self.path != "/health":
            self.send_error(404)
            return
        body = b'{"ok":true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/rerank":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        try:
            req = json.loads(raw)
            context = req.get("context") or ""
            candidates = req.get("candidates") or []
            current = req.get("current") or (candidates[0] if candidates else "")
            ranked = MODEL.rank(context, candidates) if candidates else []
            best = ranked[0][0] if ranked else current
            best_score = ranked[0][1] if ranked else 0.0
            current_score = next((score for text, score in ranked if text == current), best_score)
            promote = bool(best and best != current and (best_score - current_score) >= MARGIN)
            payload = {
                "promote": promote,
                "best": best if promote else current,
                "margin": (best_score - current_score) if ranked else 0.0,
            }
        except Exception as exc:
            payload = {"promote": False, "best": "", "error": str(exc)}
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"rime-ice-neural-rerank listening on http://{HOST}:{PORT}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
