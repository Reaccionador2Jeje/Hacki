"""Loopback-only HTTP server for local Hacki model inference."""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import torch

from hacki.model.tokenizer import ByteTokenizer
from hacki.model.transformer import HackiLanguageModel, ModelConfig


def load_model(checkpoint: Path, device: str):
    payload = torch.load(checkpoint, map_location=device, weights_only=True)
    config = ModelConfig(**payload["config"])
    model = HackiLanguageModel(config).to(device)
    model.load_state_dict(payload["state_dict"])
    model.eval()
    return model, config


class Handler(BaseHTTPRequestHandler):
    model = None
    config = None
    device = "cpu"
    allowed_origins = set()

    def _cors_headers(self):
        origin = self.headers.get("Origin")
        local_origin = bool(origin and (origin.startswith("http://localhost:") or origin.startswith("http://127.0.0.1:")))
        if origin and (origin in self.allowed_origins or local_origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Private-Network", "true")

    def _send(self, status: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        origin = self.headers.get("Origin")
        local_origin = bool(origin and (origin.startswith("http://localhost:") or origin.startswith("http://127.0.0.1:")))
        if origin and origin not in self.allowed_origins and not local_origin:
            self._send(403, {"error": "origin_not_allowed"})
            return
        self._send(204, {})

    def _origin_is_allowed(self):
        origin = self.headers.get("Origin")
        if not origin:
            return True
        local_origin = origin.startswith("http://localhost:") or origin.startswith("http://127.0.0.1:")
        return origin in self.allowed_origins or local_origin

    def do_GET(self):
        if not self._origin_is_allowed():
            self._send(403, {"error": "origin_not_allowed"})
            return
        if self.path == "/health":
            self._send(200, {"status": "ok", "model": "Hacki small decoder", "device": self.device})
        else:
            self._send(404, {"error": "not_found"})

    def do_POST(self):
        if not self._origin_is_allowed():
            self._send(403, {"error": "origin_not_allowed"})
            return
        if self.path != "/api/chat":
            self._send(404, {"error": "not_found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 16_384:
                self._send(413, {"error": "request_too_large"})
                return
            payload = json.loads(self.rfile.read(length))
            message = payload.get("message", "")
            if not isinstance(message, str) or not message.strip():
                self._send(400, {"error": "message_required"})
                return
            if len(message) > 4000:
                self._send(400, {"error": "message_too_long"})
                return
            prompt = f"<|user|>\n{message.strip()}\n<|assistant|>\n"
            tokenizer = ByteTokenizer()
            tokens = torch.tensor([tokenizer.encode(prompt)], dtype=torch.long, device=self.device)
            with torch.inference_mode():
                generated = self.model.generate(tokens, max_new_tokens=180)
            answer = tokenizer.decode(generated[0].tolist()[len(tokens[0]):]).strip()
            self._send(200, {"reply": answer or "Todavía estoy aprendiendo a responder. Entrena el modelo con más ejemplos de calidad."})
        except Exception as exc:
            self._send(500, {"error": "inference_failed", "detail": str(exc)})

    def log_message(self, format, *args):
        return


def main():
    parser = argparse.ArgumentParser(description="Run Hacki locally on this device.")
    parser.add_argument("--checkpoint", default="artifacts/hacki.pt")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--allow-origin", default="", help="Comma-separated trusted web origins, e.g. https://hacki.pages.dev")
    args = parser.parse_args()
    if args.host not in {"127.0.0.1", "localhost"}:
        raise SystemExit("Security: Hacki runtime only binds to localhost.")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, config = load_model(Path(args.checkpoint), device)
    Handler.model, Handler.config, Handler.device = model, config, device
    Handler.allowed_origins = {origin.strip() for origin in args.allow_origin.split(",") if origin.strip()}
    print(f"Hacki local runtime at http://{args.host}:{args.port} ({device})")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
