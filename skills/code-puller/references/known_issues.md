# Known Issues — SSH 诊断知识库

> 按优先级排列。每次诊断先检查这些，命中则直接输出结论，跳过后续诊断。
> 新发现的问题追加到文件末尾，标注发现日期和触发条件。

---

## 1. MobaXterm SSH 路径冲突

- **发现日期**: 2026-08-11
- **触发条件**: Shell 为 Git Bash（`/usr/bin/bash`），且 `~/.ssh` 解析到 MobaXterm 路径
- **影响范围**: 所有使用 Git Bash 的 SSH 操作

### 问题描述

MobaXterm 自带的 Cygwin/MSYS SSH 环境会在 Git Bash 中覆盖 Windows 原生 SSH 配置路径：

```
Git Bash 中的 ~/.ssh → /c/Users/XIANJU~1.ZEN/DOCUME~1/MOBAXT~1/home/.ssh/
Windows 实际路径     → C:\Users\xianjun.zeng\.ssh\
```

两套路径下的 SSH key 不同，导致：
- 用户在 Gerrit 注册的是 Windows 路径下的公钥
- Git Bash 实际发送的是 MobaXterm 路径下的 key
- 结果：`Permission denied (publickey)` — 指纹不匹配

### 检测方法

```bash
ls -la ~/.ssh/
```

如果输出路径包含 `MOBAXT~1` 或 `DOCUME~1`，即命中此问题。

### 解决方案

**方案 A（推荐）**：在 Gerrit 注册 MobaXterm 路径下的公钥
```bash
cat ~/.ssh/id_rsa.pub
# 复制输出，添加到 https://gerrit.unisoc.com/gerrit/settings/#SSHKeys
```

**方案 B**：强制 Git Bash 使用 Windows 原生 SSH
```bash
# 在 ~/.bashrc 或 ~/.profile 中设置
export HOME="/c/Users/xianjun.zeng"
```

**方案 C**：配置 `~/.ssh/config` 显式指定 key 路径
```
Host gerrit.unisoc.com
    HostName gerrit.unisoc.com
    Port 29418
    User xianjun.zeng
    IdentityFile C:/Users/xianjun.zeng/.ssh/id_rsa
```

### 验证

```bash
ssh -T -p 29418 xianjun.zeng@gerrit.unisoc.com
# 预期输出: "gerrit: " 开头的欢迎信息
```

---

## 2. Windows 保留文件名 `aux` 导致 git checkout 失败

- **发现日期**: 2026-08-12
- **触发条件**: 拉取 Linux kernel 仓库，树中包含 `arch/arm64/boot/dts/sprd/aux/` 目录
- **影响范围**: 所有 Windows 系统上的 kernel 仓库 checkout

### 问题描述

Windows 将 `aux`、`con`、`prn`、`nul` 等列为保留设备名，不允许创建同名文件或目录。Linux kernel 的 `arch/arm64/boot/dts/sprd/aux/` 目录在 Windows 上无法创建，导致 `git clone` / `git checkout` 失败：

```
fatal: cannot create directory at 'arch/arm64/boot/dts/sprd/aux': Invalid argument
```

### 检测方法

```bash
git ls-tree -r HEAD --name-only | grep '/aux/'
# 如果输出非空，即命中此问题
```

### 解决方案（2026-12-22 更新：改用 skip-worktree）

**推荐方案：`git update-index --skip-worktree`**（比旧的 `rm --cached` 好——不删文件、状态可逆、`git status` 干净）：

```bash
# 对每个命中 aux 的文件标记 skip-worktree（git ls-files -v 显示 S）
git -C <kernel> update-index --skip-worktree <aux文件1> <aux文件2> ...
```

> 旧方案（`git rm --cached -r` + `git checkout-index`）会把 aux 文件从工作区**彻底删掉**，已弃用，仅作 fallback。

### 各基线实际受影响的 aux 文件（2026-12-22 实测，不止 1 个）

| 基线 | aux 文件数 | 路径 |
|------|-----------|------|
| sprdlinux6.6 kernel | 5 | `arch/arm64/boot/dts/sprd/ums9360/aux/screen_onoff_check.dtsi`、`ums9632/aux/screen_onoff_check.dtsi`、`drivers/gpu/drm/nouveau/nvkm/subdev/i2c/aux.c`+`aux.h`、`include/soc/arc/aux.h` |
| sprdlinux6.12 kernel | 3 | `drivers/gpu/drm/nouveau/nvkm/subdev/i2c/aux.c`+`aux.h`、`include/soc/arc/aux.h` |
| sprdlinux6.18 kernel | 0 | 无 aux 文件 |
| sprdlinux6.18 unisoc-modules | 4 | `arch/arm64/boot/dts/unisoc/` 下 `aux/screen_onoff_check.dtsi`、`ums9360/soc/aux/`、`ums9660/soc/aux/`、`ums9680/soc/aux/` 各自的 `screen_onoff_check.dtsi` |
| sprdroid13 kernel | 4 | `arch/arm64/boot/dts/sprd/aux/screen_onoff_check.dtsi`、`drivers/gpu/drm/nouveau/nvkm/subdev/i2c/aux.c`+`aux.h`、`include/soc/arc/aux.h` |

