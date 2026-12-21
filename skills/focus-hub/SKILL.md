---
name: focus-hub
description: 通用「常用文档/目录/服务」聚合看板 skill。当用户需要一个固定入口集中查看反复使用的核心文档（手册、报告、知识库）、常用目录、服务端口 URL 时使用。全 config 驱动：传入 JSON 配置即可实例化一个专属 Hub，零业务硬编码。适用于「把散落的固定手册做成一个可一键打开、按主题分组、条目化管理的看板」场景。
---

# Focus Hub — 通用聚合看板

把「反复查看的核心文档 + 常用目录 + 服务 URL + SSH 服务器」聚合到一个本地 Web 看板。**完全由 config 驱动**：`hub.py` 不含任何业务逻辑，换一个项目 = 换一份 config JSON。

## 设计要点

- **零硬编码**：库根、主题分组顺序、目录/URL/SSH 卡片、端口、标题、置顶文档全部由 config JSON 决定。
- **文档库 = junction 软链目录**：`library_root` 下的每个子目录 = 一个主题，主题下每个子目录 = 一条文档，文档内文件 = 可点击条目。源文件不动，用 `mklink /J` 只链接「精选核心文档」。
- **md 就地渲染**（零依赖 JS markdown 解析），html 则新标签/默认程序打开。
- **单文件后端**：标准库 `http.server.ThreadingHTTPServer`，零第三方依赖，秒启动。

## 用法

```bash
# 启动（自动开浏览器）
python <skill-dir>/assets/hub.py start --config <config.json>

# 指定端口 / 不开浏览器
python <skill-dir>/assets/hub.py start --config <config.json> --port=8778 --no-browser

# 停止 / 状态
python <skill-dir>/assets/hub.py stop   --config <config.json>
python <skill-dir>/assets/hub.py status --config <config.json>
```

Windows 全局 skill 路径示例：

```
python C:/Users/<user>/.claude/skills/focus-hub/assets/hub.py start --config <config.json>
```

## 配置模板

见 `assets/config.example.json`。核心字段：

| 字段 | 说明 |
|------|------|
| `title` | 看板标题 |
| `port` | 监听端口 |
| `library_root` | 文档库扫描根（junction 库目录） |
| `theme_order` | 主题显示顺序（子目录名列表，未列出的排最后） |
| `featured` | 顶部「常用速览」置顶文档（`relpath` + `name` + `desc`） |
| `cards.dirs` | 目录卡片（`name` + `path`，点击开资源管理器） |
| `cards.urls` | 服务 URL 卡片（`name` + `url`，点击开浏览器新标签） |
| `cards.ssh` | 服务器卡片（`name` + `command`，只读 + 一键复制 SSH 命令） |

## 实例化一个新项目

1. 复制 `config.example.json` 为项目自己的 `_hub_config.json`，改标题/端口/库根/卡片。
2. 建 junction 库目录（`mklink /J <主题>/<名> <源目录>`）。
3. 写一个 `start_xxx_hub.bat`：`python <skill-dir>\assets\hub.py start --config <项目配置.json>`，双击即用。
4. （可选）桌面快捷方式指向该 `.bat`。

## 参考实现

- 同类 Hub 先例：`cc-hub`（8767）、`bug-hub`（8777），本 skill 为精简通用版。
- 首个实例：ENG_AI RAGFlow 运维 Hub（端口 8778），配置见 ENG_AI `experiments/analysis_reports/21_RAGFlow运维经验手册/_hub_config.json`。
