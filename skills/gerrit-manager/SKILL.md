---
name: gerrit-manager
description: >
  Gerrit 提交全流程管理 — commit message 规范 hook（Bug ID + 结构化字段）、
  pre-push 确认拦截、SSH 双域配置、git push 工作流、patch diff 下载。
  【核心】Gerrit Patch Set 心智模型 + New/Amend/Chain 更新决策树 + push 前硬门禁 +
  自学习机制（把每次 Gerrit 事故沉淀为规则）。
  覆盖从 Gerrit patch 拉取到本地 git commit 再到 Gerrit push 的完整链路。
  用户说"提交规范"、"Gerrit hook"、"SSH 配置"、"push 到 Gerrit"、"提交格式"、
  "拉patch"、"下载diff"、"gerrit patch"、"更新 patchset"、"amend 到 Gerrit"时触发。
version: 3.1.0
---

# Gerrit Manager — Gerrit 提交管理

## 概述

管理 Gerrit 代码提交的完整链路，包含九大功能：

| # | 功能 | 章节 |
|---|------|------|
| 1 | **Commit Message Hook** — 结构化模板 + Bug ID 校验 + Change-Id 自动生成 | 功能一 |
| 2 | **Pre-Push Hook** — push 前完整展示 commit 信息 + 交互式确认 | 功能二 |
| 3 | **SSH 双域配置** — `gerrit.unisoc.com`（内网）+ `exgerrit.unisoc.com`（外网） | 功能三 |
| 4 | **Push 工作流** — 正确的 Gerrit push 命令和分支映射 | 功能四 |
| 5 | **Gerrit Patch Set 心智模型** — Change-Id 路由 / PS 平行替换 / 父子关系 | **功能五（必读）** |
| 6 | **更新 Change 决策树** — New / Amend / Chain 三选一 | **功能六** |
| 7 | **全场景覆盖** — 干净工作区 / chain 更新 / rebase / 跨仓库 / 损坏工作树 / Gerrit 管理命令 | **功能七** |
| 8 | **Push 前硬门禁 + 自学习机制** — 11 项 checklist + 事故沉淀闭环 | **功能八** |
| 9 | **Bug 分支生命周期** — ABC 三分支删除触发 + 防遗忘嵌入机制 | 功能九 |

> **格式强制机制**：Gerrit 服务端 `sprd_commit_monitor` 机器人自动对不规范的 commit message 打 -2 拒绝。本 skill 的 hook 在客户端提前校验，确保 push 前格式就符合规范，避免被服务端拒绝。
>
> **⛔ 最重要的一节是「功能五」**：过去多次 Gerrit 事故（PS9/PS10 parent 错、PS11 被污染、误建 Change 1702819、2170 行全量 diff）**根因都是同一个——AI 对 Gerrit Patch Set 模型的错误理解**。任何涉及"更新已有 Change / 追加 commit / amend"的任务，**必须先读功能五和功能六，再动手**。跳过 → 大概率重犯。

## 何时使用

### 手动触发
- 用户说"配置 Gerrit 提交 hook"、"安装 commit-msg hook"
- 用户说"设置 SSH 双域"、"配置 Gerrit SSH"
- 用户说"push 到 Gerrit"、"提交代码到 Gerrit"
- 用户说"更新 patchset"、"amend 到 Gerrit"、"改一下之前那个 change"、"往 PS 上加"
- 用户说"提交格式不对"、"commit message 规范"
- 用户说"gerrit 环境配置"、"gerrit 初始化"
- 用户说"拉 Gerrit patch"、"下载 diff"、"废弃 change"、"查 patchset"

### 自动化联动
- 其他 skill 需要提交代码到 Gerrit → 通过描述触发 AI 判断并调用本 skill
- EAI 开发指南中的 Gerrit 提交流程 → 参考本 skill 的 hook 和 push 规范
- **任何"更新已有 Gerrit Change"的操作** → 强制先读功能五/六，再按功能八门禁执行

---

## 功能五：Gerrit Patch Set 心智模型（必读）

> 本节回答一个问题：**我把一个 commit push 到 `refs/for/<branch>`，Gerrit 会怎么处理它？**
> 答案决定了每一次"更新"操作的正确形态。不理解本节 = 必然犯错。

### 5.1 三个核心事实

**事实 1：Change-Id 是路由键，不是装饰。**

commit message 末尾的 `Change-Id: I...` 是 Gerrit 用来**判定"这笔提交属于哪个 Change"**的键：

| Change-Id | push 后 Gerrit 的行为 |
|-----------|----------------------|
| **已有**（该 Change 存在） | 落到该 Change，生成**新 Patch Set**（PS<N+1>），**替换**旧的 PS |
| **不存在**（Change 尚不存在） | **新建**一个 Change，成为它的 PS1 |

- `Change-Id` 由 commit-msg hook 自动生成，`git commit --amend` 会**保留原 message（含原 Change-Id）**。
- **推论**：amend 不改变 Change-Id → 更新的是同一个 Change。
- **事故对照**：某次本想更新 Change 1671397，却因 commit message 的 Change-Id 写错（用成了另一个），Gerrit 直接**新建了 Change 1702819**。→ 后来只能手动 abandon 1702819。

**事实 2：Patch Set 是「平行替换」，不是「线性叠加」。**

同一个 Change 的 PS1, PS2, ..., PS8, PS9 **全部是兄弟关系**，它们的父提交都指向**分支基准 BASE**（或是父 Change 的 tip）。Gerrit 展示的是 `PS<N> 相对 PS<N-1> 的 diff`，以及 `该 Change 相对目标分支的 net effect`。

```
❌ 错误理解（线性叠加）：
   BASE ← PS8 ← PS9 ← PS11       (PS11 是 PS8 的 child)

✅ 正确理解（平行替换）：
   BASE ← PS8
   BASE ← PS9
   BASE ← PS11                    (它们平级，都是 BASE 的直接 child，
                                  Gerrit 自动算 PS11 vs PS10 的增量 diff)
```

