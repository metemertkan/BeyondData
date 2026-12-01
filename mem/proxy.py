"""Episode 7: a logging proxy in front of Ollama, one port per design.

Every memory layer and the answer step talk to the model through this proxy, so calls, tokens, time and failures
are counted the same way for all of them. Standard library only: it runs in a plain python image.

    python mem/proxy.py --upstream http://ollama:11434 --log-dir /logs --ports mem0=11500 graphiti=11501 ...

For each request it appends one line to <log-dir>/<design>.calls.jsonl (path, model, status, seconds, tokens read and
written as Ollama reports them) and the full request and response to <log-dir>/<design>.bodies.jsonl.gz.
A streamed OpenAI-style chat request gets `stream_options.include_usage` so its token counts are known.

The same model settings for every design (PLAN §3), applied here and logged as `overrides`:
- thinking off: `"think": false` on Ollama's own API, `"reasoning_effort": "none"` on the OpenAI-style one
  (Ollama ignores `think` there);
- the context window is the server's (OLLAMA_CONTEXT_LENGTH): a per-request `num_ctx` is removed, so the model is
  never reloaded with another window and no design's prompt is cut;
- `keep_alive` is removed, so no design unloads the model for the others;
- a call writes at most 4,096 tokens (`num_predict` on Ollama's API, `max_tokens` on the OpenAI-style one; a lower limit
  the caller set is kept). The longest reply any design wrote in the pilot was 1,334 tokens; without a limit, a call
  that loops writes until the context is full (amendment 5).

When a client hangs up before the reply (its own timeout), the proxy closes the upstream connection, so Ollama stops
generating, as it would for a client talking to it directly. Without that (pilot, amendment 3) every abandoned call
kept a slot busy for up to an hour, and the calls queued behind them timed out in turn.
"""
from __future__ import annotations

import argparse
import gzip
import http.client
import json
import select
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

LOCK = threading.Lock()
MAX_WRITE = 4096


def usage_of(path: str, raw: bytes, streamed: bool) -> dict:
    """Tokens read and written, from Ollama's native fields or OpenAI-style usage."""
    out = {"read": None, "written": None}
    texts = [raw.decode("utf-8", "replace")]
    if streamed:
        texts = [line[5:].strip() if line.startswith("data:") else line.strip()
                 for line in texts[0].splitlines() if line.strip() and line.strip() != "data: [DONE]"]
    for t in reversed(texts):
        try:
            d = json.loads(t)
        except ValueError:
            continue
        if isinstance(d, dict):
            if "prompt_eval_count" in d or "eval_count" in d:
                return {"read": d.get("prompt_eval_count"), "written": d.get("eval_count")}
            u = d.get("usage")
            if isinstance(u, dict) and ("prompt_tokens" in u or "completion_tokens" in u):
                return {"read": u.get("prompt_tokens"), "written": u.get("completion_tokens")}
            if "embeddings" in d or "data" in d and path.endswith("embeddings"):
                return {"read": d.get("prompt_eval_count"), "written": 0}
    return out


def normalize(path: str, req: dict) -> dict:
    """Apply the shared model settings to a generation request; return what the caller had asked for."""
    changed = {}
    if "embed" in path:
        return changed
    if "keep_alive" in req:
        changed["keep_alive"] = req.pop("keep_alive")
    opts = req.get("options")
    if isinstance(opts, dict) and "num_ctx" in opts:
        changed["num_ctx"] = opts.pop("num_ctx")
    if "num_ctx" in req:
        changed["num_ctx"] = req.pop("num_ctx")
    if path in ("/api/chat", "/api/generate"):
        opts = req.setdefault("options", {}) if isinstance(req.get("options", {}), dict) else None
        if opts is not None:
            asked = opts.get("num_predict")
            if not isinstance(asked, int) or asked <= 0 or asked > MAX_WRITE:
                changed["num_predict"] = asked if asked is not None else "none"
                opts["num_predict"] = MAX_WRITE
        if req.get("think") is not False:
            changed["think"] = req.get("think", "default")
        req["think"] = False
    elif path.startswith("/v1/") and path.endswith(("/chat/completions", "/completions", "/responses")):
        if req.get("reasoning_effort") != "none":
            changed["reasoning_effort"] = req.get("reasoning_effort", "default")
        req["reasoning_effort"] = "none"
        req.pop("think", None)
        field = "max_output_tokens" if path.endswith("/responses") else "max_tokens"
        for f in {field, "max_completion_tokens"} if field == "max_tokens" else {field}:
            asked = req.get(f)
            if f == field or asked is not None:
                if not isinstance(asked, int) or asked <= 0 or asked > MAX_WRITE:
                    changed[f] = asked if asked is not None else "none"
                    req[f] = MAX_WRITE
    return changed


