#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import keyword_vault as kv
import vault_api


class VaultApiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.old_kw_file = kv.VAULT_FILE
        self.old_prompt_file = vault_api.PROMPT_FILE
        kv.VAULT_FILE = self.root / "keyword_vault.json"
        vault_api.PROMPT_FILE = self.root / "prompt_vault.json"
        shutil.copy2(SCRIPT_DIR / "keyword_vault.json", kv.VAULT_FILE)
        shutil.copy2(SCRIPT_DIR / "prompt_vault.json", vault_api.PROMPT_FILE)

    def tearDown(self):
        kv.VAULT_FILE = self.old_kw_file
        vault_api.PROMPT_FILE = self.old_prompt_file
        self.tmp.cleanup()

    def post(self, route, body):
        return vault_api.api_post(route, body)

    def get(self, route, params=None):
        return vault_api.api_get(route, params)

    def assert_ok(self, response):
        self.assertTrue(response["ok"], response)
        return response["data"]

    def assert_error(self, response):
        self.assertFalse(response["ok"], response)
        self.assertIn("error", response)

    def test_categories_and_role_detection(self):
        data = self.assert_ok(self.get("categories"))
        cats = {item["id"]: item for item in data["categories"]}
        self.assertEqual(cats["keywords"]["direction_count"], 12)
        prompt_directions = self.assert_ok(self.get("directions", {"category": "prompts"}))["directions"]
        self.assertEqual(cats["prompts"]["direction_count"], len(prompt_directions))
        self.assertGreaterEqual(len(prompt_directions), 3)
        directions = self.assert_ok(self.get("directions", {"category": "keywords"}))["directions"]
        locked = {item["id"] for item in directions if item["is_role_profile"]}
        self.assertIn("role_pd_engineer", locked)
        self.assertNotIn("role_swap", locked)

    def test_keyword_direction_and_item_crud(self):
        self.assert_ok(self.post("new-direction", {
            "category": "keywords", "id": "test_direction", "name": "Test", "description": "tmp"
        }))
        self.assert_ok(self.post("add", {
            "category": "keywords", "direction": "test_direction", "item": "No Response"
        }))
        self.assert_error(self.post("add", {
            "category": "keywords", "direction": "test_direction", "item": "no response"
        }))
        self.assert_ok(self.post("update-item", {
            "category": "keywords", "direction": "test_direction", "old": "No Response", "new": "No_Response"
        }))
        items = self.assert_ok(self.get("items", {"category": "keywords", "direction": "test_direction"}))["items"]
        self.assertEqual(items, ["No_Response"])
        self.assert_ok(self.post("update-direction", {
            "category": "keywords", "id": "test_direction", "name": "Renamed", "description": "updated"
        }))
        self.assert_ok(self.post("delete-item", {
            "category": "keywords", "direction": "test_direction", "item": "No_Response"
        }))
        self.assert_ok(self.post("delete-direction", {"category": "keywords", "id": "test_direction"}))
        directions = self.assert_ok(self.get("directions", {"category": "keywords"}))["directions"]
        self.assertNotIn("test_direction", {item["id"] for item in directions})

    def test_deleted_default_direction_does_not_resurrect(self):
        self.assert_ok(self.post("delete-direction", {"category": "keywords", "id": "protocol_timeout"}))
        self.assertNotIn("protocol_timeout", kv.load_vault()["directions"])

    def test_prompt_multiline_crud(self):
        prompt = "分析日志\n第一行\n第二行"
        self.assert_ok(self.post("add", {"category": "prompts", "direction": "log_analysis", "item": prompt}))
        self.assert_error(self.post("add", {"category": "prompts", "direction": "log_analysis", "item": prompt}))
        renamed = "分析日志（修订）\n第一行\n第二行"
        self.assert_ok(self.post("update-item", {
            "category": "prompts", "direction": "log_analysis", "old": prompt, "new": renamed
        }))
        items = self.assert_ok(self.get("items", {"category": "prompts", "direction": "log_analysis"}))["items"]
        self.assertIn(renamed, items)
        self.assert_ok(self.post("delete-item", {
            "category": "prompts", "direction": "log_analysis", "item": renamed
        }))

    def test_role_profile_is_read_only_but_role_swap_is_not(self):
        self.assert_error(self.post("add", {
            "category": "keywords", "direction": "role_pd_engineer", "item": "SHOULD_NOT_SAVE"
        }))
        self.assert_error(self.post("update-direction", {
            "category": "keywords", "id": "role_pd_engineer", "name": "NOPE"
        }))
        self.assert_ok(self.post("add", {
            "category": "keywords", "direction": "role_swap", "item": "SHOULD_SAVE"
        }))
        self.assert_ok(self.post("delete-item", {
            "category": "keywords", "direction": "role_swap", "item": "SHOULD_SAVE"
        }))

    def test_direction_id_validation(self):
        self.assert_error(self.post("new-direction", {
            "category": "prompts", "id": "../bad", "name": "Bad"
        }))
        self.assert_error(self.post("new-direction", {
            "category": "keywords", "id": "role_fake", "name": "Bad"
        }))


if __name__ == "__main__":
    unittest.main(verbosity=2)