- **推论**：更新 patchset 时，新 commit 的 parent 必须 = **BASE**（独立 Change）或 **父 Change 的 tip**（链式 Change）。**绝不能把新 patchset 做成上一个 patchset 的 child**。
- **怎么做到 parent=BASE**：`git checkout <上一版 PS 的 commit> && 修改 && git commit --amend`。`amend` 保留被 amend commit 的 parent（即 BASE），所以新 commit 的 parent 仍是 BASE，Change-Id 也保持不变 —— 一次到位。
- **事故对照**：PS9/PS10 用纯 `commit-tree -p BASE` 构建、但 tree 处理错位，导致 Gerrit 看到"文件是全新创建"→ **2170 行全量 diff**而非 13 行增量。**症状**：`git diff --stat BASE..HEAD` 显示的改动量远比你想改的大 → 立即停下排查 parent/tree。

**事实 3：一笔 commit = 一个 Change。**

Gerrit 里「Change」的粒度是 **commit**，不是一个 branch 或一组文件。

- push 一笔 commit → 一个 Change（一个 Change-Id）
- push 两笔依次相连的 commit → **两个 Change**，彼此是父子依赖（child 的 parent = 第一笔 commit）

> **这就是用户纠正过的关键点**：*"不是所有的都是父提交 base，如果再提一笔比如 kernel 一笔、dts 一笔，那 dts 的父提交就是 kernel 的"* —— 链式场景下，第二笔的 parent **不是** BASE，而是第一笔 commit。

### 5.2 为什么 AI 容易错（心智模型缺口清单）

| 错误直觉 | 正确事实 |
|---------|---------|
| "更新 patchset = 在旧 patchset 上再叠一笔" | PS 是替换，不是叠加；parent 回到 BASE |
| "push 两笔 = 一个 Change 的两个文件" | 两笔 = 两个 Change，第二笔依赖第一笔 |
| "refs/heads/<branch> 和 refs/for/<branch> 差不多" | `refs/for/` 走评审（产生/更新 Change）；`refs/heads/` 直接合入（绕评审，通常禁止） |
| "`git commit --amend` 会改历史、危险" | amend 只是新建一个 commit 对象替换 HEAD，parent 不变、Change-Id 保留，是最安全的"更新 patchset"手段 |
| "diff 这么大一定是改动多" | 大 diff 往往是 parent/tree 错位，不是改动多 |

### 5.3 `git commit --amend` 到底做了什么（对象层）

```
执行前:  BASE ← C1 (Change-Id=Iabc, 内容=X)
改动文件后执行 git commit --amend:
   ├─ 新建一个 tree 对象 T2 = 当前 index（C1 的 tree + 你的改动）
   ├─ 新建一个 commit 对象 C2: parent = C1.parent (= BASE), tree = T2, message = C1.message(含 Iabc)
   └─ HEAD 从 C1 移到 C2
执行后:  BASE ← C2 (Change-Id=Iabc, 内容=X+改动)        C1 仍在 reflog 里，可找回
```

**要点**：`C2.parent = C1.parent = BASE`。这就是"平行替换"在对象层的体现。你**永远不需要**手动构造"PS 叠 PS"。

---

## 功能六：更新已有 Gerrit Change 的决策树

> 动手前先在这棵树上定位你的任务属于哪一类。定位错 = 整个操作错。

```
你要对「已有 Gerrit Change」做什么？
│
├─ A. 修正该 Change 里那笔 commit 的内容（同一逻辑改动，改 bug / 补字段 / 去污染）
│   → 【Amend 模式】替换同一个 Change 的 patchset
│     ✔ Change-Id 不变；parent 不变（仍是 BASE 或父 Change tip）
│     ✔ 步骤：checkout 上一版 PS → 改 → git commit --amend → push
│     ✘ 禁止：在旧 PS 上再 commit 一笔（会变成 child Change，见 B）
│     ✘ 禁止：用错的 Change-Id（会新建 Change，见 §5.1 事故）
│
├─ B. 在该 Change 之上「再追加一笔相关的独立改动」
│   （例：kernel 驱动一笔 + dts 一笔，两笔要一起评审）
│   → 【Chain 模式】产生新的第二个 Change，与第一个是父子依赖
│     ✔ 第二笔 = 新 commit、新 Change-Id；它的 parent = 第一笔 commit
│     ✔ 一次 push 同时更新/创建两个 Change
│     ✔ 步骤：checkout 第一笔 tip → 改 → git add → git commit（新 Change-Id）→ push
│     ⚠ 若之后改了第一笔，第二笔必须 rebase 到新第一笔（见 §7.2）
│
└─ C. 与该 Change 无关的全新改动
    → 【New Change】从最新 main 切分支，新 Change-Id
      步骤：fetch → reset main → 切分支 → 改 → commit → push
```

### 6.1 三种模式对照表

| 维度 | New Change | Amend（替换 PS） | Chain（追加第二笔） |
|------|-----------|-----------------|---------------------|
| 触发场景 | 全新改动 | 改进同一个 Change 的内容 | 在已有 Change 上加一笔相关 commit |
| commit 数量 | 1 | 1（替换旧的） | 2（第一笔沿用 + 新第二笔） |
| Change-Id | 新生成 | **保持不变**（amend 保留） | 第二笔 **新生成** |
| 新 commit 的 parent | BASE | BASE（= 被 amend 者的 parent） | 第一笔 commit（**不是 BASE**） |
| Gerrit 结果 | 新建 1 个 Change | 同一 Change 多一个 PS | 新建/更新 1 个 child Change |
| 关键命令 | `git checkout -b fix/x origin/main` ... `git commit` | `git commit --amend` | `git checkout <第一笔> && git commit` |

### 6.2 最常犯的错：把 A（Amend）当成 B（Chain）

用户最容易看到的后果是"我只改了一点，为什么 Gerrit 上是全量/新文件/多了一个 Change"。

| 你以为做了 | 实际发生 | 后果 |
|-----------|---------|------|
| 在 PS8 上再 `git commit` 一笔想更新 | 多了一笔 child commit → 新 Change-Id → **新 Change** | Gerrit 上冒出第二个 Change；PS8 没变 |
| Change-Id 写错后 amend | 路由到不存在的 Change-Id → **新 Change** | 冒出 Change 1702819 这类幽灵 Change |
| 从 main 重新全量覆盖文件再提交（未 amend） | 新 commit parent=BASE 但内容缺失/错位 | 2170 行"全量文件创建"式 diff |

> **一句话规则**：**"改进已有 Change" 永远是 Amend（`git commit --amend`，Change-Id 不变）；"加另一笔" 才是 Chain（新 Change-Id，parent=第一笔）。两者不可混。**

---

## 功能七：全场景覆盖（git / Gerrit 操作手册）

