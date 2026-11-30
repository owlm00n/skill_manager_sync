# Gerrit 操作自学习日志 (Lessons Learned)

> **用途**：每次 Gerrit push 事故的结构化记录。AI 不记忆跨 session，本文件充当持久化的"事故库"。
> **规则**：append-only，不删改旧条目。泛化后提升为 SKILL.md 的决策树/门禁条目时标注 `[已提升: 日期]`。
> **写入时机**：用户指出错误 / push 失败 / diff 量异常 / 非预期 Change 产生 / 用户说"沉淀/记住" / 全新场景首次成功。

---

## [2026-11-20] PS9 parent=BASE 导致 2170 行全量 diff

- **任务目标**：在 Change 1671397 PS8 之上推 PS9 增量（13 行改动）
- **实际做的**：用纯 `git commit-tree -p cd8d625d5(BASE)` 构建 PS9，parent = BASE 而非 PS8
- **错误/症状**：Gerrit 上 PS9 的 diff 显示 `2170 行全量文件创建`，而非预期的 13 行增量
- **用户原话**："你到底有没有搞明白为什么要全量更新是错误的"
- **根因归类**：心智缺口 — AI 不理解"PS 做 PS 的 child"与"PS 做 BASE 的 child"的区别；Gerrit 计算 PS-N diff 的基准是 PS-(N-1) commit，但 AI 以为只要内容对就行
- **正确做法**：增量 patchset = `git checkout <上一版PS> && 改 && git commit --amend`（parent 自动回到 BASE，Change-Id 不变）
- **已提升到 SKILL.md**：[x] 是（章节：功能五 §5.1 事实2，日期 2026-11-30）

## [2026-11-20] PS10 重复 PS9 同款 parent 错误

- **任务目标**：修复 PS9 的 parent 问题（PS10），但犯了完全相同的错误
- **实际做的**：纯 object 流水线中 `read-tree` 和 `commit-tree -p` 再次将 BASE `cd8d625d5` 而非 PS8 `8b09d19d3` 作为 parent
- **错误/症状**：PS10 的 diff 与 PS9 一样：`2204 行全量文件创建`
- **用户原话**："为什么改完之后还是错误的"
- **根因归类**：心智缺口 — 同一错误连续发生说明 AI 在执行步骤时不理解"为什么 parent 必须是那个值"；纯 object 流水线绕过 `git commit --amend` 的安全网
- **正确做法**：使用纯 object 操作前，必须先用 `ssh gerrit query --patch-sets change:<ID>` 确认当前 PS revision（commit hash），用它做 `read-tree` 和 `commit-tree -p` 的目标
- **已提升到 SKILL.md**：[x] 是（章节：功能七 §7.5 交叉核对 + 门禁 §8.1 #9，日期 2026-11-30）

## [2026-11-20] Change-Id 写错导致误建 Change 1702819

- **任务目标**：更新 Change 1671397（Change-Id=I4fa11bf）
- **实际做的**：commit message 中 Change-Id 使用了 `Iee29eaa`（可能是某次操作中自动生成的错值），push 后 Gerrit 按此 Change-Id 新建了 Change 1702819
- **错误/症状**：本应在 Change 1671397 上出现 PS11，结果 Gerrit 上出现一个全新的 Change 1702819（PS1）
- **用户原话**："为什么要创建新的change，我不是让你更新在之前的"
- **根因归类**：心智缺口 — AI 只关注了内容，没有意识到 Change-Id 决定路由目标
- **正确做法**：更新已有 Change 前，检查 commit message 的 `Change-Id:` 行是否与目标 Change 上的一致；`git commit --amend` 保留原 message（含原 Change-Id），更安全
- **已提升到 SKILL.md**：[x] 是（章节：功能五 §5.1 事实1 + 事故对照，日期 2026-11-30）

## [2026-11-20] PS11 被污染：ums9632 dtsi 误带入提交

