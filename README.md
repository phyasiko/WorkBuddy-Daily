# 🌱 WorkBuddy Daily

基于 GitHub Actions 的 WorkBuddy 自动签到与任务运维脚本，覆盖国内版与国际版，零服务器、零 Docker。

## 核心优势

| 优势 | 说明 |
| :--- | :--- |
| **国内外双版本** | 国内版签到、成长任务、互动玩法与自动领奖；国际版（Google / GitHub 登录）独立签到与积分查询，同一次运行按「国内 → 国际」顺序执行 |
| **多账号隔离** | 国内、国际版各自支持多账号，一个账号一个 Secret，独立更新、互不影响；日志与推送只显示「账号1/2」别名 |
| **凭据零明文** | 国内与国际版令牌池均以 AES-256 密文回写仓库（共用 `WORKBUDDY_STORE_KEY`），凭据只存 Secrets；日志、Summary、推送均不输出令牌与手机号 |
| **通知精简可读** | 仅保留 Bark 通知，只报签到结论、积分变化与到期提醒；一次性任务、每日重复跳过项与完整明细不进推送 |
| **稳定抗故障** | 早晚 2 个错峰 cron + `concurrency` 串行去重；国际版失败只告警，不影响国内版结果；心跳自动提交，防止公开仓库 60 天无活动被停用定时任务 |
| **可验证可回滚** | 每次改动配行为回归测试，支持只读体检 `audit_only=true`，执行前即可确认状态 |

## 快速开始

### 1. 配置 Secrets

在仓库 **Settings → Secrets and variables → Actions** 中添加：

| Secret | 用途 |
| :--- | :--- |
| `WORKBUDDY_REFRESH_TOKEN` / `_2` … `_10` | 国内版账号（必填第 1 个），格式 `手机号:AT:RT` 或 JSON |
| `WORKBUDDY_STORE_KEY` | 国内与国际版令牌池共用的 AES-256 加密密钥，保持不变；更换后旧密文自动从 Secrets 重建 |
| `WORKBUDDY_GLOBAL_TOKEN`（或 `_1`）、`_2` … `_10` | 国际版账号（可选），一个账号一个 Secret，格式 `uid:AT:RT`，Google 与 GitHub 登录均适用 |
| `BARK_URL` | 唯一通知渠道 Bark ，如 `https://api.day.app/xxxxxxxx`；未配置则不推送；另可用 `WORKBUDDY_NOTIFY=always/fail/0` 控制推送策略 |

### 2. 获取令牌

```bash
python cn/workbuddy_login.py                              # 国内版：短信验证码登录
python intl/workbuddy_global_login.py --provider google   # 国际版 Google → WORKBUDDY_GLOBAL_TOKEN
python intl/workbuddy_global_login.py --provider github   # 国际版 GitHub → WORKBUDDY_GLOBAL_TOKEN_2
```

不带 `--provider` 时交互式选择；登录工具只在本机终端输出令牌，不落盘，由本人填入对应 Secret。
刷新后的新令牌写入加密令牌池，无需每次手动更新 Secret。

### 3. 运行

- **定时**：北京时间 09:17 / 20:43，每天 2 次，先国内后国际。
- **手动**：Actions → Run workflow。`audit_only=false` 正常执行，`audit_only=true` 只读体检（国际版同步只查状态、不签到）。

本地命令行：`python cn/workbuddy_daily.py [--query | --refresh | --audit | --tasks checkin,travel]`。

### 4. iOS 快捷指令一键触发（已合并为菜单版）

原「签到」快捷指令已合并进 [`WorkBuddy.shortcut`](scripts/WorkBuddy.shortcut)（AEA1 已签名，iOS 15+ 可直接导入），点开后可选「查看积分」或「请求签到」，PAT 只填一次：