> 下列场景是"更新 Gerrit Change"时实际会遇到、但常规 push 文档不会讲的。逐项按需查用。

### 7.1 干净工作区标准流程（防污染）

**为什么**：脏工作区（有无关未提交改动）会通过 `git add -A` 或 `commit-tree HEAD^{tree}` 把无关文件卷进提交 → PS11 事故（`ums9632-...overlay.dtsi` 被误带进来）。

**标准流程（New 与 Amend 都先做这一步）**：

```bash
git -C <repo> fetch origin
git -C <repo> checkout <main或上一版PS-commit>     # 目标基准
git -C <repo> reset --hard <同上的 ref>              # 确保工作区 = 基准，无残留
git -C <repo> status --short                         # 必须为空；不为空先排查
# 然后再切分支 / 再编辑
```

**变更集合自检（关键）**：提交前 `git status --short` 只应出现**你计划改的那几个文件**。多出来的文件 → `git checkout <ref> -- <多余文件>` 或 `git restore` 剔除，禁止带着无关文件 commit。

### 7.2 链式 Change 更新（非交互 rebase）

**场景**：Change A（kernel 一笔）+ Change B（dts 一笔，parent=A）。现在要改 A，B 必须跟着动。

**环境约束**：Windows Git Bash **不支持 `git rebase -i` 交互式**。用非交互方式重建：

```bash
# 1. 回到 A 的 commit，amend
git checkout <A_commit>
# ... 编辑 ...
git add <A 相关文件>
git commit --amend            # → A' (parent=BASE, Change-Id(A) 不变)

# 2. 把 B 的内容重放到 A' 之上（用 cherry-pick 脚本化，避免交互 rebase）
git checkout <A'>
git cherry-pick <B_commit>    # → B (parent=A', Change-Id(B) 保留)
#  若冲突：解决后 git add && git cherry-pick --continue

# 3. 一次 push，两笔一起，更新两个 Change
git push <remote> HEAD:refs/for/<branch>
```

> 若 B 的 Change-Id 在 cherry-pick 中丢失，手动在 message 补回原 `Change-Id: I...`（否则会新建 Change）。
> 校验：`git log --oneline --graph -5` 应为 `BASE ← A' ← B`。B 的 parent = A'，**不是 BASE**。

### 7.3 main 前进后 rebase patchset

**场景**：你的 Change 还开着，但 `origin/<main>` 已经前进了几个 commit，需要把 patchset 重挂到新 BASE。

```bash
git fetch origin
git checkout <你的PS-commit>
git rebase origin/<main>       # 非交互，把当前 commit 重放到新 BASE 上
#  冲突时解决后 git add && git rebase --continue
# Change-Id 保留 → push 后仍是同一 Change 的新 PS
git push <remote> HEAD:refs/for/<branch>
```

**校验**：`git log --oneline --graph -3` 应显示你的 commit 的 parent = `origin/<main>`。

### 7.4 从其他仓库/分支搬运代码（cherry-pick）

**场景**：把 A 仓库（如 `unisoc-modules`）某 commit 的改法搬到 B 仓库（如 `kernel/linux`）。这是 Vsim OCP 工作的实际形态。

```bash
# 在目标仓库内
git -C <目标repo> fetch <源repo 或 patch>
git -C <目标repo> cherry-pick <源commit>
#  若无共同历史（跨仓库），cherry-pick 可能冲突多 → 改用 patch 方式：
#    git -C <源repo> format-patch -1 <commit> -o /tmp/
#    git -C <目标repo> am /tmp/0001-*.patch
```

**注意**：跨仓库 cherry-pick **不沿用**源 commit 的 Change-Id（目标仓库是另一个 Gerrit 项目，需新 Change-Id）。处理：`git commit --amend` 后删掉旧 Change-Id 行，让 commit-msg hook 重新生成；或显式改分支把目标 Change-Id 补入。

### 7.5 工作树损坏 → 纯 object 数据库操作

**场景**：Windows 保留文件名（`aux.c`、`con.c`）或超长路径导致 `git reset --hard` / `checkout` / `worktree add` 全部失败（PS10 实际遭遇）。

**核心**：完全绕过工作树，直接操作 `.git/objects`：

```bash
GIT="git --git-dir=<repo>/.git"

# 1. 写入 blob（不依赖工作区文件存在）
git --git-dir=<repo>/.git hash-object -w /tmp/corrected_file.c      # → blob

# 2. 以目标 parent 的树加载 index
git --git-dir=<repo>/.git read-tree <parent_commit>

# 3. 把 blob 注册到目标路径
git --git-dir=<repo>/.git update-index --add --cacheinfo 100644,<blob>,<path>

# 4. 生成 tree / commit
git --git-dir=<repo>/.git write-tree                                # → tree
git --git-dir=<repo>/.git commit-tree <tree> -p <parent_commit> -F /tmp/msg.txt   # → commit

# 5. 只移动 HEAD，不碰工作树
git --git-dir=<repo>/.git reset --soft <commit>
```

**⛔ PS10 事故教训**：`read-tree` 和 `commit-tree -p` 都传了 BASE 而非目标 parent，且 tree 错位 → 与 PS9 同款全量 diff。**纯 object 流水线因绕过心智模型最易错**，必须外加交叉核对：

```bash
# 交叉核对：目标 parent 必须 = Gerrit 上当前 patchset revision
ssh -p 29418 <user>@gerrit.unisoc.com gerrit query --format JSON --patch-sets \
    --current-patch-set change:<CHANGE_ID> | <解析出 revision>
# 强制：read-tree 的 hash == 该 revision，commit-tree -p 的 hash == 该 revision
```

### 7.6 Detached HEAD 操作

`git commit-tree`、`git checkout <hash>` 后都在游离头（`HEAD`）。**游离头上不能直接长期开发**，但用于"构建单个 patchset commit 再 push"是合法的。

```bash
git rev-parse --abbrev-ref HEAD       # 返回 "HEAD" 即 detached
# 若只是构建 commit 后 push：直接 git push <remote> HEAD:refs/for/<branch> 即可
# 若要继续开发：git checkout -b fix/xxx（把当前 commit 挂到分支上）
```

### 7.7 Gerrit SSH 管理命令

