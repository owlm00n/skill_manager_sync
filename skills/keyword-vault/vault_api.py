#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vault API — 关键词库 + 提示词库 的统一后端接口层
==================================================
两个类别共用一套「方向(direction) → 条目(item)」框架:

  - keywords : 调试关键词库，存取 keyword_vault.json（复用 keyword_vault.py）
  - prompts  : AI 提示词库，存取 prompt_vault.json（本模块管理，条目为可多行文本）

HTTP 层（vault_server.py 独立服务 / bug-hub.py 集成路由）只负责转发:
  api_get(route, params) -> dict | None     route 为 /api/vault/ 之后的路径
  api_post(route, body)  -> dict | None
  返回统一信封 {"ok": True, "data": ...} / {"ok": False, "error": "..."}
  route 未知时返回 None（HTTP 层回 404）

写操作全部持锁，避免独立服务并发请求交错写坏 JSON。
"""

import json
import re
import sys
import threading
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import keyword_vault as kv

PROMPT_FILE = SCRIPT_DIR / "prompt_vault.json"
_LOCK = threading.RLock()

DIRECTION_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_\-]{0,40}$")

CATEGORIES = {
    "keywords": {
        "id": "keywords",
        "name": "调试关键词库",
        "short": "关键词",
        "icon": "🔑",
        "features": ["role_profiles", "auto_learn", "import_roles", "copy_formats", "log_filter"],
    },
    "prompts": {
        "id": "prompts",
        "name": "AI 提示词库",
        "short": "提示词",
        "icon": "✨",
        "features": [],
    },
}

DEFAULT_PROMPT_VAULT = {
    "directions": {
        "log_analysis": {
            "name": "日志分析",
            "description": "日志异常定位、时间线重建与根因假设",
            "prompts": [
                "你是一名嵌入式与协议日志分析专家。请分析下面这份日志：\n"
                "1. 按严重程度列出所有异常/错误，并给出原始行号；\n"
                "2. 重建关键事件时间线；\n"
                "3. 给出最可能的根因假设和验证方法。\n\n"
                "日志内容：\n<在此粘贴日志>",
                "请对比下面两份日志，找出失败用例与通过用例之间的关键行为差异，"
                "指出最可能的失败点及对应证据：\n\n"
                "【失败日志】\n<...>\n\n【通过日志】\n<...>",
            ],
        },
        "bug_analysis": {
            "name": "Bug 分析",
            "description": "Bugzilla 缺陷分析、根因报告",
            "prompts": [
                "你在分析一个 Bugzilla 缺陷报告。请根据以下信息输出：\n"
                "1. 问题摘要（一句话）；\n"
                "2. 复现条件与关键日志线索；\n"
                "3. 初步定位方向（模块/流程）；\n"
                "4. 需要补充的验证实验。\n\n"
                "标题与描述：\n<...>\n\n日志/附件摘要：\n<...>",
                "请把下面的 Bug 分析过程整理成简洁的根因分析（Root Cause）报告，"
                "结构：现象 / 根因 / 证据链 / 修复方案 / 验证方式。\n\n"
                "分析记录：\n<...>",
            ],
        },
        "code_review": {
            "name": "代码评审",
            "description": "补丁评审与回归风险检查",
            "prompts": [
                "请评审下面的代码/补丁，重点关注：\n"
                "1. 正确性与边界条件；\n"
                "2. 资源管理与并发安全；\n"
                "3. 可读性与命名；\n"
                "4. 潜在回归风险。\n"
                "按严重级别列出问题，并给出具体修改建议。\n\n"
                "代码：\n<...>",
            ],
        },
    },
    "meta": {"version": "1.0", "updated": ""},
}


def _ok(data):
    return {"ok": True, "data": data}


def _err(msg):
    return {"ok": False, "error": msg}


# ============================================================
# 提示词库存储
# ============================================================

def _load_prompts() -> dict:
    if PROMPT_FILE.exists():
        try:
            with open(PROMPT_FILE, encoding="utf-8") as f:
                vault = json.load(f)
            vault.setdefault("directions", {})
            vault.setdefault("meta", {})
            return vault
        except (json.JSONDecodeError, IOError):
            pass
    vault = json.loads(json.dumps(DEFAULT_PROMPT_VAULT, ensure_ascii=False))
    _save_prompts(vault)
    return vault


def _save_prompts(vault: dict):
    vault.setdefault("meta", {})["updated"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(PROMPT_FILE, "w", encoding="utf-8") as f:
        json.dump(vault, f, ensure_ascii=False, indent=2)


# ============================================================
# 方向列表 / 条目
# ============================================================

def _kw_locked(direction_id: str) -> bool:
    return direction_id in kv.role_direction_ids()


def _kw_directions():
    lock_ids = kv.role_direction_ids()
    result = []
    for d in kv.list_directions():
        result.append({
            "id": d["id"],
            "name": d["name"],
            "description": d.get("description", ""),
            "count": d.get("keyword_count", 0),
            "is_role_profile": d["id"] in lock_ids,
        })
    return result


def _prompt_directions():
    vault = _load_prompts()
    result = []
    for key, info in vault.get("directions", {}).items():
        result.append({
            "id": key,
            "name": info.get("name", key),
            "description": info.get("description", ""),
            "count": len(info.get("prompts", [])),
            "is_role_profile": False,
        })
    return result


def _categories():
    result = []
    for cid, meta in CATEGORIES.items():
        dirs = _kw_directions() if cid == "keywords" else _prompt_directions()
        cat = dict(meta)
        cat["direction_count"] = len(dirs)
        cat["item_count"] = sum(d["count"] for d in dirs)
        result.append(cat)
    return result


def _items(category: str, direction: str):
    if category not in CATEGORIES:
        return _err("未知类别: %s" % category)
    if not direction:
        return _err("缺少 direction 参数")

    if category == "keywords":
        res = kv.get_keywords(direction)
        if "error" in res:
            return _err(res["error"])
        locked = _kw_locked(direction)
        return _ok({
            "category": category,
            "id": direction,
            "name": res["name"],
            "description": res.get("description", ""),
            "is_role_profile": locked,
            "locked": locked,
            "items": res["keywords"],
            "preset_count": res.get("preset_count", 0),
            "auto_learned_count": res.get("auto_learned_count", 0),
        })

    vault = _load_prompts()
    d = vault.get("directions", {}).get(direction)
    if d is None:
        return _err("方向 '%s' 不存在" % direction)
    return _ok({
        "category": category,
        "id": direction,
        "name": d.get("name", direction),
        "description": d.get("description", ""),
        "is_role_profile": False,
        "locked": False,
        "items": list(d.get("prompts", [])),
    })


# ============================================================
# 写操作
# ============================================================

def _add(category: str, direction: str, item: str):
    if category not in CATEGORIES:
        return _err("未知类别: %s" % category)
    item = item.strip() if isinstance(item, str) else ""
    if not item:
        return _err("内容不能为空")

    if category == "keywords":
        if _kw_locked(direction):
            return _err("角色画像方向只读：请修改 config 下的 yaml 后重新导入")
        res = kv.add_keyword(direction, item)
        if "error" in res:
            return _err(res["error"])
        if res.get("status") == "exists":
            return _err("关键词 '%s' 已存在" % item)
        return _ok({"status": "added", "item": item})

    vault = _load_prompts()
    d = vault.get("directions", {}).get(direction)
    if d is None:
        return _err("方向 '%s' 不存在" % direction)
    prompts = d.setdefault("prompts", [])
    if item in prompts:
        return _err("该提示词已存在")
    prompts.append(item)
    _save_prompts(vault)
    return _ok({"status": "added", "item": item})


def _update_item(category: str, direction: str, old: str, new: str):
    if category not in CATEGORIES:
        return _err("未知类别: %s" % category)
    new = new.strip() if isinstance(new, str) else ""
    if not new:
        return _err("新内容不能为空")
    if old == new:
        return _ok({"status": "unchanged"})

    if category == "keywords":
        if _kw_locked(direction):
            return _err("角色画像方向只读：请修改 config 下的 yaml 后重新导入")
        res = kv.rename_keyword(direction, old, new)
        if "error" in res:
            return _err(res["error"])
        return _ok(res)

    vault = _load_prompts()
    d = vault.get("directions", {}).get(direction)
    if d is None:
        return _err("方向 '%s' 不存在" % direction)
    prompts = d.setdefault("prompts", [])
    if old not in prompts:
        return _err("原内容不存在（可能已被修改），请刷新后重试")
    if new in prompts:
        return _err("该提示词已存在")
    prompts[prompts.index(old)] = new
    _save_prompts(vault)
    return _ok({"status": "updated"})


def _delete_item(category: str, direction: str, item: str):
    if category not in CATEGORIES:
        return _err("未知类别: %s" % category)

    if category == "keywords":
        if _kw_locked(direction):
            return _err("角色画像方向只读：请修改 config 下的 yaml 后重新导入")
        res = kv.remove_keyword(direction, item)
        if "error" in res:
            return _err(res["error"])
        if res.get("status") != "removed":
            return _err("关键词不存在（可能已被删除），请刷新后重试")
        return _ok({"status": "removed"})

    vault = _load_prompts()
    d = vault.get("directions", {}).get(direction)
    if d is None:
        return _err("方向 '%s' 不存在" % direction)
    prompts = d.setdefault("prompts", [])
    if item not in prompts:
        return _err("提示词不存在（可能已被删除），请刷新后重试")
    prompts.remove(item)
    _save_prompts(vault)
    return _ok({"status": "removed"})


def _validate_new_direction_id(category: str, direction_id: str):
    direction_id = direction_id.strip() if isinstance(direction_id, str) else ""
    if not DIRECTION_ID_RE.match(direction_id):
        return None, "方向 ID 只能由字母/数字/下划线/连字符组成，以字母开头，最多 41 字符"
    if category == "keywords" and direction_id.startswith("role_"):
        return None, "role_ 前缀保留给角色画像方向"
    return direction_id, None


def _new_direction(category: str, direction_id: str, name: str, description: str):
    if category not in CATEGORIES:
        return _err("未知类别: %s" % category)
    direction_id, id_err = _validate_new_direction_id(category, direction_id)
    if id_err:
        return _err(id_err)
    name = name.strip() if isinstance(name, str) else ""
    if not name:
        return _err("方向名称不能为空")
    description = description.strip() if isinstance(description, str) else ""

    if category == "keywords":
        res = kv.add_direction(direction_id, name, description)
        if "error" in res:
            return _err(res["error"])
        return _ok(res)

    vault = _load_prompts()
    if direction_id in vault.get("directions", {}):
        return _err("方向 '%s' 已存在" % direction_id)
    vault.setdefault("directions", {})[direction_id] = {
        "name": name,
        "description": description,
        "prompts": [],
    }
    _save_prompts(vault)
    return _ok({"status": "created", "direction_id": direction_id, "name": name})


def _update_direction(category: str, direction_id: str, name, description):
    if category not in CATEGORIES:
        return _err("未知类别: %s" % category)

    if category == "keywords":
        if _kw_locked(direction_id):
            return _err("角色画像方向只读：请修改 config 下的 yaml 后重新导入")
        res = kv.update_direction(direction_id, name, description)
        if "error" in res:
            return _err(res["error"])
        return _ok(res)

    vault = _load_prompts()
    d = vault.get("directions", {}).get(direction_id)
    if d is None:
        return _err("方向 '%s' 不存在" % direction_id)
    if name is not None:
        name = name.strip() if isinstance(name, str) else ""
        if not name:
            return _err("方向名称不能为空")
        d["name"] = name
    if description is not None:
        d["description"] = description.strip() if isinstance(description, str) else ""
    _save_prompts(vault)
    return _ok({"status": "updated"})


def _delete_direction(category: str, direction_id: str):
    if category not in CATEGORIES:
        return _err("未知类别: %s" % category)

    if category == "keywords":
        if _kw_locked(direction_id):
            return _err("角色画像方向只读：请修改 config 下的 yaml 后重新导入")
        res = kv.remove_direction(direction_id)
        if "error" in res:
            return _err(res["error"])
        return _ok({"status": "removed", "direction_id": direction_id})

    vault = _load_prompts()
    if direction_id not in vault.get("directions", {}):
        return _err("方向 '%s' 不存在" % direction_id)
    del vault["directions"][direction_id]
    _save_prompts(vault)
    return _ok({"status": "removed", "direction_id": direction_id})


def _auto_learn(direction: str, text: str):
    if not direction:
        return _err("请选择目标方向")
    if _kw_locked(direction):
        return _err("角色画像方向只读：请修改 config 下的 yaml 后重新导入")
    if direction not in kv.load_vault().get("directions", {}):
        return _err("方向 '%s' 不存在" % direction)
    text = text if isinstance(text, str) else ""
    if not text.strip():
        return _err("请粘贴日志文本")
    res = kv.auto_learn(text, direction)
    if res.get("message"):
        return _ok({"learned": [], "candidate_count": 0,
                    "direction": direction, "message": res["message"]})
    return _ok({
        "learned": res.get("learned", []),
        "candidate_count": len(res.get("candidates", [])),
        "direction": direction,
    })


def _import_roles():
    res = kv.generate_directions_from_roles()
    if "error" in res:
        return _err(res["error"])
    return _ok(res)


# ============================================================
# 路由分发
# ============================================================

def api_get(route: str, params: dict = None):
    params = params or {}
    with _LOCK:
        if route == "categories":
            return _ok({"categories": _categories()})
        if route == "directions":
            category = params.get("category", "")
            if category not in CATEGORIES:
                return _err("未知类别: %s" % category)
            dirs = _kw_directions() if category == "keywords" else _prompt_directions()
            return _ok({"category": category, "directions": dirs})
        if route == "items":
            return _items(params.get("category", ""), params.get("direction", ""))
        return None


def api_post(route: str, body: dict = None):
    body = body or {}
    with _LOCK:
        if route == "add":
            return _add(body.get("category", ""), body.get("direction", ""), body.get("item", ""))
        if route == "update-item":
            return _update_item(body.get("category", ""), body.get("direction", ""),
                                body.get("old", ""), body.get("new", ""))
        if route == "delete-item":
            return _delete_item(body.get("category", ""), body.get("direction", ""),
                                body.get("item", ""))
        if route == "new-direction":
            return _new_direction(body.get("category", ""), body.get("id", ""),
                                  body.get("name", ""), body.get("description", ""))
        if route == "update-direction":
            return _update_direction(body.get("category", ""), body.get("id", ""),
                                     body.get("name"), body.get("description"))
        if route == "delete-direction":
            return _delete_direction(body.get("category", ""), body.get("id", ""))
        if route == "auto-learn":
            return _auto_learn(body.get("direction", ""), body.get("text", ""))
        if route == "import-roles":
            return _import_roles()
        return None


if __name__ == "__main__":
    print(json.dumps(_categories(), ensure_ascii=False, indent=2))
