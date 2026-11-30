# -*- coding: utf-8 -*-
"""WP-05 标注服务：每条标注立刻落盘，不依赖浏览器下载或 localStorage。

- GET  /        标注页面（annotation/annotate.html）
- GET  /state   已标注的 {anno_id: label}
- POST /save    {"id":"A001","v":"pos"} → 写入 annotation/labels.json
- POST /reset   清空
- GET  /csv     下载 annotation_labels.csv

用法：python src/tools_anno_server.py [port]
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANNO = os.path.join(ROOT, "annotation")
HTML_PATH = os.path.join(ANNO, "annotate.html")
LABELS = os.path.join(ANNO, "labels.json")
_LOCK = threading.Lock()


def load_labels():
    if not os.path.exists(LABELS):
        return {}
    try:
        with open(LABELS, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_labels(d):
    tmp = LABELS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(tmp, LABELS)


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(200, "{}")

    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/index.html"):
            with open(HTML_PATH, encoding="utf-8") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif p == "/state":
            with _LOCK:
                self._send(200, json.dumps(load_labels(), ensure_ascii=False))
        elif p == "/csv":
            with _LOCK:
                d = load_labels()
            rows = ["anno_id,label"] + [f"{k},{d[k]}" for k in sorted(d)]
            body = "\ufeff" + "\n".join(rows)
            self.send_response(200)
            b = body.encode("utf-8")
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="annotation_labels.csv"')
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        elif p == "/count":
            with _LOCK:
                self._send(200, json.dumps({"n": len(load_labels())}))
        else:
            self._send(404, json.dumps({"err": "nf"}))

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            j = json.loads(raw.decode("utf-8"))
        except Exception:
            j = {}
        if self.path.split("?")[0] == "/reset":
            with _LOCK:
                save_labels({})
            return self._send(200, json.dumps({"ok": True, "n": 0}))
        if self.path.split("?")[0] != "/save":
            return self._send(404, json.dumps({"err": "nf"}))
        aid, v = j.get("id"), j.get("v")
        if not aid or v not in ("neg", "neu", "pos"):
            return self._send(400, json.dumps({"err": "bad"}))
        with _LOCK:
            d = load_labels()
            d[aid] = v
            save_labels(d)
            cnt = len(d)
        self._send(200, json.dumps({"ok": True, "n": cnt}))


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    os.makedirs(ANNO, exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    print(f"标注服务已启动： http://127.0.0.1:{port}/", flush=True)
    print(f"已标注条数：{len(load_labels())} / 存盘 {LABELS}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