```bash
# 查 Change 的所有 patch set（含每版 revision commit）
ssh -p 29418 <user>@gerrit.unisoc.com gerrit query --format JSON --patch-sets change:<ID>
#   → 输出每个 patchset 的 number + revision(commit hash) + createdOn

# 查当前 patch set
ssh -p 29418 <user>@gerrit.unisoc.com gerrit query --format JSON --current-patch-set change:<ID>

# 废弃误建的 Change（事故善后：Change 1702819）
ssh -p 29418 <user>@gerrit.unisoc.com gerrit review <ID>,<PS> --abandon --message "duplicate/误建"
#   restore：--restore

# 搜索相似仓库名 / 列项目
ssh -p 29418 <user>@gerrit.unisoc.com gerrit ls-projects | grep <关键词>
```

> Windows Git Bash 下 `ssh` 的 `TEMP` 路径若含空格会报错：先 `export TEMP=/tmp` 再执行；gerrit 命令参数用引号整体包裹。

### 7.8 删除 Change 中的一笔 commit / 整条废弃

| 目标 | 做法 |
|------|------|
| 链式 Change 里去掉 B（只留 A） | `git checkout <A>` → push（只推 A）。B 的 Change 需在 Gerrit `--abandon` |
| 整个 Change 不要了 | `git push <remote> <空>` 后再 `gerrit review <ID>,<PS> --abandon`；或直接 abandon |
| Change 已合入后想再改 | 不能改，必须新建 Change（新 Change-Id）；或 revert 后新建 Change |

---

## 功能八：Push 前硬门禁 + 自学习机制

### 8.1 Push 前 11 项硬门禁（违反任一 → 禁止 push）

> 这套门禁把功能五/六/七的规则落成可执行检查。**push 前逐项确认，任一不过就修，不允许"边推边看"**。

| # | 阶段 | 检查项 | 命令 | 失败处理 |
|---|------|--------|------|---------|
| 0a | 准备 | 查 Bugzilla 确认平台 + 基线分支 | REST `cf_base_on_ver` | 分支不确定？禁止 checkout |
| 0b | 准备 | 分支名规范 `fix/Bug{id}-{描述}` | — | 不规范？重建分支 |
| 1 | 准备 | 工作区干净（只含计划改动） | `git status --short` | 有无关文件？先剔除（§7.1） |
| 2 | 准备 | 本地 main 最新 | `git fetch && git log --oneline -1 origin/<main>` | 落后？先 pull |
| 3 | 分支 | New：从最新 main 切 | `git checkout -b <名> origin/<main>` | — |
| 4 | 分支 | Amend：checkout 上一版 PS（parent 自动=BASE） | `git checkout <上一版 PS>` + `git commit --amend` | ⛔ 禁止从 main 全量覆盖后 commit |
| 5 | 分支 | 当前在预期分支/游离头 | `git rev-parse --abbrev-ref HEAD` | — |
| 6 | 开发 | 改动量合理 | `git diff --stat <BASE>..HEAD` | 远超预期（如 2000 行 vs 10 行）？排查 parent/tree |
| 7 | 开发 | `git add` 指定文件，禁 `-A` | `git add <具体路径>` | 误加？`git reset HEAD <file>` |
| 8 | 提交 | commit message 单行规范 + Change-Id 正确 | `git log -1` | Change-Id 错？会新建 Change，改回 |
| 9 | **提交** | **父提交关系正确** | `git log --oneline --graph -5` | ⛔ 独立 Change：BASE 与 HEAD 之间应恰好 1 个 commit；链式：应恰好 N 个。不对？reset 重做 |
| 10 | 推送 | diff 量展示给用户确认 | `git diff --stat origin/<main>..HEAD` | 用户不确认？不 push |
| 11 | 推送 | push 到 `refs/for/`，禁 `--force` | `git push <remote> HEAD:refs/for/<branch>` | — |

**三条铁律（展开版）**：

```
⛔ 改进同一个 Change → 一律 git commit --amend（Change-Id 不变，parent=BASE）
⛔ 追加另一笔 commit → 新 Change-Id，parent = 第一笔（不是 BASE）；绝不把 PS 做成 PS 的 child
⛔ push 前必须 git log --oneline --graph -5 + git diff --stat BASE..HEAD 双重核对
   diff 量异常 / commit 数不对 → 停下排查，禁止 push
```

### 8.2 自学习机制：把每次事故沉淀为规则

> **设计目的**：AI 没有稳定的长期记忆，多个 session 之间不会自动"吸取上次教训"。本机制让每次 Gerrit 事故都**当场捕获 → 归因 → 写入持久规则 → 下次 push 前作为门禁自查**，形成闭环。

#### 8.2.1 触发时机（什么时候必须检查并补充遗漏场景）

| # | 触发信号（何时捕获） | 归属类型 | 动作 |
|---|---------------------|---------|------|
| 1 | **用户指出分析/操作错误**："为什么…""怎么又…""这是哪里冒出的""我说的是…""不是让你…" | 操作缺口 / 心智缺口 | **立即**记录该错误 + 根因；对照本次任务判断 skill 缺了哪条，补进功能五/六/七 |
| 2 | push 失败 或 `sprd_commit_monitor -2` | 格式 / 环境缺口 | 记录失败命令 + 报错 + 解法 |
| 3 | `git diff --stat` 量或文件数与预期**明显不符** | 心智缺口（parent/tree 错位） | 记录症状（如"2170 行全量"）→ 补入"症状识别" |
| 4 | Gerrit 上出现**非预期的** Change 数 / PS 数（本应 1 个 Change 变成 2 个） | 心智缺口（Change-Id / chain 误用） | 记录 + 补入决策树反例 |
| 5 | 用户问"为什么这样做 / 这一步是干嘛" | 心智模型未讲清 | 补入功能五的"错误直觉对照表" |
| 6 | 一个**全新场景首次成功**（如首次跨仓库搬运、首次 rebase patchset） | 场景缺口 | 记录正确流程到 §7，下次可直接查 |
| 7 | 用户说"沉淀 / 记住 / 总结经验 / 这个经验需要留下来" | 显式指令 | 走完整捕获流程（8.2.2） |
| 8 | **本次任务结束**，且过程中出现过任何一次返工/纠正 | 复盘 | 哪怕用户没说，也检查是否有可沉淀项 |

> **核心判断**：只要用户**指出我做错了**，就默认这是"skill 遗漏了某个场景"的证据——先去查功能五/六/七是否覆盖该场景，没覆盖就补；覆盖了但 AI 仍犯错，则说明措辞不够强（门禁化、加反例）。

#### 8.2.2 捕获流程（五步闭环）

