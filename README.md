# 🌱 WorkBuddy Daily

WorkBuddy 每日签到与成长中心自动领取脚本（个人维护版），配合 GitHub Actions 定时运行。

> 最近核对：**2026-12-21**。官方在 2026-12 已大幅下调成长计划任务，旧版 45 项自动化描述已失效，本仓库已按实际状态清理。

## 当前实际可用的功能

| 类别 | 内容 | 状态 |
| :--- | :--- | :--- |
| **每日签到** | Buddy 加油站每日 100 积分（连签奖励照常） | ✅ 活动进行中（2026-09-30 ~ 2026-12-31） |
| **成长中心任务** | 领取一只 Buddy、体验「发现应用」、关注公众号/视频号 | ✅ 均为一次性新手/引导任务，不进日常通知；`audit_only=true` 体检模式保留完整清单 |
| **互动玩法** | 抽奖、盲盒、Buddy 信息、派猫猫旅行、连登兑换、补签卡、礼包补偿、徽章 | ✅ 接口在线（8 项） |
| **活动体检** | 只读盘点成长任务 + 每日签到状态，详情写入推送 | ✅ 默认开启 |
| **自动领奖** | 按进度扫描已达标任务并补领 | ✅ |
| **多渠道推送** | PushPlus / Bark / WxPusher / Server酱 / 企业微信 / 钉钉 / 青龙 | ✅ |

### 已核对并移除的失效活动

| 活动/任务 | 移除原因 |
| :--- | :--- |
| 星巴克协作 `campaign_starbucks_2026` | 活动 2026-11-16 23:59 结束，入口 banner 返回 `activity is offline` |
| 记者节福利 `campaign_reporter_2026` | 活动 2026-11-30 结束，入口 banner 已下线 |
| 旧版 23 项云端成长任务（专家、模板、自动化、资料库、和平精英等） | 2026-12 起服务端不再下发；成长计划任务页只剩 3 项 |
| 小程序链式任务 `Sequential_Tasks_1~7` | 已不再下发，接口查无任务 |
| 桌面换血任务（`RichMeow_Chat`、`skill_1`） | 已不再下发 |

> 核对依据：真实账号接口返回（成长任务仅 3 项、banner 离线）、腾讯云社区 2026-12-12 实测文章《WorkBuddy 成长计划 12 月实测：任务只剩 3 条》、官方活动公告（星巴克 11-12~11-16、记者节 11-08~11-30）。

## 快速开始

### GitHub Actions（当前使用方式）

仓库为**公开仓库**，所有敏感数据只保存在 Actions Secrets 中，仓库文件里不含手机号、令牌等个人信息：
- `WORKBUDDY_REFRESH_TOKEN`（必填，第 1 个账号，格式 `手机号:AT:RT` 或令牌 JSON）
- `WORKBUDDY_REFRESH_TOKEN_1` ～ `WORKBUDDY_REFRESH_TOKEN_10`（可选，多账号时每个 Secret 放一个账号的 `手机号:AT:RT`；`_1` 与旧变量是同一账号时会自动去重）
- `WORKBUDDY_STORE_KEY`（必填，令牌池加密密钥；用 `openssl rand -hex 32` 生成，建议保持不变）
- `BARK_URL`（可选，iOS Bark 推送）
- 其它可选推送渠道：`PUSHPLUS_TOKEN` / `WXPUSHER_APP_TOKEN`+`WXPUSHER_UID` / `SERVERCHAN_SENDKEY` / `WECOM_WEBHOOK` / `DINGTALK_WEBHOOK`+`DINGTALK_SECRET`
- `WORKBUDDY_NOTIFY`（可选，`always` 默认 / `fail` 仅异常时推 / `0` 关闭）

令牌池在仓库中只以 AES-256 加密文件 `wb_refresh_tokens.json.enc` 存在：运行前用 `WORKBUDDY_STORE_KEY` 解密，运行后重新加密并提交；明文 `wb_refresh_tokens.json` 已被 `.gitignore` 忽略，不会被提交。`workbuddy_benefit_state.json` 只走 Actions 缓存，不落仓库。

若 `WORKBUDDY_STORE_KEY` 被更换、或 fork/分享后使用了自己的 key 导致旧密文解不开，工作流不会中断：会跳过旧令牌池，直接从 `WORKBUDDY_REFRESH_TOKEN[_N]` 自动重建并用新 key 重新加密回写。注意此时 Secret 里必须是**当前可用**的 Refresh Token（旧 RT 已被轮换时请重新登录获取）。