### 注意

- `aux` 目录中的文件不会被 checkout 到 Windows 工作区，但 `.git` 中仍保留完整历史
- 如需这些文件，在 WSL/Linux 环境上操作
- 检测命令：`git ls-tree -r HEAD --name-only | grep -i '/aux/'`

---

## 3. Gerrit SshCommandInterceptor 权限拦截

- **发现日期**: 2026-08-12
- **触发条件**: 尝试拉取未授权的 Gerrit 仓库（如 `code/android/bsp/kernel5.4/kernel5.4`）
- **影响范围**: 无权限的仓库拉取操作

### 问题描述

Gerrit 服务端插件 `SshCommandInterceptor` 会拦截未授权用户的 git 操作：

```
Connection closed by remote host.
```

### 解决方案

1. 检查 Gerrit 仓库的实际路径（通过 `ssh -p 29418 user@gerrit.unisoc.com gerrit ls-projects | grep -i kernel`）
2. 尝试替代仓库路径（如 `kernel/common` 替代 `code/android/bsp/kernel5.4/kernel5.4`）
3. 如果仍然被拦截，联系 Gerrit 管理员开通权限

### 已知可用的仓库路径

| 仓库类型 | 可用路径 | 说明 |
|---------|---------|------|
| Kernel | `kernel/common` | ✅ 可拉取（推荐） |
| Kernel 5.4 | `code/android/bsp/kernel5.4/kernel5.4` | ❌ 被拦截 |
| Kernel 5.15 | `bsp/kernel/kernel5.15` | ❌ 被拦截 |
| Kernel (his) | `his_unisoc/kernel` | ❌ 被拦截 |

---

## 4. 大小写碰撞 + skip-worktree 白名单（kernel 仓库 `git status` 永远脏的真凶）

- **发现日期**: 2026-12-22
- **触发条件**: Windows 上拉取 Linux kernel 仓库（6.6/6.12/6.18 及 sprdroid13），NTFS 大小写不敏感
- **影响范围**: `git status` 恒显 `M`（modified），`reset --hard` 后依然脏

### 问题描述

1. **大小写碰撞**：NTFS 不区分大小写，同一目录下 git 树里 `xt_CONNMARK.h` 与 `xt_connmark.h` 两个只差大小写的文件，磁盘上只能落一个，另一个被 git 看成 `M`。共 **13 组**：

   ```
   include/uapi/linux/netfilter/xt_CONNMARK.h   ↔ xt_connmark.h
   include/uapi/linux/netfilter/xt_DSCP.h       ↔ xt_dscp.h
   include/uapi/linux/netfilter/xt_MARK.h       ↔ xt_mark.h
   include/uapi/linux/netfilter/xt_RATEEST.h    ↔ xt_rateest.h
   include/uapi/linux/netfilter/xt_TCPMSS.h     ↔ xt_tcpmss.h
   include/uapi/linux/netfilter_ipv4/ipt_ECN.h  ↔ ipt_ecn.h
   include/uapi/linux/netfilter_ipv4/ipt_TTL.h  ↔ ipt_ttl.h
   include/uapi/linux/netfilter_ipv6/ip6t_HL.h  ↔ ip6t_hl.h
   net/netfilter/xt_DSCP.c                      ↔ xt_dscp.c
   net/netfilter/xt_HL.c                        ↔ xt_hl.c
   net/netfilter/xt_RATEEST.c                   ↔ xt_rateest.c
   net/netfilter/xt_TCPMSS.c                    ↔ xt_tcpmss.c
   tools/memory-model/litmus-tests/Z6.0+pooncelock+poonceLock+pombonce.litmus ↔ Z6.0+pooncelock+pooncelock+pombonce.litmus
   ```

2. **不对称性**：`M` 永远是"不在磁盘上的那个变体"。下次 reset 方向不确定，所以**两个变体都必须标 S**。

### 解决方案

大小写碰撞的两个变体 + 所有 aux 文件，统一 `git update-index --skip-worktree`（见 §2）。白名单一次性生成。

### ⚠️ 关键坑：`reset --hard` 会清掉所有 skip-worktree 标志

实测确认：`git reset --hard origin/<branch>` 会把 skip-worktree 标志从 S 清成 H。**因此增量更新的正确顺序必须是「先 reset，后补 skip-worktree」**，顺序反了白名单就白设：

```bash
# 正确顺序（§2 增量更新流程的收尾一步）
git fetch origin <B> && git checkout <B> && git reset --hard origin/<B>   # 先 reset
git update-index --skip-worktree <白名单文件>                              # 再补 S
```

> 这也解释了"上次更新后 `git status` 又脏了"：更新流程本身没错，但少了 reset 之后的补 S 步骤。