```
① 捕获  记录：任务目标 / 我实际做的 / 错在哪 / 用户原话
         ↓
② 归因  三选一（可多选）：
        - 心智缺口：AI 对 PS 模型的理解错 → 补功能五（对照表 / 对象层解释）
        - 决策缺口：走错模式（A误成B等）→ 补功能六（决策树反例）
        - 操作缺口：命令/流程错 → 补功能七（场景手册）
        - 门禁缺口：检查项缺失/不够硬 → 补功能八 §8.1
         ↓
③ 落盘  在 references/lessons_learned.md 追加一条结构化记录（模板见 8.2.3）
         ↓
④ 提升  若该教训可泛化（不止一次/不属于单次个案）→ 提升为 SKILL.md 的决策树条目、
        门禁条目、或症状识别项；在 lessons 记录末尾标 [已提升: YYYY-MM-DD]
         ↓
⑤ 复用  下次 push 前，§8.1 门禁 + 自查"是否命中 lessons_learned 中某条已知事故模式？"
```

#### 8.2.3 lessons_learned.md 记录模板

在 `references/lessons_learned.md` 追加（append-only，永不删改旧条目）：

```markdown
## [YYYY-MM-DD] <一句话事故名>
- **任务目标**：...
- **实际做的**：...
- **错误/症状**：... （附关键命令输出，如 diff --stat 行数）
- **用户原话**："..."
- **根因归类**：心智缺口 / 决策缺口 / 操作缺口 / 门禁缺口
- **正确做法**：...
- **已提升到 SKILL.md**：[ ] 否 / [x] 是（章节：功能X §Y，日期）
```

### 8.3 AI 自查清单（每次 push 前最后过一遍）

```
┌──────────────────────────────────────────────────────────────┐
│  GERRIT PUSH 心智自检 (MENTAL MODEL GATE)                    │
│                                                              │
│  ☐ 我知道这笔 commit 的 Change-Id 会路由到哪个 Change 吗？     │
│      （是"更新已有 Change" → 该 Change-Id 必须与其一致）       │
│  ☐ 我做的是 Amend（替换）还是 Chain（追加）？选对了吗？        │
│  ☐ 独立 Change：BASE..HEAD 之间是否恰好 1 个 commit？          │
│      链式 Change：是否恰好 N 个且 parent 依次相连？            │
│  ☐ git diff --stat BASE..HEAD 的量和预期一致吗？               │
│  ☐ 工作区是否只含我计划的文件（无无关污染）？                  │
│  ☐ 是否命中 references/lessons_learned.md 里某条已知事故模式？ │
│                                                              │
│  ⛔ 任一存疑 → 停下，回功能五～七查证，禁止"先推了再看"        │
└──────────────────────────────────────────────────────────────┘
```

---

## 功能九：Bug 分支生命周期管理

> **为什么需要这一节**：`fix/Bug{id}-desc` 短命分支"合入即删"是分支卫生的基本要求，但 AI 没有跨 session 记忆——纯靠"记得清理"一定会忘。本节把清理动作**嵌入到已有工作流**，让它在 AI 本来就会执行的步骤里自然发生，而不是靠自觉。

### 9.1 ABC 三种删除触发

| 触发 | 条件 | 操作 | 询问用户 |
|------|------|------|---------|
| **A** | Gerrit Change 状态 = `MERGED` | 列出该 Change 关联的 `fix/Bug{id}-*` 分支 → 逐个确认删除 | ✅ 必须 |
| **B** | Bugzilla Bug 状态 = `CLOSED` / `VERIFIED` | 搜索所有已拉取仓库中 `fix/Bug{id}-*` → 逐一确认 | ✅ 必须 |
| **C** | 用户手动触发（"清理分支" / "删掉那个分支"） | `git branch --list 'fix/*'` → 查 Gerrit / Bugzilla 状态 → 逐项确认 | ✅ 必须 |

**⛔ 绝对禁止自动删除**：三条触发都必须在用户确认后执行。删除分支是**不可逆**操作（重置未合入的本地 commit 会丢改动），AI 永远不替用户做这个决定。即使状态全部满足 §9.4 的"✅ 可删除"，也要先列出清单、给建议、等用户点头。

### 9.2 防遗忘机制：事件驱动嵌入

AA 的记忆只存在于当前 session，换会话即失忆。因此分支清理**不靠自觉**，而是挂到下面这些 AI 本来就会执行的节点上：

| 嵌入点 | 触发频率 | 动作 | 可靠性 |
|--------|---------|------|--------|
| **Push 成功后** | 每次 push | 顺带 `git branch --list 'fix/*'`，提示已合入的分支（§9.3 步骤 1-3） | ⭐⭐⭐ 最高 |
| **打开 Bug 工作区时** | 每次 bug-workspace | 扫描该 Bug 关联的 stale 分支 | ⭐⭐⭐ 高 |
| **新建分支之前** | 每次 `git checkout -b fix/*` | 列出现有 `fix/*`，提示是否先清理 | ⭐⭐ 中 |
| **SessionStart hook** | 每次 fixbug 会话 | 若 `branch_audit.py` 已配置，打印待清理分支提醒 | ⭐⭐ 中 |

> 前三项是**文档内嵌入**（写进功能四 Phase 5 与 bug-workspace 流程），无需额外脚本即可生效。第四项依赖 SessionStart hook 扩展（见 §9.5，可选增强）。

### 9.3 分支清理操作步骤

```bash
# 1. 列出本地所有 fix/ 分支及其最后提交
git branch --list 'fix/*' -v

# 2. 查询该分支是否已合入 main（本地判断，无需联网）
git branch --merged main --list 'fix/*'      # 已合入的
git branch --no-merged main --list 'fix/*'   # 未合入的（保留）

# 3. 查询 Gerrit Change 状态（确认 MERGED / ABANDONED）
ssh -p 29418 xianjun.zeng@gerrit.unisoc.com \
    gerrit query "branch:<branch> status:merged" --format JSON | head -20

# 4. 删除分支
git branch -d <branch>      # 安全删除：仅当已完全合入才成功，未合入会报错拒绝
git branch -D <branch>      # 强制删除：仅在用户明确确认"放弃未合入改动"后使用
```

**顺序原则**：先 `-d`（安全的），失败说明有未合入 commit，此时**停下来问用户**是否真要 `-D`，不要直接升级为强制删除。

### 9.4 分支状态速查表