### 多账号用法

推荐一个账号一个 Secret（GitHub 单个 Secret 上限 48 KB，而一个账号的 `手机号:AT:RT` 只有约 1.5 KB，长度完全不构成问题）：

| Secret 名 | 对应账号 |
| :--- | :--- |
| `WORKBUDDY_REFRESH_TOKEN`（已有，保持不变） | 第 1 个账号 |
| `WORKBUDDY_REFRESH_TOKEN_2` | 第 2 个账号 |
| `WORKBUDDY_REFRESH_TOKEN_3` | 第 3 个账号（最多支持到 `_10`） |

也可以全部按编号命名（`_1`、`_2`…），`_1` 与 `WORKBUDDY_REFRESH_TOKEN` 同时存在且是同一账号时会自动合并去重。运行时会依次处理所有账号，日志用 `账号1`、`账号2` 区分；Bark 推送会按账号分块并附汇总。

- 删除某个 `WORKBUDDY_REFRESH_TOKEN_N` 后，下一轮会自动把该账号从令牌池中移除；
- 重新登录某账号后，直接更新对应编号的 Secret 即可（脚本按令牌签发时间取较新的那份，不会被旧值覆盖）；
- 账号内的补签/礼包等本地状态均按账号 UID 哈希隔离，互不影响。

Actions 页面 → **Run workflow**：
- `audit_only = false`：正常执行（签到 → 成长任务 → 互动玩法 → 领奖 → 推送），约 30~60 秒
- `audit_only = true`：只做活动体检，不执行任务、不发埋点

### 定时触发

2 个错峰 cron（北京时间 09:17 / 20:43），`concurrency` 串行去重。
每次运行先执行国内版（签到 + 成长任务 + 派 Buddy），再按顺序执行国际版签到；
国际版未配置凭据时自动跳过，国内版异常不阻断国际版。

### 国际版（可选）

国际版支持 Google 账号与 GitHub 注册登录的账号，与国内版接口、凭据完全独立。
本人本地运行 `python workbuddy_global_login.py`，在浏览器打开授权链接后
选择 Google 或 GitHub 完成登录，把终端输出的 `WORKBUDDY_GLOBAL_TOKEN` 值
填入同名 Actions Secret（格式 `uid:AT:RT`，多个账号换行分隔，日志只显示「国际版账号1/2」）。
国际版仅签到与积分查询，复用 `BARK_URL` 发送一行精简通知；
`audit_only=true` 时只查状态不签到，凭据失效仅告警、不影响国内版运行结果。

> ℹ️ GitHub 会对**连续 60 天没有任何提交活动**的公开仓库自动停用 `schedule`。
> 本工作流每次运行都会加密回写令牌池，并在距上次心跳 ≥ 20 天时更新 `.state/heartbeat` 提交，因此不会触发该限制。
>
> ⚠️ 2026-12 平台曾出现「私有仓库 schedule 不创建运行」的情况，本仓库已迁移为公开仓库。
> 若 Actions 列表里长期只有 `workflow_dispatch` 记录、没有任何 `schedule` 记录：
> 1. 确认 Actions 页工作流为启用状态（没有 disabled 提示）、默认分支为 `main`；
> 2. 手动点一次 **Run workflow** 可恢复注册，或对 workflow 做一次 disable → enable；
> 3. 仍未触发可接外部定时（如 cron-job.org）调用
>    `POST https://api.github.com/repos/phyasiko/WorkBuddy-Daily/actions/workflows/workbuddy.yml/dispatches`，
>    Body `{"ref":"main"}`，用仅授予本仓库 `Actions: write` 的 fine-grained PAT 即可。

## 运行日志与通知

- **实时日志**：`PYTHONUNBUFFERED=1` + `python -u` + 逐行 flush；每个任务前有 `▶️ 执行: 任务名`，超过 1 秒有 `⏱️ 用时`，无操作会写 `ℹ️ 无操作`，结尾输出 `🏁 本次运行完成，总用时`。
- **Job Summary**：运行结束把完整报告写入 Actions 页面顶部的 Summary，不必翻日志。
- **推送报告**（Bark / PushPlus 等）：积分与到期提醒、本轮积分变化、成长等级/连签、Buddy 与旅行状态、本轮执行、实际待办；体检模式额外输出完整任务清单与已下线活动。
- **公开输出脱敏**：Actions 日志、Job Summary 与推送里只显示 `账号1`、`账号2` 这类别名，不出现手机号（连续期日志与体检段落也不显示）。
- **Bark 精简版**：标题直接给结论（如「已签到 · 连签 3 天」），副标题显示积分 / 成长进度 / 时间；正文按「今日状态 → 实际待办 → 本轮完成 → 积分到期」分块，只输出有内容且可操作的块，块间空行、每行控制在手机一屏宽度内；一次性任务与每日重复的「跳过」项不进日常通知，Buddy 与旅行状态替代「领取 Buddy」；完整清单、已下线活动仅在 `audit_only=true` 体检模式显示。