def handler_for(design: str, upstream: str, log_dir: Path):
    up = urlsplit(upstream)
    calls = log_dir / f"{design}.calls.jsonl"
    bodies = log_dir / f"{design}.bodies.jsonl.gz"

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):  # quiet
            pass

        def _forward(self):
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(n) if n else b""
            req = None
            streamed = False
            if body:
                try:
                    req = json.loads(body)
                except ValueError:
                    req = None
            overrides = {}
            if isinstance(req, dict):
                streamed = bool(req.get("stream", self.path in ("/api/chat", "/api/generate")))
                overrides = normalize(self.path, req)
                if streamed and self.path.endswith("/chat/completions"):
                    req.setdefault("stream_options", {})["include_usage"] = True
                body = json.dumps(req).encode()
            t0 = time.time()
            conn = http.client.HTTPConnection(up.hostname, up.port, timeout=7200)  # above every caller's own 3600 s
            headers = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "connection")}
            headers["Content-Length"] = str(len(body))
            status, raw, err = None, b"", None
            gone, done = threading.Event(), threading.Event()

            def watch():  # the client hung up: drop the upstream call so Ollama aborts it
                while not done.wait(1.0):
                    try:
                        ready, _, _ = select.select([self.connection], [], [], 0)
                        if ready and self.connection.recv(1, socket.MSG_PEEK) == b"":
                            gone.set()
                    except OSError:
                        gone.set()
                    if gone.is_set():
                        try:
                            if conn.sock is not None:
                                conn.sock.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                        return

            threading.Thread(target=watch, daemon=True).start()
            try:
                conn.request(self.command, self.path, body=body, headers=headers)
                r = conn.getresponse()
                status = r.status
                self.send_response(r.status)
                for k, v in r.getheaders():
                    if k.lower() not in ("transfer-encoding", "connection", "content-length"):
                        self.send_header(k, v)
                self.send_header("Transfer-Encoding", "chunked")
                self.send_header("Connection", "close")
                self.end_headers()
                while True:
                    chunk = r.read1(65536) if hasattr(r, "read1") else r.read(65536)
                    if not chunk:
                        break
                    raw += chunk
                    self.wfile.write(f"{len(chunk):X}\r\n".encode() + chunk + b"\r\n")
                    self.wfile.flush()
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
            except Exception as e:  # noqa: BLE001 - logged, and the client sees the failure
                err = f"{type(e).__name__}: {e}"
                if gone.is_set():
                    err = "ClientGone: the client hung up; the upstream call was dropped"
                if status is None and not gone.is_set():
                    try:
                        self.send_error(502, err[:200])
                    except Exception:  # noqa: BLE001
                        pass
            finally:
                done.set()
                conn.close()
                self.close_connection = True
            dt = time.time() - t0
            u = usage_of(self.path, raw, streamed)
            rec = {"t": round(t0, 3), "s": round(dt, 3), "path": self.path, "method": self.command,
                   "model": req.get("model") if isinstance(req, dict) else None, "stream": streamed,
                   "status": status, "error": err, "read": u["read"], "written": u["written"], "overrides": overrides,
                   "bytes_in": len(body), "bytes_out": len(raw)}
            with LOCK:
                with calls.open("a") as f:
                    f.write(json.dumps(rec) + "\n")
                with gzip.open(bodies, "at") as f:
                    embed = "embed" in self.path  # vectors are large and not needed to audit a call
                    f.write(json.dumps({"t": rec["t"], "path": self.path, "request": req if req is not None else body.decode("utf-8", "replace"),
                                        "response": raw.decode("utf-8", "replace")[:300 if embed else None]}) + "\n")

        do_POST = _forward
        do_GET = _forward
        do_DELETE = _forward
        do_HEAD = _forward

    return H


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", default="http://ollama:11434")
    ap.add_argument("--log-dir", default="/logs")
    ap.add_argument("--ports", nargs="+", required=True, help="design=port pairs")
    a = ap.parse_args()
    log_dir = Path(a.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    servers = []
    for pair in a.ports:
        design, port = pair.split("=")
        s = ThreadingHTTPServer(("0.0.0.0", int(port)), handler_for(design, a.upstream, log_dir))
        s.daemon_threads = True
        threading.Thread(target=s.serve_forever, daemon=True).start()
        servers.append(s)
        print(f"{design}: :{port} -> {a.upstream}", flush=True)
    threading.Event().wait()


if __name__ == "__main__":
    main()