| 分支相对 main | Change 状态 | Bug 状态 | 建议 |
|---------------|------------|---------|------|
| 已合入 | `MERGED` | `CLOSED` / `VERIFIED` | ✅ 可删除（仍需用户确认） |
| 已合入 | `MERGED` | `OPEN` | ⚠️ 暂留（可能还要追加 patchset） |
| 已合入 | `ABANDONED` | — | 🔶 用户确认后删除 |
| 未合入 | `NEW` / `REVIEWING` | — | ❌ 保留（改动尚未进主分支） |
| 未合入 | — | — | ❌ 保留（有本地未推送 commit） |

**核心判据**：只有"分支已合入 main **且** Gerrit Change = MERGED **且** Bug 已关闭"才进入"可删除"区间，三条件缺一不可。其余一律默认保留 + 提示用户。

### 9.5 可选增强：SessionStart hook 分支审计

若希望每次 fixbug 会话开始自动提示待清理分支，可扩展 `C:/Users/xianjun.zeng/.claude/tools/session-hook.py`，在 `start` 分支加入对 `branch_audit.py` 的调用（扫描 `F:\05_Code\*\*` 下各仓库的 `fix/*` 分支，输出已合入但未删除的清单）。**该增强为可选**，未配置时 §9.2 前三项嵌入点仍独立生效。

---

## 功能一：Commit Message Hook

### Hook 概述

单文件 POSIX sh 脚本，部署为 `.git/hooks/commit-msg`，**完全替代**标准 Gerrit commit-msg hook。

**三种工作模式：**

| 模式 | 触发条件 | 行为 |
|------|---------|------|
| **模板模式** | 提交信息为空（只有注释） | 生成完整结构化模板，预填 Bug ID（从分支名提取） |
| **校验模式** | 提交信息非空 | 7 项强制校验 + 2 项警告 |
| **跳过模式** | merge/squash/amend | 只添加 Change-Id + trailer，跳过校验 |

### Commit Message 格式

```
Bug #<7位数字> <project>: <tag>: <描述>

[root cause  ]:<填入根本原因>
[changes     ]:<填入改动内容>
[side effects]:<填入副作用，无则填 no>
[self test   ]:<自测结果，yes/no>
[download normally]:<下载是否正常，yes/no/NA>
[power on/off normally]:<开关机是否正常，yes/no/NA>
[do common repository/branch inspection]:<仓库分支检查结果，yes/no/NA>
[is there dependence]:<是否有依赖，no 或填写依赖>
[confirm dependent commit]:<确认依赖提交，no 或填写 commit>
[board]:<板卡名称，NA>
[test case]:<测试用例描述>
[reviewers]:<评审人>

<详细描述>
- <改动点1>
- <改动点2>

测试结果：
- <测试结果1>
- <测试结果2>

commit_template_version:v1
Signed-off-by: <name> <email>
Change-Id: I...（自动生成）
```

**示例：**

```
Bug #3502855 EAI-cuijian: feat: Add smart_create_bug skill

[root cause  ]:need a skill to create bug quickly from CLI
[changes     ]:add smart_create_bug skill with interactive prompts
[side effects]:no
[self test   ]:yes
[download normally]:yes
[power on/off normally]:yes
[do common repository/branch inspection]:yes
[is there dependence]:no
[confirm dependent commit]:no
[board]:NA
[test case]:tested with agent task workflow
[reviewers]:cuijian

- Add smart_create_bug skill under EAI/employees/cuijian/skills/
- Support interactive Bug ID input
- Auto-fill template fields

测试结果：
- Skill creates bug successfully via Bugzilla API
- All validation checks passed

commit_template_version:v1
Signed-off-by: xianjun.zeng <xianjun.zeng@unisoc.com>
Change-Id: I87edb59e...
```

### Bug ID 获取

Bug ID 从 **分支名** 自动提取。支持的分支名格式：

| 分支名 | 提取结果 |
|--------|---------|
| `bug/3502855` | `3502855` |
| `fix/3502855-fix-crash` | `3502855` |
| `feature/3502855-new-api` | `3502855` |
| `3502855` | `3502855` |

**规则**：取分支名中第一个恰好 7 位的数字串。如果分支名中没有 7 位数字，hook 模板中会标记 `<Bug #7位数字>` 提示手动填写。

**调试用途**：可以使用 `7777777` 作为调试 Bug ID。

**独立脚本**：`scripts/extract_bug_id.sh` 可单独调用：

```bash
# 从分支名提取
sh scripts/extract_bug_id.sh

# 提取不到时交互式输入
sh scripts/extract_bug_id.sh --interactive

# 静默模式（只输出 Bug ID）
sh scripts/extract_bug_id.sh --quiet
```

### 校验规则

| 级别 | 规则 | 说明 |
|:----:|------|------|
| ❌ 强制 | 首行必须以 `Bug #` 开头，后跟 7 位数字 | 不满足则拒绝提交 |
| ❌ 强制 | 必须包含 `[root cause  ]` 字段 | 不满足则拒绝提交 |
| ❌ 强制 | 必须包含 `[changes     ]` 字段 | 不满足则拒绝提交 |
| ❌ 强制 | 必须包含 `[self test   ]` 字段 | 不满足则拒绝提交 |
| ❌ 强制 | 必须包含 `commit_template_version:v1` | 自动添加 |
| ❌ 强制 | 必须包含 `Signed-off-by:` | 自动添加 |
| ❌ 强制 | 必须包含 `Change-Id:` | 自动添加 |
| ⚠️ 警告 | 描述长度 ≥ 5 字符 | 建议修正，不阻止提交 |
| ⚠️ 警告 | 首行 ≤ 72 字符 | 建议修正，不阻止提交 |

## 功能二：Pre-Push Hook

### 概述

Pre-Push hook 在 `git push` 执行前拦截，展示完整提交信息后要求用户确认。

**交互流程：**

```
git push
  → pre-push hook 拦截
  → 显示 Remote 信息
  → 显示完整 commit message
  → 显示改动文件列表 (git diff --stat)
  → 显示 diff 摘要 (git diff --shortstat)
  → 提示: "确认 push？[y/N] (30秒超时默认取消)"
  → y → 继续 push
  → N/超时/Ctrl+C → 取消 push
```

### 行为规则

