#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import http.server
import json
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import keyword_vault as kv
import vault_api
import vault_server


class VaultServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.old_kw_file = kv.VAULT_FILE
        self.old_prompt_file = vault_api.PROMPT_FILE
        kv.VAULT_FILE = self.root / "keyword_vault.json"
        vault_api.PROMPT_FILE = self.root / "prompt_vault.json"
        shutil.copy2(SCRIPT_DIR / "keyword_vault.json", kv.VAULT_FILE)
        shutil.copy2(SCRIPT_DIR / "prompt_vault.json", vault_api.PROMPT_FILE)
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), vault_server.VaultHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:%d" % self.server.server_address[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        kv.VAULT_FILE = self.old_kw_file
        vault_api.PROMPT_FILE = self.old_prompt_file
        self.tmp.cleanup()

    def request(self, path, method="GET", body=None, headers=None):
        data = None if body is None else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers or {})
        try:
            response = urllib.request.urlopen(req, timeout=5)
        except urllib.error.HTTPError as error:
            response = error
        raw = response.read()
        return response.status, response.headers, raw

    def test_health_page_and_categories(self):
        status, headers, raw = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw), {"ok": True})
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
        self.assertIsNone(headers.get("Access-Control-Allow-Origin"))
        status, _, raw = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(b"Vault Workbench", raw)
        status, _, raw = self.request("/api/vault/categories")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(raw)["data"]["categories"]), 2)

    def test_same_origin_write_and_cross_origin_block(self):
        headers = {"Content-Type": "application/json", "Origin": self.base}
        status, _, raw = self.request(
            "/api/vault/new-direction", "POST",
            {"category": "prompts", "id": "http_test", "name": "HTTP Test"}, headers
        )
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(raw)["ok"])
        status, _, _ = self.request(
            "/api/vault/new-direction", "POST",
            {"category": "prompts", "id": "blocked", "name": "Blocked"},
            {"Content-Type": "application/json", "Origin": "http://evil.example"}
        )
        self.assertEqual(status, 403)

    def test_unknown_route_and_options(self):
        status, _, _ = self.request("/api/vault/not-a-route")
        self.assertEqual(status, 404)
        status, _, _ = self.request("/api/vault/add", "OPTIONS")
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main(verbosity=2)