- **任务目标**：推 PS11（只改 3 个文件：ump9360-regulator.c + ums9360-1h10-overlay.dtsi + Kconfig）
- **实际做的**：`commit-tree` 使用 `HEAD^{tree}` 复制了当前 index 的 **全部内容**到新 commit，把 `ums9632-1h10-w6dl-5-overlay.dtsi`（一个与本次无关的本地改动）也写了进去
- **错误/症状**：`git diff --stat BASE..HEAD` 显示 4 个文件，其中 `arch/arm64/boot/dts/sprd/ums9632/ums9632-1h10-w6dl-5-overlay.dtsi` 是意外污染
- **用户原话**："P11的arch/arm64/boot/dts/sprd/ums9632/ums9632-1h10-w6dl-5-overlay.dtsi这个提交是哪里冒出的"
- **根因归类**：操作缺口 — `commit-tree HEAD^{tree}` 复制了整个 index，无文件级过滤；应在 commit 前 `git diff --stat BASE..HEAD` 核对改动文件列表
- **正确做法**：提交前必须 `git diff --stat <BASE>..HEAD` 核对文件列表，多出的文件用 `git checkout BASE -- <file>` 剔除；或用 `git read-tree` + `update-index` 做文件级选择性写入
- **已提升到 SKILL.md**：[x] 是（章节：功能七 §7.1 干净工作区 + 门禁 §8.1 #1/#7，日期 2026-11-30）

## [2026-11-20] Amend vs Chain 概念混用（根因事故）

- **任务目标**：往已有 Change 1671397 加改动
- **实际做的**：AI 在多次尝试中，反复将"Amend 替换同一个 Change 的 PS"与"追加一笔新的关联 commit"这两个操作混淆
- **错误/症状**：用户纠正："你这个没有说明是 amend 的提交还是再提一笔，不是所有的都是父提交 base 都是。如果再提一笔比如 kernel 一笔，dts 一笔，那 dts 的父提交就是 kernel 的"
- **用户原话**：同上
- **根因归类**：心智缺口 — AI 的默认模型把所有"更新"都理解为"都是 amend 替换，parent 就是 BASE"；实际上“追加一笔 commit”产生的是**新 Change**（新 Change-Id），parent 是上一笔 commit
- **正确做法**：▲ 改进已有 Change = Amend（Change-Id 不变，parent=BASE）▲ 追加第二笔 = Chain（新 Change-Id，parent=第一笔）
- **已提升到 SKILL.md**：[x] 是（章节：功能六决策树 + Amend vs Chain 对照表，日期 2026-11-30）

## [2026-11-20] 脏工作区未先 pull main 导致污染

- **任务目标**：基于 main 创建干净的新分支
- **实际做的**：直接在已有工作区上切分支，未先 `fetch && reset --hard origin/main`
- **错误/症状**：用户补充纠正："脏工作的还是不够详细，比如先 pull 更新 main，基于 main 去弄分支的 base"
- **用户原话**：同上
- **根因归类**：操作缺口 — "干净工作区"的定义不够细：不是只看 `git status`，而是要先同步远端、重置本地 main
- **正确做法**：`fetch → reset --hard origin/main → checkout -b fix/x` — 三步缺一不可
- **已提升到 SKILL.md**：[x] 是（章节：功能七 §7.1 标准流程，日期 2026-11-30）

---

## 事故模式速查（Push 前对照）

**以下模式如果命中，立即停下，回功能五～七查证：**

| 模式 | 常见症状 | 对应章节 |
|------|---------|---------|
| parent 错了 | `git diff --stat BASE..HEAD` 改动量远大于预期 | §5.1 事实2 + §7.5 交叉核对 |
| Change-Id 错了 | Gerrit 冒出多余的 Change | §5.1 事实1 |
| 工作区脏了 | `git status` 有额外文件 | §7.1 |
| Amend 弄成 Chain | 本应更新 PS → 出现新 Change | §6.0 决策树 |
| Chain 弄成 Amend | 本应追加 → 覆盖了上一版 PS | §6.0 + §7.2 |
| commit-tree 复制整树 | 文件列表多了无关文件 | §7.5 + 门禁 #7 |