| 输入 | 结果 |
|------|------|
| `y` / `Y` | ✅ 继续 push |
| 任何其他输入 | ❌ 取消 push |
| 30 秒超时 | ❌ 取消 push（默认安全） |
| Ctrl+C | ❌ 取消 push |

## 功能三：SSH 双域配置

### 背景

展锐有两个 Gerrit 服务器，使用**同一对 SSH 密钥**：

| 服务器 | 域名 | SSH 端口 | 用途 |
|--------|------|:--------:|------|
| 内网 Gerrit | `gerrit.unisoc.com` | 29418 | 内部代码评审 |
| 外网 Gerrit | `exgerrit.unisoc.com` | 29418 | 低密级代码外网操作 |

### 快速配置

```bash
# 运行 SSH 配置脚本
sh D:/06_Project/skills_sync/skills/gerrit-manager/scripts/ssh_setup.sh

# 或指定用户
sh D:/06_Project/skills_sync/skills/gerrit-manager/scripts/ssh_setup.sh --user <username>
```

### SSH 密钥注册

确保公钥已在两个 Gerrit 注册：

| Gerrit | SSH Keys 管理页面 |
|--------|------------------|
| 内网 | https://gerrit.unisoc.com/gerrit/settings/#SSHKeys |
| 外网 | https://exgerrit.unisoc.com/gerrit/settings/#SSHKeys |

```bash
# 查看本地公钥
cat ~/.ssh/id_rsa.pub

# 验证连接
ssh -T -p 29418 xianjun.zeng@gerrit.unisoc.com
ssh -T -p 29418 xianjun.zeng@exgerrit.unisoc.com
# 预期输出: "gerrit: " 开头的欢迎信息
```

## 功能四：Push 工作流

> ⚠️ 功能四只讲"命令怎么写"。**决定命令形态的是功能五/六**。更新已有 Change 前必须先读功能六。

### 基本 Push 命令

```bash
# 推送到内网 Gerrit
git push ssh://xianjun.zeng@gerrit.unisoc.com:29418/<repo_path> \
    HEAD:refs/for/<branch>

# 推送到外网 Gerrit（低密级代码）
git push ssh://xianjun.zeng@exgerrit.unisoc.com:29418/<repo_path> \
    HEAD:refs/for/<branch>
```

### Push 前检查清单（速查版，完整版见功能八 §8.1）

1. ✅ **Bug ID**：首行包含 `Bug #<7位数字>`
2. ✅ **结构化字段**：`[root cause]`, `[changes]`, `[self test]` 必填
3. ✅ **Change-Id**：已自动生成；**更新已有 Change 时与目标 Change 一致**
4. ✅ **父提交关系**：`git log --oneline --graph -5` 核对（独立=1 commit，链式=N 笔依次相连）
5. ✅ **改动量**：`git diff --stat BASE..HEAD` 与预期一致
6. ✅ **commit-msg hook** 校验通过
7. ✅ **pre-push hook** 已安装
8. ✅ **SSH 配置**：`ssh -T -p 29418` 验证通过
9. ✅ **目标分支 / Gerrit**：`refs/for/<branch>`，内网 `gerrit` vs 外网 `exgerrit`

### 常见 Push 错误

| 错误 | 原因 | 解决 |
|------|------|------|
| `sprd_commit_monitor -2` | 格式不符合规范 | 确保 commit-msg hook 已安装并通过校验 |
| `Permission denied (publickey)` | SSH 密钥未注册或不匹配 | 检查 SSH Keys 设置 |
| `! [remote rejected] ... (no new changes)` | 没有新的 commit（内容与当前 PS 完全相同） | 确认确有改动；空改动不推 |
| `! [remote rejected] ... (change ... closed)` | Change 已合入或关闭 | restore 或新建 Change-Id |
| `! [remote rejected] ... (missing Change-Id)` | commit-msg hook 未安装 | 安装本 skill 的 hook |
| `fatal: unable to access ... SSL certificate problem` | 使用 HTTPS 而非 SSH | 改用 SSH 协议 |
| Gerrit 上**多出一个 Change**（本应更新原 Change） | Change-Id 写错 / 在旧 PS 上叠加了 child commit | 回功能六：Amend（Change-Id 不变）；abandon 误建 Change |
| PS 的 diff 是**全量/新文件创建** | parent/tree 错位 | 回 §5.1 事实2 + §7.5 交叉核对 |

## 完整工作流

### 阶段 1：环境检查

```bash
# 1. 检查 SSH 配置
cat ~/.ssh/config | grep -A4 "gerrit"

# 2. 验证 SSH 连接
ssh -T -p 29418 xianjun.zeng@gerrit.unisoc.com
ssh -T -p 29418 xianjun.zeng@exgerrit.unisoc.com

# 3. 检查 hook 是否安装
ls -la <repo>/.git/hooks/commit-msg
ls -la <repo>/.git/hooks/pre-push
```

### 阶段 2：安装 Hook（如未安装）

```bash
# 方式 A：单个仓库安装
sh D:/06_Project/skills_sync/skills/gerrit-manager/scripts/install_hooks.sh --repo <repo_path>

# 方式 B：批量安装所有已知仓库
sh D:/06_Project/skills_sync/skills/gerrit-manager/scripts/install_hooks.sh --all
```

### 阶段 3：定位模式（New / Amend / Chain）

> **先过功能六决策树**，确定是哪种模式，再往下走对应路径。

```bash
# New：从最新 main 切分支
git fetch origin && git checkout -b fix/3502855-desc origin/<main>

# Amend：checkout 上一版 PS（parent 自动=BASE）
git checkout <上一版 PS 的 commit>

# Chain：checkout 第一笔 tip
git checkout <第一笔 commit>
```

### 阶段 4：提交代码

```bash
git add <具体文件>        # 禁止 -A
# Amend 模式：
git commit --amend        # 保留原 Change-Id，parent 不变
# New / Chain 模式：
git commit                # hook 自动生成新 Change-Id
```

### 阶段 5：Push 前核对 + 推送

```bash
# 硬门禁核对（功能八 §8.1）
git status --short
git log --oneline --graph -5
git diff --stat <BASE>..HEAD

# pre-push hook 拦截确认
git push <remote> HEAD:refs/for/<branch>
```

**Push 成功后 → 分支清理检查**（功能九 §9.2 嵌入点 1）：

1. `git branch --list 'fix/*' -v` 列出当前仓库所有 fix/ 分支
2. `git branch --merged main --list 'fix/*'` 检查哪些已合入 main
3. 如有已合入的分支（特别是刚 push 的这个），提示用户：