## 命令行

```bash
python workbuddy_daily.py                # 全流程
python workbuddy_daily.py --query        # 仅查询积分/用量/成长
python workbuddy_daily.py --refresh      # 仅刷新 Token
python workbuddy_daily.py --audit        # 仅活动体检（只读）
python workbuddy_daily.py --sign-retry-only
python workbuddy_daily.py --tasks checkin,travel    # 白名单子任务
python workbuddy_daily.py --skip-tasks lottery      # 跳过子任务
```

`WORKBUDDY_TASKS` / `WORKBUDDY_SKIP_TASKS` 常用代号：
`checkin` 每日签到、`travel` 旅行、`lottery` 抽奖、`redeem` 连登兑换、`makeup` 补签、`gift` 礼包补偿、`badges` 徽章、`blindbox` 盲盒、`buddy_info` Buddy 信息、`discover` 发现应用。

## 主要环境变量

| 变量 | 说明 |
| :--- | :--- |
| `WORKBUDDY_REFRESH_TOKEN` | 必填，多账号换行分隔，格式 `手机号:AT:RT` |
| `WORKBUDDY_TASKS` / `WORKBUDDY_SKIP_TASKS` | 子任务白名单/黑名单 |
| `WORKBUDDY_NOTIFY` | `always`（默认）/ `fail` / `0` |
| `BARK_URL` / `PUSHPLUS_TOKEN` / `WXPUSHER_*` / `SERVERCHAN_SENDKEY` / `WECOM_WEBHOOK` / `DINGTALK_WEBHOOK` | 推送渠道（配一个即可） |
| `WORKBUDDY_ACTIVITY_AUDIT` | 设为 `0` 关闭活动体检 |
| `WORKBUDDY_AUDIT_ONLY` | 设为 `1` 只体检不执行任务 |
| `WORKBUDDY_DESKTOP_VERSION` | 手动锁定桌面版本（默认自动查官网最新版） |
| `WORKBUDDY_DESKTOP_VERSION_AUTO` | 设为 `0` 关闭官网版本自动查询 |
| `WORKBUDDY_MP_VERSION` / `WORKBUDDY_APP_VERSION` | 小程序 / App 版本覆盖（默认 2.14.0） |

桌面端版本由脚本启动时查询公开接口 `https://www.workbuddy.cn/v2/update?platform=workbuddy-win32-x64-user` 自动跟进。

## 仓库文件

| 文件 | 说明 |
| :--- | :--- |
| `workbuddy_daily.py` | 主脚本（签到 + 成长中心 + 互动玩法 + 体检 + 推送） |
| `.github/workflows/workbuddy.yml` | GitHub Actions 定时/手动工作流 |
| `workbuddy_login.py` | 短信登录获取令牌工具（需要重新登录时用） |
| `workbuddy_global.py` | 国际版每日签到与积分查询（独立运行） |
| `workbuddy_global_login.py` | 国际版 Google OAuth 本地登录工具 |
| `test_workbuddy_daily.py` / `test_workbuddy_global.py` | 通知与国际版签到的行为回归测试 |
| `wb_refresh_tokens.json.enc` | 令牌池密文（运行后自动回写；明文不落仓库） |
| `.state/heartbeat` | 仓库活跃心跳（防止公开仓库 60 天无活动被停用 schedule） |
| `LICENSE` / `NOTICE.md` | 许可与声明 |

> 🔐 敏感信息约定：手机号、AT/RT、推送地址等只放 Actions Secrets；仓库内不要提交 `wb_refresh_tokens.json` 等明文凭据。

## 许可

基于 [L0NE-6/WorkBuddy-Daily](https://github.com/L0NE-6/WorkBuddy-Daily) 修改，沿用 MIT License，版权与免责声明见 `LICENSE`、`NOTICE.md`。
