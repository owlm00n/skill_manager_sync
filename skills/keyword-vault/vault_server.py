#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vault 工作台 — 独立后台服务（关键词库 + 提示词库）
===================================================
不依赖 bug-hub，独立运行就能管理两套数据：
  - 调试关键词库 : keyword_vault.json
  - AI 提示词库  : prompt_vault.json

用法:
    python vault_server.py                 # 默认端口 8781，自动打开浏览器
    python vault_server.py 8782            # 指定端口
    python vault_server.py --port 8781 --no-browser

Bug-hub 集成（可选）:
  bug-hub.py 内置了同样的 /api/vault/* 路由与 /pages/vault.html 页面，
  启动 bug-hub 后从侧栏进入「Keyword & Prompt Vault」即可，无需本服务在线。
"""

import argparse
import http.server
import json
import sys
import urllib.parse
import webbrowser
from pathlib import Path
from threading import Thread

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import vault_api

WEB_DIR = SCRIPT_DIR / "web"
INDEX_FILE = WEB_DIR / "vault.html"
DEFAULT_PORT = 8781


class VaultHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _html_file(self, path):
        try:
            data = path.read_bytes()
        except OSError:
            return self._json({"ok": False, "error": "page not found"}, 404)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _same_origin(self):
        origin = self.headers.get("Origin")
        if not origin:
            return True  # 非浏览器客户端（curl / 脚本）放行
        host = self.headers.get("Host", "")
        return origin in ("http://" + host, "https://" + host)

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p = u.path.rstrip("/") or "/"

        if p in ("/", "/index.html"):
            return self._html_file(INDEX_FILE)

        if p == "/api/health":
            return self._json({"ok": True})

        if p.startswith("/api/vault/"):
            route = p[len("/api/vault/"):]
            qs = urllib.parse.parse_qs(u.query)
            params = {k: v[0] for k, v in qs.items()}
            try:
                resp = vault_api.api_get(route, params)
            except Exception as e:
                return self._json({"ok": False, "error": str(e)}, 500)
            if resp is None:
                return self._json({"ok": False, "error": "not found"}, 404)
            return self._json(resp)

        return self._json({"ok": False, "error": "not found"}, 404)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        p = u.path.rstrip("/")

        if not self._same_origin():
            return self._json({"ok": False, "error": "cross-origin request blocked"}, 403)

        if not p.startswith("/api/vault/"):
            return self._json({"ok": False, "error": "not found"}, 404)

        body = self._read_body()
        if not isinstance(body, dict):
            return self._json({"ok": False, "error": "invalid JSON body"}, 400)

        route = p[len("/api/vault/"):]
        try:
            resp = vault_api.api_post(route, body)
        except Exception as e:
            return self._json({"ok": False, "error": str(e)}, 500)
        if resp is None:
            return self._json({"ok": False, "error": "not found"}, 404)
        return self._json(resp)

    def do_OPTIONS(self):
        # 同源页面不会触发 preflight；拒绝可阻止其他网页对回环端口发起跨源写操作
        self.send_response(403)
        self.send_header("Content-Length", "0")
        self.end_headers()


def main():
    parser = argparse.ArgumentParser(description="Vault 工作台 — 独立后台服务（关键词库 + 提示词库）")
    parser.add_argument("port", nargs="?", type=int, default=DEFAULT_PORT, help="端口 (默认 8781)")
    parser.add_argument("--port", dest="port_opt", type=int, help="端口 (等价于位置参数)")
    parser.add_argument("--no-browser", action="store_true", help="启动后不自动打开浏览器")
    args = parser.parse_args()
    port = args.port_opt or args.port

    if not INDEX_FILE.exists():
        print("[ERROR] 找不到界面文件: %s" % INDEX_FILE)
        sys.exit(1)

    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", port), VaultHandler)
    except OSError as e:
        print("[ERROR] 端口 %d 无法监听: %s" % (port, e))
        print("        换一个端口试试: python vault_server.py --port 8782")
        sys.exit(1)

    url = "http://127.0.0.1:%d/" % port
    print("Vault workbench -> %s" % url)
    print("  keywords : %s" % vault_api.kv.VAULT_FILE)
    print("  prompts  : %s" % vault_api.PROMPT_FILE)
    print("Ctrl+C to stop.")

    if not args.no_browser:
        Thread(target=lambda: webbrowser.open(url), daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    print("Vault workbench stopped.")


if __name__ == "__main__":
    main()