> "以下 fix/ 分支已合入 main，可以删除：
> - `fix/Bug{id}-desc`（已合入 main，Change: xxx MERGED）
>
> 是否删除这些分支？（逐个确认，禁止批量 `-D`）"

4. 用户确认后，用 `git branch -d <branch>`（安全删除）逐个删除
5. 如果 `-d` 因未合入而失败 → **不要自动升级为 `-D`**，停下反馈："该分支有未合入 main 的 commit，跳过。"

> ⛔ 此步骤是 push 工作流的**自然延续**，不是独立的"记得还要做"事项。每次 push 成功就顺带出这个提示，AI 不需要"记住"——它就在 push 步骤后面。

## 安装 Hook

### 方式 A：安装脚本（推荐）

```bash
# 安装到当前仓库
sh D:/06_Project/skills_sync/skills/gerrit-manager/scripts/install_hooks.sh

# 安装到指定仓库
sh D:/06_Project/skills_sync/skills/gerrit-manager/scripts/install_hooks.sh --repo D:/06_Project/ENG_AI

# 批量安装到所有已知仓库
sh D:/06_Project/skills_sync/skills/gerrit-manager/scripts/install_hooks.sh --all

# 检查模式（不实际安装）
sh D:/06_Project/skills_sync/skills/gerrit-manager/scripts/install_hooks.sh --all --dry-run
```

### 方式 B：手动复制

```bash
# 复制 commit-msg hook
cp D:/06_Project/skills_sync/skills/gerrit-manager/hooks/commit-msg \
   <repo_path>/.git/hooks/commit-msg
chmod +x <repo_path>/.git/hooks/commit-msg

# 复制 pre-push hook
cp D:/06_Project/skills_sync/skills/gerrit-manager/hooks/pre-push \
   <repo_path>/.git/hooks/pre-push
chmod +x <repo_path>/.git/hooks/pre-push
```

### 方式 C：Git 模板目录（全局生效）

```bash
# 设置 git 模板目录，新 clone 的仓库自动安装
git config --global init.templateDir ~/.git-template
mkdir -p ~/.git-template/hooks
cp D:/06_Project/skills_sync/skills/gerrit-manager/hooks/commit-msg \
   ~/.git-template/hooks/commit-msg
cp D:/06_Project/skills_sync/skills/gerrit-manager/hooks/pre-push \
   ~/.git-template/hooks/pre-push
```

## 验证 Hook

```bash
# 测试 commit-msg 模板模式（空提交信息）
echo "" > /tmp/test-commit-msg
.git/hooks/commit-msg /tmp/test-commit-msg
cat /tmp/test-commit-msg

# 测试 commit-msg 格式校验（缺少 Bug ID）
echo "feat: test" > /tmp/test-commit-msg
.git/hooks/commit-msg /tmp/test-commit-msg
echo "Exit code: $?"

# 测试 pre-push hook（dry-run 方式）
echo "refs/heads/master 0000000000000000000000000000000000000000 refs/heads/master abc123" | \
    .git/hooks/pre-push origin ssh://xianjun.zeng@exgerrit.unisoc.com:29418/EAI
```

## 关键文件

| 文件 | 作用 |
|------|------|
| `SKILL.md` | 本文件，完整工作流文档（功能五～八为核心） |
| `hooks/commit-msg` | 结构化模板 + Bug ID 校验 + Change-Id 自动生成 |
| `hooks/pre-push` | push 前展示 commit 信息 + 交互式确认 |
| `scripts/install_hooks.sh` | 批量安装 commit-msg + pre-push 到多个仓库 |
| `scripts/extract_bug_id.sh` | 从分支名提取 Bug ID（7 位数字） |
| `scripts/ssh_setup.sh` | SSH 双域配置脚本 |
| `references/commit_format_mechanism.md` | 格式强制机制分析报告（sprd_commit_monitor） |
| `references/lessons_learned.md` | **自学习日志**（每次事故结构化记录，append-only） |
| `../code-puller/references/gerrit_servers.md` | Gerrit 服务器配置（共享引用） |
| `../code-puller/references/known_issues.md` | SSH 已知问题知识库（共享引用） |

## 依赖

- **Git** ≥ 2.0（支持 `git commit` hook 和 `git push` hook）；功能七的低层操作需 Git ≥ 2.20
- **OpenSSH**（SSH 连接和密钥管理、Gerrit 管理命令）
- **Bash**（pre-push hook 的 `read -t` 超时功能，非 bash 降级为无超时）

## 注意事项

1. **功能五是根基**：所有"更新已有 Change"任务，先读功能五/六，再动手。跳过 → 重犯历史事故（PS9/PS10 parent 错、PS11 污染、误建 Change）。
2. **Amend ≠ Chain**：改进同一 Change 内容用 `git commit --amend`（Change-Id 不变）；追加另一笔 commit 才是新 Change-Id、parent=第一笔。混用 = Gerrit 冒出多余的 Change。
3. **覆盖标准 hook**：本 hook 完全替代 Gerrit 官方 commit-msg hook，内置 Change-Id 生成逻辑。
4. **POSIX sh 兼容**：commit-msg hook 不依赖 bash，在 Git Bash (Windows) 和 Linux 上均可运行。
5. **pre-push 需要 Bash**：30 秒超时确认依赖 Bash 的 `read -t`，在 dash/ash 下降级为无超时。
6. **Merge/Squash 自动跳过**：merge commit 和 squash commit 只添加 Change-Id，不校验格式。
7. **Bug ID 是核心**：没有 Bug ID 的提交会被 `sprd_commit_monitor` 打 -2 拒绝。
8. **与 code-puller 互补**：code-puller 拉代码，gerrit-manager 推代码，互不重叠。
9. **SSH 密钥共用**：内外网 Gerrit 使用同一对 SSH 密钥，只需配置一次。
10. **自学习是义务**：用户指出任何 Gerrit 操作错误 → 视为 skill 缺口证据 → 按 §8.2 捕获归因，把遗漏场景补进对应章节（见 `references/lessons_learned.md` 模板）。
11. **分支生命周期是 push 的延续**：push 成功后立即检查是否有可清理的分支（§9.1 触发 A / §9.2 嵌入点 1）。AI 没有记忆，但步骤在 push 流程后面——每次 push 都会顺带执行，不是独立的"记得要做"事项。
