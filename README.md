# 🌱 WorkBuddy Daily

基于 GitHub Actions 的 WorkBuddy 自动签到与任务运维脚本，覆盖国内版与国际版，零服务器、零 Docker。

## 核心优势

| 优势 | 说明 |
| :--- | :--- |
| **国内外双版本** | 国内版签到、成长任务、互动玩法与自动领奖；国际版（Google / GitHub 登录）独立签到与积分查询，同一次运行按「国内 → 国际」顺序执行 |
| **多账号隔离** | 国内、国际版各自支持多账号，一个账号一个 Secret，独立更新、互不影响；日志与推送只显示「账号1/2」别名 |
| **凭据零明文** | 国内与国际版令牌池均以 AES-256 密文回写仓库（共用 `WORKBUDDY_STORE_KEY`），凭据只存 Secrets；日志、Summary、推送均不输出令牌与手机号 |
| **通知精简可读** | 只报签到结论、积分变化、Buddy 与旅行状态、实际待办及到期提醒；一次性任务与每日重复跳过项不进日常通知 |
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
| `BARK_URL` 等推送渠道 | 可选，支持 Bark / PushPlus / WxPusher / Server酱 / 企业微信 / 钉钉 |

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

## 约定

- 所有敏感数据只进 Actions Secrets，不提交明文、日志或 Cookie 文件。
- 活动与任务以服务端当前实际下发为准；失效活动不恢复。
- 国际版官方使用条款限制自动化签到，启用前请自行评估账号风险。

## 主要文件

| 路径 | 说明 |
| :--- | :--- |
| `cn/` | 国内版主脚本、登录工具与测试 |
| `intl/` | 国际版签到脚本、Google/GitHub 登录工具与测试 |
| `wb_common.py` | 公共模块：加密令牌池、脱敏、Bark 推送 |
| `.github/workflows/workbuddy.yml` | 定时/手动工作流与加密状态回写 |
| `wb_refresh_tokens.json.enc` / `wb_intl_tokens.json.enc` | 国内 / 国际版令牌池密文（明文不落仓库） |
| `.state/heartbeat` | 仓库活跃心跳 |

基于 [L0NE-6/WorkBuddy-Daily](https://github.com/L0NE-6/WorkBuddy-Daily) 修改，沿用 MIT License，详见 `LICENSE`、`NOTICE.md`。