1. 在 iPhone「文件」中下载并点击 `.shortcut`，选择「添加快捷指令」
2. 导入时填写你自己的 GitHub PAT（Fine-grained token，授权本仓库 `Actions: Read and write`；Classic token 需 `repo` 权限）
3. 「请求签到」触发 `POST /repos/phyasiko/WorkBuddy-Daily/actions/workflows/461994642/dispatches`（`audit_only=false`），一次 POST 立即返回，约 1 分钟后看 Bark 通知

PAT 仅保存在本机快捷指令里，不进仓库、日志或 Summary；需要只读体检请到 Actions 页面选 `audit_only=true`。修改 PAT 可编辑快捷指令第 2 个「文本」动作。

### 5. 独立查积分（附加功能，不改动签到主体）

新增一个完全独立的只读工作流 [`workbuddy-balance.yml`](.github/workflows/workbuddy-balance.yml)，与主签到工作流 `workbuddy.yml` 分离；主签到工作流、签到脚本、Secrets 与定时均**不做任何修改**。它与主工作流共用 `concurrency: group: workbuddy`，避免令牌池并发刷新冲突。

导入菜单版 [`WorkBuddy.shortcut`](scripts/WorkBuddy.shortcut)（AEA1 已签名，iOS 15+ 可直接导入），点开后二选一：

| 选项 | 作用 | 结果呈现 |
| :--- | :--- | :--- |
| **查看积分** | POST 触发 `workbuddy-balance.yml` → 每 3 秒轮询该工作流的运行记录 → 读回对应 check run 的 `output.summary` | **直接弹窗显示各账号当前积分，不发任何 Bark 通知** |
| **请求签到** | POST 触发主工作流（`audit_only=false`） | 约 1 分钟后 Bark 通知 |

导入时填写 GitHub PAT（Fine-grained token，仅需本仓库 `Actions: Read and write`；Classic token 需 `repo`），只填一次两个选项共用；PAT 仅存手机本机。云端 [`scripts/write_balance.py`](scripts/write_balance.py) 对全部账号并发查询并只请求积分汇总接口，**不写任何仓库文件、不 commit、不 push**；积分清单只写进本次运行的 check run `output.summary`（属于 Actions 运行记录，不进 git 仓库或提交历史，90 天后自动清除）。独立工作流权限为 `actions: read` + `checks: write` + `contents: read`。

> **为什么用轮询**：WorkBuddy 业务凭据在 GitHub Secrets 与加密令牌池内，手机端只有 GitHub PAT，因此查积分须由 Actions 完成「启动 runner → checkout → 解密令牌池 → 并发查余额 → 写入 check run」，手机再读回。快捷指令先记下触发前最新的 run id，之后每 3 秒检查一次，出现新 run 且状态为 `completed` 立刻弹窗（典型 12～20 秒），最多轮询 45 秒；不会空等，也不会读到旧值。若主签到正在运行，本工作流会按 `concurrency` 排队等待，此时弹窗提示稍后重试。重新生成签名：`python3 scripts/make_shortcut.py <输出目录>`，再经签名服务转为 AEA1。

## 约定

- 所有敏感数据只进 Actions Secrets，不提交明文、日志或 Cookie 文件。
- 活动与任务以服务端当前实际下发为准；失效活动不恢复。
- 国际版官方使用条款限制自动化签到，启用前请自行评估账号风险。

## 主要文件

| 路径 | 说明 |
| :--- | :--- |
| `cn/` | 国内版主脚本、登录工具与测试 |
| `intl/` | 国际版签到脚本、Google/GitHub 登录工具与测试 |
| `scripts/` | iOS 快捷指令、生成脚本与只读积分查询脚本 |
| `wb_common.py` | 公共模块：加密令牌池、脱敏、Bark 推送 |
| `.github/workflows/workbuddy.yml` | 定时/手动签到工作流与加密状态回写（本次未改动） |
| `.github/workflows/workbuddy-balance.yml` | 独立只读积分查询工作流（结果只进 check run，不写仓库） |
| `wb_refresh_tokens.json.enc` / `wb_intl_tokens.json.enc` | 国内 / 国际版令牌池密文（明文不落仓库） |
| `.state/heartbeat` | 仓库活跃心跳 |
