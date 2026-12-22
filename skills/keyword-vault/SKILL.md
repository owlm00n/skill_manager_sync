---
name: keyword-vault
description: 统一关键词与 AI 提示词工作台 — 方向分类、跨方向复制篮、日志筛选、角色画像、自动学习、可视化 CRUD，支持独立服务与 bug-hub
version: "2.0"
tags: [keyword, prompt, knowledge-management, role-profile, debug, vault]
---

# Vault Workbench（关键词与 AI 提示词库）

用同一个页面框架管理两类独立数据：调试关键词与 AI 提示词。既是日志分析和协议解析的知识底座，也可作为通用提示词管理器使用。

## 触发条件

- 用户说"管理关键词"、"管理提示词"、"关键词收纳"、"添加关键词"、"新建方向"
- 用户说"从角色生成方向"、"更新关键词库"
- 用户上传角色配置文件
- 其他 skill（log-analyzer、protocol-parser）需要关键词数据时

## 统一工作台

- 一个三栏界面：方向列表、内容工作区、跨方向复制篮。
- 两类数据共享方向与条目交互，但存储、方向列表和复制篮互相独立。
- 调试关键词支持 5 种复制格式、Auto-Learn、角色画像只读与日志实验室。
- AI 提示词使用多行纯文本：第一行作为卡片标题，其余为正文；复制时以空行拼接。
- 所有修改直接写入本地 JSON，刷新后保留。

### 独立运行

```bash
python vault_server.py
# 默认 http://127.0.0.1:8781/ ，自动打开浏览器
# 不自动打开浏览器：python vault_server.py --no-browser
```

Windows 也可直接双击 `start_vault.cmd`。不要直接双击 `web/vault.html`：`file://` 页面无法访问本地 API，页面会显示启动引导。

8780 默认留给 Skills Sync Manager；如 8781 也被占用，可运行 `python vault_server.py --port 8782`。

### 在 bug-hub 中启用

启动 bug-hub 后进入侧栏 **Vault Workbench**。宿主直接服务 `web/vault.html` 并转发 `/api/vault/*`，无需另外启动独立服务，也不依赖 `~/.claude/skills` 的旧副本。

### 数据文件

| 文件 | 用途 |
|---|---|
| `keyword_vault.json` | 调试关键词与方向 |
| `prompt_vault.json` | AI 提示词与方向 |
| `config/*.yaml` | 角色画像来源；对应 `role_<stem>` 方向只读 |

## 核心概念

### 问题方向 (Direction)
一组相关关键词的集合，代表一类调试问题。例如：
- `protocol_timeout` — 协议超时相关的所有关键词
- `power_mismatch` — 功率/电压不匹配相关的所有关键词

### 关键词来源（双渠道）

| 来源 | 数量 | 说明 |
|------|:---:|------|
| 内置/自定义方向 | 9 个 | USB/PD 预设方向与维护中的自定义方向 |
| 角色画像自动生成 | 3 个 | 从 config/*.yaml 角色配置自动导入，只读 |

## 预设问题方向

| 方向ID | 名称 | 关键词 | 来源 |
|--------|------|:---:|------|
| protocol_timeout | 协议超时问题 | 21 | 内置异常模式库 |
| power_mismatch | 功率/电压不匹配 | 29 | 内置异常模式库 |
| enum_failure | USB 枚举失败 | 28 | 内置异常模式库 |
| connection_stability | 连接稳定性问题 | 31 | 内置异常模式库 |
| role_swap | 角色/方向切换问题 | 19 | 内置异常模式库 |
| thermal_throttle | 温度/热管理问题 | 19 | 内置异常模式库 |
| firmware_boot | 固件/启动问题 | 27 | 内置异常模式库 |
| dma_error | DMA传输异常 | 3 | 自定义方向 |
| pd_driver | PD Driver Log | 2 | 自定义方向 |
| role_pd_engineer | PD充电工程师关注点 | 19 | 角色画像 → PD工程师 |
| role_test_engineer | 测试工程师关注点 | 22 | 角色画像 → 测试工程师 |
| role_usb_engineer | USB驱动工程师关注点 | 24 | 角色画像 → USB工程师 |

**总计**: 12 个方向 / 244 个关键词

## 命令行用法

```bash
# 列出所有问题方向
python keyword_vault.py list

# 查看指定方向的关键词
python keyword_vault.py show protocol_timeout

# 搜索匹配的问题方向
python keyword_vault.py search "超时"

# 创建新方向
python keyword_vault.py new-direction dma_error "DMA传输异常" "DMA传输失败/数据损坏"

# 手动添加关键词
python keyword_vault.py add protocol_timeout "NEW_KW"

# 移除关键词
python keyword_vault.py remove protocol_timeout "OLD_KW"

# 从文本自动学习关键词
python keyword_vault.py learn "log内容" -d protocol_timeout

# 从角色配置文件重新生成方向（增量合并）
python keyword_vault.py generate-from-roles

# 导出为 viewer 格式
python keyword_vault.py export -o viewer_kw.json    # 保存到文件
python keyword_vault.py export --json               # 输出纯 JSON 到 stdout
```

## 自动学习

系统从用户输入的 log 内容中自动识别技术关键词：
- 全大写缩写（如 `VBUS`、`SRC_CAP`、`HARD_RESET`）
- 驼峰命名（如 `SenderResponseTimer`）
- 下划线命名（如 `pd_protocol`、`vbus_control`）
- 同一关键词出现 ≥2 次才会自动收纳

## 角色画像驱动

`generate-from-roles` 命令读取 `config/*.yaml` 中的角色画像，将每个角色的 `focus_keywords` 和 `concern_modules` 作为独立的问题方向导入关键词库。

- 增量合并：已存在的方向只追加新关键词，不覆盖
- 来源追溯：每个方向标注 `from_role` 字段，知道是从哪个角色来的
- 工作台与 API 均禁止直接修改角色画像方向；修改 YAML 后点击“重新导入角色”
- `role_swap` 是普通手工方向，不会因为 `role_` 前缀被误判为只读

## 被其他 Skill 使用

keyword-vault 是数据提供者，被以下 skill 消费：

```
keyword-vault ──export──→ log-analyzer (log_viewer_v2.py)
keyword-vault ──export──→ protocol-parser
keyword-vault ──export──→ code-generator
```

### 集成方式（三级降级）

```bash
# 方式1: 预生成 JSON（推荐，完全解耦）
python keyword_vault.py export -o viewer_kw.json
python log_viewer_v2.py log.txt --vault-json viewer_kw.json

# 方式2: 自动发现（同目录或 PYTHONPATH）
python log_viewer_v2.py log.txt

# 方式3: 无关键词也能跑（纯日志查看器模式）
```

## 验证

```bash
python tests/test_vault_api.py
python tests/test_vault_server.py
node tests/check_vault_ui.js
python -m py_compile keyword_vault.py vault_api.py vault_server.py
```

API 测试使用临时 JSON，不会污染真实词库。人工验收清单见 bug-hub 的 `tests/ACCEPTANCE.md`。

## 代码位置

- 关键词收纳: `keyword_vault.py`
- 统一 API: `vault_api.py`
- 独立服务: `vault_server.py`
- 工作台界面: `web/vault.html`
- 关键词数据: `keyword_vault.json`
- 提示词数据: `prompt_vault.json`
- 角色画像: `config/*.yaml`
