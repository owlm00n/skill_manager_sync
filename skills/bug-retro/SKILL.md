---
name: bug-retro
description: >
  Bug 技术复盘 Skill — 将新 Bug 的排查过程与已有 10-case 知识库进行模式匹配，
  输出结构化复盘案例（11 字段 + 第一人称叙述），并自动更新知识库。
  适用于 USB/Type-C/PD/充电/MUSB 驱动的 Bug 深度分析。
---

# Bug-Retro: Bug 技术复盘 Skill

## 1. 技能定位

将一次 Bug 处理过程（从接 Bug 到关闭）转化为结构化的技术复盘产物，并与已有知识库进行模式匹配，形成可积累、可检索的组织知识。

## 2. 触发方式

用户说"复盘这个 bug"并提供 Bug ID 时触发。也可手动 `/bug-retro <bug_id>`。

## 3. 工作流

### Step 1 — 数据采集

1. 用户提供 Bug ID 或 Bug URL
2. 调用 `bug-core` Skill 的 `fetch_bug_detail()` 拉取：标题/描述/组件/状态/分派人/评论/变更历史/创建与关闭时间
3. 如涉及代码修改，用 `git log --grep=<bug_id>` 搜索相关 commit

### Step 2 — 筛选判断

对候选 Bug 做三问：
- ☐ 根因是否落在协议/时序/寄存器/硬件链路层？（不是改配置就好的）
- ☐ 是否有量化影响面？（挡节点/持续多久/涉及范围）
- ☐ 我的 comment 数是否远超该 Bug 平均值？

三项全 ☐ → 符合复盘条件，继续。任一项不满足 → 不算"深度案例"，可以简要记录但不出 11 字段。

### Step 3 — 模式匹配

将当前 Bug 的组件/关键字/现象与已有案例库进行匹配：

| 领域 | 匹配关键字 | 已有案例 |
|------|-----------|---------|
| PD 协议 | AmS, PS_RDY, Get_Sink_Cap, Soft/Hard Reset, SNK/SRC | #1, #2, #4, #8, #10 |
| Type-C CC/VBUS | sc27xx, VBUS notifier, CC interrupt, port->partner | #1, #2 |
| USB MUSB | MUSB_INTR_CONNECT, pullup, softconnect, RXCSR, DMA URB | #5, #6, #7, #9 |
| 充电管理 | vindpm, usb_limit, negotiated_limit_cur, suspend | #3, #4 |
| 内核调试 | SLUB, KASAN, double-free, sysdump, crash_tools | #6, #9 |

匹配到的领域告诉用户"这个 Bug 可能和 Case X 类似，建议先看 `knowledge/case_XXXXXXX.md`"。

### Step 4 — 生成案例文件

按 11 个固定字段生成案例文件，写入 `knowledge/case_{bug_id}.md`：

```
1. 案例名：（一句话现象）
2. 发生时间：（年-月；总处理时长）
3. 触发条件：（什么场景必现、什么场景偶发）
4. 影响面：（挡住哪个节点、持续多久、涉及多少客户或机型量级）
5. 关键现象链：（2-4 个关键信号，按发生顺序）
6. 排查路径：（试过哪些方案 → 每个方案错在哪 → 什么观察让我换维度）← 展开
7. 根因：（所在层 + 具体机制，一句话讲清）
8. 修复与验证：（改动点、验证手段、回归结果）
9. 可复用方法（这套定位套路换个模块怎么用）
10. 深度评级：代码级 / 寄存器级 / 配置级；1分钟 / 3分钟 / code-detail
11. 一句话价值（这个案例证明了什么能力）
```

### Step 5 — 生成复盘叙述

写第一人称口语复盘文件 `knowledge/retro_{bug_id}.md`：

- 无小标题、无"首先其次"
- 结构：现象 → 卡在哪 → 试了什么错了什么 → 转折点 → 怎么修的 → 结果
- 深度=代码级 → 3 分钟版；其余 → 1 分钟版

### Step 6 — 更新知识库

1. 更新 `knowledge/INDEX.md`：新增案例行，重算排序
2. 如有新领域，更新对应 `knowledge/wiki/*.md`
3. 如有新方法，追加到 `knowledge/methods.md`

## 4. 知识库结构

```
knowledge/
├── INDEX.md              # 案例总览 + 排序 + Top 3 理由
├── case_{bug_id}.md      # 每个案例的 11 字段结构化卡片
├── retro_{bug_id}.md     # 每个案例的第一人称复盘叙述
├── methods.md            # 可复用方法索引（10 种方法）
└── wiki/
    ├── pd.md             # USB PD 协议（AmS/PS_RDY/Get_Sink_Cap/PHY cold-boot）
    ├── typec.md          # Type-C CC/VBUS 中断（SC27XX 寄存器/VBUS-vs-CC 竞争）
    ├── usb.md            # USB MUSB（interrupt/softconnect/RXCSR/DMA/SLUB）
    ├── charge.md         # 充电管理（vindpm/usb_limit/negotiated_limit_cur）
    └── kernel.md         # Linux 内核调试（SLUB/sysdump/crash_tools/KASAN）
```

## 5. 快速查询

用户可以直接问：
- "pd 协议 xxx" → 自动读 `wiki/pd.md`
- "类似 case 2 的 bug" → 读 `case_3182714.md` 和 `retro_3182714.md`
- "排查中断竞争" → 读 `methods.md` 方法 1
- "有哪些快速方法" → 列出 `methods.md` 中所有方法

## 6. 已有案例速查（10 例）

| # | Bug ID | 一句话 |
|---|--------|--------|
| 1 | 2690774 | VBUS 通知抢跑 Type-C 中断 → 投屏失败 |
| 2 | 3182714 | VBUS 上升太快 → PD.PROT.SNK.09 AmS PS_RDY fail |
| 3 | 3291436 | 单位 bug 2000000→2000 → suspend 功耗 >25mW |
| 4 | 2810350 | CM-IC 限流提前 8ms → PD.PS.SNK.01 315ms fail |
| 5 | 2506294 | MUSB device mode MUSB_INTR_CONNECT glitch |
| 6 | 2458344 | reboot adb offline → MUSB pullup 状态竞争 (126d) |
| 7 | 2075345 | 4 字节 HID → RXCSR RxPktRdy → 鼠标冻结 |
| 8 | 2677390 | 无电池 9V PD 冷启动 → PHY 读错误 Hard Reset 死循环 |
| 9 | 2211730 | 40h OTG 插拔 → MUSB DMA URB double-free |
| 10 | 2757683 | EU cert Get_Sink_Cap REJECT → break 穿透 |

## 7. 输出位置约定

- 新案例文件：`D:/06_Project/bugdata/knowledge/case_{bug_id}.md`
- 新复盘叙述：`D:/06_Project/bugdata/knowledge/retro_{bug_id}.md`
- 更新后的索引：`D:/06_Project/bugdata/knowledge/INDEX.md`
- 更新后的 wiki：`D:/06_Project/bugdata/knowledge/wiki/{domain}.md`
- 更新后的方法：`D:/06_Project/bugdata/knowledge/methods.md`