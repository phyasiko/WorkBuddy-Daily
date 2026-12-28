#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🌱 WorkBuddy Daily - 全能签到脚本 v3.62
════════════════════════════════════════════════════════════════

📌 这是什么
   一个脚本搞定 WorkBuddy 全部自动化：Token 自动续期、积分/用量查询、每日签到、
   成长中心任务自动领奖、互动玩法（旅行/盲盒/抽奖/兑换/补签/礼包/徽章）、活动体检、
   多渠道推送，全部无人值守。

   2026-12 核对结果：服务端成长计划任务只剩 3 项，星巴克协作（11-16 结束）与记者节
   福利（11-30 结束）已下线，旧的 23 项云端任务 / 7 项链式任务均已从本脚本移除。

✨ 特性
   🔐 Token 永续     只配一个刷新令牌变量，脚本自动续期（90 天滚动，永不过期）
   ✅ 每日签到       Buddy 加油站每日 100 积分；先查状态，仅在未签时领取
   🌱 成长任务       领取 Buddy（前置）· 体验发现应用 · 关注公众号/视频号（需人工）
   🎮 8 项互动玩法   抽奖、盲盒、Buddy 信息、派猫猫旅行、连签兑换、补签卡、礼包补偿、徽章
   🩺 活动体检       只读盘点成长中心任务 + 每日签到状态，详情写入推送
   💰 三类查询       积分套餐（剩余/总量/已用）、用量统计、成长数据（等级/连签/能量）
   🎁 自动领奖       按进度扫描全部已达标任务并补领
   📢 多渠道推送     PushPlus / Bark / WxPusher / Server酱 / 企业微信 / 钉钉 / 青龙默认通知
   🧩 幂等安全       重复运行只补缺口，不会重复领取或重复操作
   🔄 API 重试       网络/5xx 自动指数退避重试，写动作间隔可调（--gap）
   🐧 青龙友好       纯 API 直接跑，无需浏览器或客户端

🚀 使用方法（GitHub Actions，仓库当前用法）
   1. Secrets 配置 WORKBUDDY_REFRESH_TOKEN（必填，第1个账号）；多账号再加
      WORKBUDDY_REFRESH_TOKEN_2、_3…（每个 Secret 一个账号的 手机号:AT:RT）
      + BARK_URL 等推送变量（可选）
   2. Actions 页面点 Run workflow，或等定时计划（每天 7 个错峰时间点）
   3. 运行中日志实时输出（▶️开始 / ⏱️耗时 / 🏁总结），结束后写入 Job Summary 并推送报告

🚀 使用方法（青龙面板三步）
   1. 上传脚本     workbuddy_daily.py
   2. 设置变量     WORKBUDDY_REFRESH_TOKEN = 每行一个 "手机号:AT:RT"（多账号换行分隔）
   3. 定时任务     0 7,12 * * *    日常全流程

⌨️ 命令行参数
   python workbuddy_daily.py               全流程：续期 → 查询 → 签到 → 玩法 → 领奖
   python workbuddy_daily.py --refresh     仅刷新所有账号 Token
   python workbuddy_daily.py --query       仅查询积分/用量/成长
   python workbuddy_daily.py --audit       只做活动体检（只读），不执行任何任务
   python workbuddy_daily.py --sign-retry-only
                                           只处理已到点的签到补签，不跑完整任务
   python workbuddy_daily.py --only 3      只跑第 3 个账号
   python workbuddy_daily.py --gap 2.0     写动作间隔秒数（默认 1.5，最低 1.0）
   python workbuddy_daily.py --tasks checkin,travel        只跑白名单子任务
   python workbuddy_daily.py --skip-tasks lottery,redeem  跳过指定子任务

🔑 环境变量
   WORKBUDDY_REFRESH_TOKEN   【必填】第1个账号刷新令牌（手机号:AT:RT）
   WORKBUDDY_REFRESH_TOKEN_1.._10  【可选】按账号编号的刷新令牌，每个 Secret 一个账号
   WORKBUDDY_TASKS           【可选】白名单：只跑列出的子任务（逗号/空格分隔）
   WORKBUDDY_SKIP_TASKS      【可选】黑名单：跳过列出的子任务
     常用代号：checkin 每日签到 / travel 旅行 / lottery 抽奖 / redeem 连登兑换
               gift 礼包补偿 / makeup 补签 / badges 徽章 / blindbox 盲盒
               buddy_info Buddy信息 / discover 发现应用
     例：只想每天做签到+旅行 → WORKBUDDY_TASKS=checkin,travel
   PUSHPLUS_TOKEN            【可选】PushPlus 推送（微信）
   BARK_URL                  【可选】Bark 推送（iOS），如 https://api.day.app/xxxxxxxx
   WXPUSHER_APP_TOKEN        【可选】WxPusher 应用令牌（AT_ 开头）
   WXPUSHER_UID              【可选】WxPusher 用户 UID（UID_ 开头，多个用逗号分隔）
   SERVERCHAN_SENDKEY        【可选】Server酱 微信推送（免费每天 5 条）
   WORKBUDDY_NOTIFY          【可选】推送策略：always（默认）/ fail / 0 关闭
   WECOM_WEBHOOK             【可选】企业微信群机器人
   DINGTALK_WEBHOOK          【可选】钉钉群机器人 webhook
   DINGTALK_SECRET           【可选】钉钉加签密钥
   QL_CLIENT_ID/SECRET / QL_URL / QL_DIR / QL_TOKEN
                             【可选】青龙面板默认通知
   WORKBUDDY_MAKEUP_MAX_PER_RUN   【可选】每轮最多补签几张（默认 1，最多 10）
   WORKBUDDY_BENEFIT_STATE         【可选】补偿/礼包本地期次防重文件路径
   WORKBUDDY_SIGN_RETRY            【可选】签到瞬时失败补签状态文件路径
   WORKBUDDY_STATE_DIR             【可选】状态文件目录（默认脚本同级目录）
   WORKBUDDY_ACTIVITY_CHAT_FALLBACK 【可选】热力图未计分时是否补一次真实对话（默认 1）
   WORKBUDDY_ACTIVITY_FORCE_CHAT    【可选】强制直接调免费模型完成一次对话点亮热力图（默认 0）
   WORKBUDDY_ACTIVITY_AUDIT=0      关闭活动体检（默认开）
   WORKBUDDY_AUDIT_ONLY=1 / --audit 只做体检并推送，不执行任务

获取变量值（首次必看）
   ⚠️ WorkBuddy 5.6.2+ 客户端认证文件里的 accessToken/refreshToken 可能是
      AES-256-GCM 加密信封，直接拷贝无法使用 —— 请改用 python workbuddy_login.py
      （短信登录，直接下发明文）。
   桌面端文件路径：
       C:/Users/你的用户名/AppData/Local/CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info
      ※ 新版文件名是 workbuddy-desktop-ai.info，两个都找一下
   搜索 accessToken 和 refreshToken，拼成一行：
       手机号:AT那串:RT那串
   ⚠️ 顺序不能反，AT 和 RT 之间用英文冒号分隔；RT 是唯一续期凭据，切勿泄露

📦 任务清单（2026-12 当前）
   ☁️ 成长中心任务（服务端实际下发 3 项）
      · 领取一只 Buddy（新手任务，前置）
      · 体验 WorkBuddy「发现应用」
      · 关注「腾讯 WorkBuddy」公众号与视频号（需微信人工关注满 24h）
   🎮 互动玩法（8 项，接口仍在线）
      抽奖 · 盲盒 · Buddy信息 · 派猫猫旅行 · 连签兑换 · 补签卡 · 礼包补偿 · 徽章
   ✂️ 已下线并从脚本移除
      星巴克协作（2026-11-16 结束）· 记者节福利（2026-11-30 结束）
      旧版 23 项云端任务 / 7 项链式任务（2026-12 起不再下发，任务页只认 3 项）

⚙️ 特别之处
   · 续期节奏：距上次刷新 >10 天 或 AT 7 天内过期，自动刷新；RT 每次轮换并落盘
   · 签到判定：先查 activity-status，仅在活动期且今日未签时领取
   · 签到读数：签到连签（streak_days）与活跃连签（热力图 streak）分开显示
   · 前置依赖：accept 报 prerequisite not met 时先补跑前置任务再重试
   · 活动体检：只读盘点成长中心任务 + 每日签到；--audit / WORKBUDDY_AUDIT_ONLY 可单独运行
   · 领奖：按 progress 达标自动补领，回执确认到账
   · 旅行领奖：claim 携带服务端 record_id，只有回执含 reward_credit 才确认到账
   · 补签日历：按服务端 today/launch_date/当月边界选断点，默认补最近一张
   · 礼包补偿：先查 active/claimed/credit_num，按回执 credit 判定本次到账
   · 凭据失效隔离：AT/RT 过期或格式错只跳过该账号，不整轮崩溃
   · 瞬时错误重试：网络与 5xx 做有界重试；签到 10001「稍后重试」跨进程排队补签
   · 凭据体检：续期前检查 RT/AT 结构与签发域，提前提示粘错/截断
   · 推送渠道：配了哪个推哪个；Server酱兼容 sctp 方糖通道；青龙兼容新旧两种通知接口
   · 数据文件：wb_refresh_tokens.json 等自动生成，无需手动管理

📄 依赖：requests（pip3 install requests）

🔒 隐私说明
   脚本不含任何账号、手机号、Token 或设备信息，所有凭据均由环境变量注入。
"""
import sys, os, re, json, math, time, uuid, base64, hashlib, hmac, threading, datetime
from contextlib import contextmanager
import errno
import requests


class TransientError(RuntimeError):
    """网络/5xx 可重试错误。"""

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass
try:
    from requests.packages.urllib3.exceptions import InsecureRequestWarning
    requests.packages.urllib3.disable_warnings(InsecureRequestWarning)
except Exception:
    pass

BASE = "https://www.workbuddy.cn"
CBDOMAIN = "https://www.codebuddy.cn"   # codebuddy 域
CREDITS_PAGE_SIZE = 100
CREDITS_PRODUCT_CODE = "p_tcaca"
CREDITS_PACKAGE_STATUS = (0, 3)
CREDITS_EXPIRY_WINDOW_DAYS = 365 * 101
WEB_CONVERSATIONS_PATH = "/console/webchat/conversations"
WEB_CONVERSATION_ACTIVE_STATUSES = ("working", "creating", "pending")
WEB_CONVERSATION_PRUNE_KEEP = 8
# —— 版本指纹可由真机实测覆盖（默认值 = 当前内置值，零行为变化）——
# 官方按指纹里的版本号判据（旧版本会被判"版本不够"而静默丢弃）。
# 真机确认后在仓库 Variables 里设对应变量即可生效，无需改代码：
#   WORKBUDDY_DESKTOP_VERSION  桌面端版本（默认 5.12.3，运行时自动跟进官网）
#   WORKBUDDY_MP_VERSION       小程序主版本（默认 2.14.0）
#   WORKBUDDY_MP_SUB_VERSION   小程序子版本/发射点（默认 2.14.0）
#   WORKBUDDY_APP_VERSION      App 版本（iOS/Android，默认 2.14.0）
def _ver(name, default):
    return (os.environ.get(name) or "").strip() or default


def _query_desktop_version_online(default="5.12.3"):
    """从官网公开 /v2/update 接口取当前最新桌面版本（三段式）。

    接口 https://www.workbuddy.cn/v2/update?platform=workbuddy-win32-x64-user 免鉴权，
    返回 {"version": "5.13.2.46730741", ...}；取前三段做指纹版本。
    关闭动态：WORKBUDDY_DESKTOP_VERSION_AUTO=0；失败自动回退 default。
    """
    if _ver("WORKBUDDY_DESKTOP_VERSION_AUTO", "1").lower() in ("0", "off", "no", "false"):
        return default
    print("🔎 [版本] 正在从官网获取最新桌面端版本…", flush=True)
    try:
        _s = requests.Session()
        _s.trust_env = False
        r = _s.get(BASE + "/v2/update",
                   params={"platform": "workbuddy-win32-x64-user"},
                   timeout=8, verify=False)
        if r.status_code == 200:
            d = r.json()
            if not isinstance(d, dict):
                d = {}
            raw = str(d.get("version") or d.get("productVersion") or "")
            m = re.match(r"\s*(\d+\.\d+\.\d+)", raw)
            if m:
                got = m.group(1)
                if got != default:
                    print("🔄 [版本] 桌面版本已自动跟进官网: %s → %s" % (default, got))
                return got
    except Exception as _e:
        print("⚠️ [版本] 官网版本查询失败(%s)，沿用 %s" % (str(_e)[:60], default))
    return default


# 桌面版本优先级：显式环境变量 > 官网动态获取 > 内置默认。
# 官网接口免鉴权、随官方发版自动更新，故默认开启，不再需要手动固定版本号。
_locked_desktop_ver = (os.environ.get("WORKBUDDY_DESKTOP_VERSION") or "").strip()
DESKTOP_VERSION_CN = _locked_desktop_ver or _query_desktop_version_online("5.12.3")
WORKBUDDY_UA_CN = "WorkBuddy/%s WorkBuddy/%s CLI/2.181.0" % (DESKTOP_VERSION_CN, DESKTOP_VERSION_CN)
# 5.12.3 官方分发包 cli/product.json 的 genieVersion / commit / date：
#   genieVersion = 5.12.3
#   commit       = ecf7b820832c1ea9d8139651012fe64f67514636
#   date         = 2026-12-02T17:49:27.233Z → 1796233767233
# 2026-12 起「发现应用」类任务要求电脑端 ≥ 5.12.3，旧 5.9.3 指纹会被判版本不够。
# 上一组 5.9.3 三元组（d4692421… / 1793093056315）来自 5.9.3 真机 /v2/report 实采。
# 版本号会自动跟进官网，但 commit/releaseDate 与具体版本强绑定、接口未直接给出，
# 故仍用真机实采值；真机若确认了新版本对应的 commit/date，可用下面两个变量配套覆盖：
#   WORKBUDDY_DESKTOP_COMMIT    → DESKTOP_COMMIT_CN
#   WORKBUDDY_DESKTOP_RELEASE   → DESKTOP_RELEASE_CN（毫秒时间戳）
DESKTOP_COMMIT_CN = _ver("WORKBUDDY_DESKTOP_COMMIT", "ecf7b820832c1ea9d8139651012fe64f67514636")
_release_override = (os.environ.get("WORKBUDDY_DESKTOP_RELEASE") or "").strip()
try:
    DESKTOP_RELEASE_CN = int(_release_override) if _release_override else 1796233767233
except ValueError:
    DESKTOP_RELEASE_CN = 1796233767233
UA = WORKBUDDY_UA_CN

# ---------- 任务代码 → 中文名映射 ----------
TASK_NAME_CN = {
    # 2026-12 当前服务端实际下发的成长任务（其余历史任务已下线并清理）
    "wb_finder_follow": "关注公众号 / 视频号",
    "wb_wechat_oa_subscribe_task": "关注公众号",
    "Buddy_APP_Click": "体验发现应用",
    "first_buddy": "领取Buddy",
}

# 一次性新手任务完成后不再占据日常通知；体检模式仍展示完整状态。
ONETIME_TASK_CODES = {"first_buddy"}
MANUAL_TASK_CODES = {"wb_finder_follow", "wb_wechat_oa_subscribe_task"}
_TASK_STATE_RANK = {"未解锁": -1, "未接受": 0, "进行中": 1, "已达标待领": 2, "已领奖": 3}

# 等级/徽章任务（客户端只读，脚本不执行，仅用于日志归类与提示）
LEVEL_TASK_CODES = {
    "first_chat", "skill_installed", "wechat_linked",
    "expert_summoned", "template_used",
}


def task_cn(code):
    return TASK_NAME_CN.get(code, code)






def _as_int(value, default=0):
    """把接口里可能为字符串/浮点的数字安全转成 int。"""
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        pass
    try:
        return int(float(value))
    except (TypeError, ValueError, OverflowError):
        return default


def _new_conversation_id():
    """官方会话级 ID：UUID v4（36 字符，带横线）。"""
    return str(uuid.uuid4())


def _new_message_id():
    """官方消息/请求级 ID：32 hex，前 48 bit 为毫秒时间戳。"""
    return "%012x%s" % (int(time.time() * 1000), uuid.uuid4().hex[:20])


def _api_code_ok(code):
    """常见成功业务码：0 / 200，兼容字符串形态。"""
    return code in (0, 200, "0", "200")


def _dig(obj, key):
    """在 data/result/response 等常见信封里递归查找字段。"""
    if isinstance(obj, dict):
        if key in obj and obj[key] is not None:
            return obj[key]
        for wrapper in ("data", "result", "resp", "response"):
            nested = obj.get(wrapper)
            if isinstance(nested, dict):
                found = _dig(nested, key)
                if found is not None:
                    return found
    return None


def _env_enabled(name, default=True):
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() not in ("0", "false", "no", "off", "")


QQ_TPL = "cb_y5Dy46tPQGGWtueMxXbe"          # 企鹅教师助手模板


# ---------- 专家市场数据（内联，无需外部模块） ----------












# ---------- 账号 ----------
# ---------- Token 自动续期（内联实现，无需外部文件） ----------
REFRESH_URL = "https://copilot.tencent.com/v2/plugin/auth/token/refresh"
REFRESH_DOMAIN = "www.workbuddy.cn"


def _state_dir():
    """状态文件目录：`WORKBUDDY_STATE_DIR` 优先，未设置时用脚本同级目录（原行为）。

    默认行为保持不变；需要把状态放进数据卷/持久目录时（容器、只读的脚本目录、
    面板类调度器升级会覆盖脚本目录）设这个变量，避免轮换后的令牌库随脚本一起
    被替换掉、下次运行又只能从环境变量里那份更旧的 RT 重新自举。
    """
    custom = os.environ.get("WORKBUDDY_STATE_DIR", "").strip()
    if custom:
        try:
            os.makedirs(custom, exist_ok=True)
        except Exception:
            pass
        return custom
    return os.path.dirname(os.path.abspath(__file__))


STATE_DIR = _state_dir()
REFRESH_STORE = os.path.join(STATE_DIR, "wb_refresh_tokens.json")
TOKEN_FILE = os.path.join(STATE_DIR, "WORKBUDDY_ACCESS_TOKEN.txt")
BENEFIT_STATE_FILE = os.path.join(STATE_DIR, "workbuddy_benefit_state.json")
SIGN_RETRY_FILE = os.path.join(STATE_DIR, "workbuddy_sign_retry.json")
SIGN_RETRY_DELAYS = (10 * 60, 40 * 60)


# 固定锁文件不可删除：所有进程必须锁住同一个文件，而不是原子替换的状态文件。
_TOKEN_STORE_THREAD_LOCK = threading.Lock()


@contextmanager
def _token_store_lock():
    """串行化同一状态目录的线程与进程；持锁期间可安全读取、续期和写回。"""
    with _TOKEN_STORE_THREAD_LOCK:
        fd = os.open(REFRESH_STORE + ".lock", os.O_RDWR | os.O_CREAT, 0o600)
        try:
            if os.name == "nt":
                import msvcrt
                # 锁住固定偏移，即使锁文件为空也可以锁住文件尾之后的字节。
                while True:
                    try:
                        os.lseek(fd, 0, os.SEEK_SET)
                        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                        break
                    except OSError as exc:
                        if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                            raise
                        time.sleep(0.05)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                yield
            finally:
                if os.name == "nt":
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _write_refresh_recovery(store):
    """先写同目录恢复副本；发生替换故障时保留已轮换的令牌。"""
    tmp = REFRESH_STORE + ".tmp-" + uuid.uuid4().hex
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(store, handle, ensure_ascii=False, indent=1)
    return tmp


def _save_refresh_store(store):
    os.replace(_write_refresh_recovery(store), REFRESH_STORE)


def _load_refresh_store():
    with open(REFRESH_STORE, encoding="utf-8") as handle:
        return json.load(handle)



def _jwt_claims(tok):
    """本地解 JWT payload（不验签）：返回 dict；失败返回 {}。

    自包含（不依赖文件后面定义的辅助函数）——自举 _bootstrap_store() 在模块加载早期
    就会调到它。
    """
    try:
        seg = (tok or "").split(".")
        if len(seg) != 3:
            return {}
        s = seg[1]; s += "=" * (4 - len(s) % 4)
        d = json.loads(base64.urlsafe_b64decode(s))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _token_kind(tok):
    """按 JWT 的 typ 判定类型：'AT'（typ=Bearer）/ 'RT'（typ=Offline）/ ''（未知）。

    实测 CN 站：AT=Bearer、RT=Offline——用户只粘一个 token 时靠它自动归位。
    """
    return {"Bearer": "AT", "Offline": "RT"}.get(str(_jwt_claims(tok).get("typ", "")), "")


def _token_user(tok):
    """从 token 的 preferred_username 取手机号（AT:RT 没写手机号时用）；取不到返回 ''。"""
    return str(_jwt_claims(tok).get("preferred_username") or "").strip()


def mask_phone(s):
    """手机号脱敏：隐藏中间 7 位，保留前 2 后 2（如 13800138000 → 13*******00）。
    非 11 位数字原样返回（如账号名"账号1"、昵称等不受影响）。"""
    s = str(s).strip()
    if len(s) == 11 and s.isdigit():
        return s[:2] + "*******" + s[-2:]
    return s


def _account_identity(user, at="", rt=""):
    """返回账号稳定身份：优先 JWT subject，其次显式 user（手机号/备注）。

    只用于启动时合并环境变量账号，不能让轮换后的 RT 参与身份判断——
    RT 每次刷新都会变化，用它会重复新增账号并覆盖已轮换的令牌。
    无稳定身份时返回空字符串，调用方必须保留 store 里的现有账号。
    """
    for tok in (at, rt):
        sub = str(_jwt_claims(tok).get("sub") or "").strip()
        if sub:
            return "sub:" + sub
    for tok in (at, rt):
        name = str(_jwt_claims(tok).get("preferred_username") or "").strip()
        if name:
            return "user:" + name
    user = str(user or "").strip()
    return "user:" + user if user else ""


def _token_issued_at(tok):
    """返回 JWT 签发时间 iat（无则 exp，再无则 0），用于判断两份 RT 谁更新。

    重新登录会拿到更新鲜的 RT；轮换后的 store RT 也比旧环境变量更新鲜。
    两者字符串不同、身份相同，靠签发时间决定该覆盖还是保留。
    """
    c = _jwt_claims(tok)
    try:
        return int(c.get("iat") or c.get("exp") or 0)
    except (TypeError, ValueError):
        return 0


# 支持按账号编号的 GitHub Secrets：
#   WORKBUDDY_REFRESH_TOKEN           兼容旧配置（第 1 个账号）
#   WORKBUDDY_REFRESH_TOKEN_1 ... _10 每个账号一个 Secret
ENV_TOKEN_PREFIX = "WORKBUDDY_REFRESH_TOKEN_"
ENV_TOKEN_SLOTS = ("WORKBUDDY_REFRESH_TOKEN",) + tuple(
    "%s%d" % (ENV_TOKEN_PREFIX, i) for i in range(1, 11))


def _env_token_sources():
    """返回 [(slot_name, raw_value)]；只包含非空变量。"""
    out = []
    for slot in ENV_TOKEN_SLOTS:
        raw = str(os.environ.get(slot, "") or "").strip()
        if raw:
            out.append((slot, raw))
    return out


def _env_raw_tokens():
    """把全部槽位的凭据拼成多行文本，供解析/诊断复用。"""
    return "\n".join(raw for _, raw in _env_token_sources())


def _parse_env_tokens(raw):
    """解析环境变量：支持换行、@ 或青龙同名变量拼接的 &；每项返回 (手机号, AT, RT)。

    合法形态（引号/首尾空格会被清理）：
      手机号:AT:RT      ← 推荐（AT 可留空 → 手机号::RT）
      手机号:RT
      AT:RT             ← 没写手机号：自动从 AT 的 preferred_username 反推
      纯 AT / 纯 RT     ← 按 JWT typ 自动识别（AT=Bearer / RT=Offline）
    """
    items = []
    if not raw:
        return items
    for line in raw.replace("@", "\n").replace("&", "\n").splitlines():
        line = line.strip().strip('"').strip("'").strip()
        if not line:
            continue
        if "$wbEncrypted" in line or '"envelope"' in line:
            # 新版客户端（5.6.2+）加密信封——不是凭据，丢弃后由启动诊断明确指出
            continue
        # maxsplit=2：RT 里若含冒号也不会被截断（旧写法取 parts[2] 会丢尾巴）
        parts = line.split(":", 2)
        if len(parts) == 3:
            items.append((parts[0].strip(), parts[1].strip(), parts[2].strip()))
        elif len(parts) == 2:
            a, b = parts[0].strip(), parts[1].strip()
            if a.startswith("eyJ"):      # AT:RT（漏写手机号）→ 从 AT 里取
                items.append((_token_user(a), a, b))
            else:                        # 手机号:RT
                items.append((a, "", b))
        else:
            kind = _token_kind(line)
            if kind == "RT":
                items.append(("", "", line))
            elif kind == "AT" or line.startswith("eyJ"):
                items.append((_token_user(line), line, ""))
            # 其余（明显不是 JWT 的内容）直接丢弃：由「未找到可用账号」的诊断输出指出问题
    return items


def _bootstrap_store():
    """自举：令牌池不存在时，从所有 WORKBUDDY_REFRESH_TOKEN[_N] 变量生成。"""
    with _token_store_lock():
        if os.path.exists(REFRESH_STORE):
            try:
                existing = _load_refresh_store()
                if not isinstance(existing, dict):
                    raise ValueError("令牌池格式错误")
                if existing:
                    return
            except (OSError, ValueError, TypeError) as exc:
                print("❌ 无法安全读取令牌池，跳过自举: %s" % str(exc)[:80])
                return
        store = {}
        identities = {}
        for slot, raw in _env_token_sources():
            for user, at, rt in _parse_env_tokens(raw):
                if not (rt or at):      # 只有 AT 也收：能跑到 AT 过期为止（无法续期）
                    continue
                ident = _account_identity(user, at, rt)
                if ident and ident in identities:
                    old_key = identities[ident]
                    old = store.get(old_key) or {}
                    if rt and (rt == old.get("refresh_token")
                               or _token_issued_at(rt) >= _token_issued_at(old.get("refresh_token", ""))):
                        store[old_key] = {"refresh_token": rt,
                                          "access_token": at or old.get("access_token", ""),
                                          "slot": slot}
                    continue
                key = user or (_token_user(at) if at else "acct-%d" % (len(store) + 1))
                if key in store:
                    base = key
                    suffix = 2
                    while key in store:
                        key = "%s-%d" % (base, suffix)
                        suffix += 1
                store[key] = {"refresh_token": rt, "access_token": at, "slot": slot}
                if ident:
                    identities[ident] = key
        if store:
            _save_refresh_store(store)
            print("📝 已自动生成 wb_refresh_tokens.json（%d 个账号）" % len(store))


_bootstrap_store()


def _jwt_payload_local(tok):
    """本地解 JWT payload（不验签，仅用于体检与取名）。失败返回 {}。"""
    try:
        seg = tok.split(".")
        if len(seg) != 3:
            return {}
        s = seg[1]; s += "=" * (4 - len(s) % 4)
        d = json.loads(base64.urlsafe_b64decode(s))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _token_sanity(rt, at):
    """凭据本地体检：把 RT/AT 的结构问题翻译成可执行的排障提示（不联网）。

    合法 CN WorkBuddy 凭据（实测 2026-09-28）：
      · AT：RS256 JWT，typ=Bearer，iss 为 codebuddy.cn 或 workbuddy.cn 的 copilot realm
      · RT：HS512 JWT，typ=Offline，iss/aud 同为上述 realm，azp=console
    服务端对不合规凭据只回一句 12153 ... token format error，这里提前说清楚是哪一种。
    """
    tips = []
    for name, tok in (("RT", rt), ("AT", at)):
        tok = (tok or "").strip()
        if not tok:
            continue
        if "$wbEncrypted" in tok or '"envelope"' in tok:
            tips.append("%s 是 WorkBuddy 5.6.2+ 的 AtRestEncryption 加密信封（不是明文 JWT）——密钥只驻留" 
                        "客户端进程内存，无法直接使用；请用 python workbuddy_login.py（短信登录）获取明文凭据" % name)
            continue
        if not tok.startswith("eyJ") or tok.count(".") != 2:
            tips.append("%s 不是 eyJ 开头的三段式 JWT（长度 %d）——被截断、带了引号/空格，或粘错了字段" % (name, len(tok)))
            continue
        pl = _jwt_payload_local(tok)
        typ = str(pl.get("typ", ""))
        iss = str(pl.get("iss", ""))
        if name == "RT" and typ and typ != "Offline":
            tips.append("RT 的 typ=%s（应为 Offline）——%s" % (
                typ, "很可能把 AT 粘到了 RT 位置，正确顺序是 手机号:AT:RT" if typ == "Bearer" else "字段粘错了"))
        if name == "AT" and typ and typ != "Bearer":
            tips.append("AT 的 typ=%s（应为 Bearer）——AT/RT 可能写反了" % typ)
        if iss and iss not in (
                "https://www.codebuddy.cn/auth/realms/copilot",
                "https://www.workbuddy.cn/auth/realms/copilot",
                "https://copilot.tencent.com/auth/realms/copilot"):
            tips.append("%s 的签发域是 %s，不在已知的国内 WorkBuddy 签发域中，请核对凭据来源" % (name, iss[:70]))
    return tips


def jwt_user(tok):
    try:
        pay = tok.split(".")[1]; pay += "=" * (4 - len(pay) % 4)
        return json.loads(base64.urlsafe_b64decode(pay)).get("preferred_username", "?")
    except Exception:
        return "?"


def uid_of(tok):
    try:
        return json.loads(base64.urlsafe_b64decode(tok.split(".")[1] + "==")).get("sub", "")
    except Exception:
        return ""


def refresh_one(rt, at=""):
    """刷新单个 RT，返回 (新 AT, 新 RT) 或 (None, 错误信息)。

    CN 刷新端点同时要求当前 AT 与账号身份头；AT/uid 缺失时只保留
    旧的 RT 刷新形态，不伪造身份。
    """
    headers = {
        "X-Refresh-Token": rt,
        "X-Auth-Refresh-Source": "plugin",
        "Content-Type": "application/json",
        "X-Request-ID": _new_message_id(),
        "X-Domain": REFRESH_DOMAIN,
    }
    at = str(at or "").strip()
    if at:
        headers["Authorization"] = "Bearer " + at
        uid = str(uid_of(at) or "").strip()
        if uid:
            headers["X-User-Id"] = uid
    s = requests.Session(); s.trust_env = False
    r = s.post(REFRESH_URL, json={}, timeout=20, verify=False,
               headers=headers)
    d = r.json()
    inner = d.get("data") or {}
    if d.get("code") == 0 and inner.get("accessToken"):
        return inner["accessToken"], inner.get("refreshToken") or rt
    return None, str(d.get("msg", ""))[:120]


def refresh_all(verbose=True):
    """刷新 wb_refresh_tokens.json 中所有账号，重建 token 文件。返回 {user: at}"""
    with _token_store_lock():
        store = {}
        if os.path.exists(REFRESH_STORE):
            try:
                store = _load_refresh_store()
            except Exception:
                store = {}
        updated = {}
        for acct_no, (user, ent) in enumerate(list(store.items()), 1):
            rt = ent.get("refresh_token")
            if not rt:
                continue
            try:
                at, nrt = refresh_one(rt, ent.get("access_token", ""))
            except Exception as e:
                at, nrt = None, str(e)[:60]
            if not at and "revoked" in str(nrt).lower():
                # 令牌池里的 RT 被服务端吊销，而用户可能已经在环境变量里换了新的一行。
                # 池子一旦存在就不会再从环境变量导入（_bootstrap_store 只在缺失时跑），
                # 于是「换了 RT 还是失效」——这里显式回退一次（issue #71）。
                env_rt = ""
                try:
                    for _slot, _raw in _env_token_sources():
                        for eu, eat, ert in _parse_env_tokens(_raw):
                            if not ert:
                                continue
                            if (eu and eu == user) or (eat and _token_user(eat) == user):
                                env_rt = ert
                                break
                        if env_rt:
                            break
                except Exception:
                    env_rt = ""
                if env_rt and env_rt != rt:
                    if verbose:
                        print("   🔄 账号%d 令牌池 RT 已吊销，改用环境变量里的新 RT 重试" % acct_no)
                    try:
                        at, nrt = refresh_one(env_rt, ent.get("access_token", ""))
                    except Exception as e:
                        at, nrt = None, str(e)[:60]
            if at:
                store[user] = {**ent, "refresh_token": nrt or rt, "access_token": at,
                               "updated": time.strftime("%Y-%m-%d %H:%M")}
                _save_refresh_store(store)
                _rebuild_token_file(store)
                updated[user] = at
                if verbose:
                    print("   🔄 账号%d token已续期" % acct_no)
            elif verbose:
                print("   ⚠️ 账号%d 续期失败: %s" % (acct_no, nrt))
            time.sleep(1)
        return updated


def _rebuild_token_file(store):
    """按现有顺序更新 AT；使用 JWT 身份匹配，账号池键可为别名。"""
    entries = {key: ent.get("access_token", "") for key, ent in store.items()
               if isinstance(ent, dict) and ent.get("access_token")}
    subjects = {key: str(_jwt_claims(token).get("sub") or "") for key, token in entries.items()}
    users = {key: str(jwt_user(token) or "") for key, token in entries.items()}
    src = ""
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, encoding="utf-8") as handle:
            src = handle.read().strip()
    toks, matched = [], set()
    for token in src.split("@"):
        token = token.strip()
        if not token:
            continue
        sub = str(_jwt_claims(token).get("sub") or "")
        user = str(jwt_user(token) or "")
        candidates = [key for key, value in subjects.items() if sub and value == sub]
        if not candidates and user and user != "?":
            candidates = [key for key, value in users.items() if value == user]
        if not candidates and user in entries:
            candidates = [user]
        if len(candidates) == 1:
            key = candidates[0]
            if key in matched:
                continue
            matched.add(key)
            token = entries[key]
        if token not in toks:
            toks.append(token)
    for key, token in entries.items():
        if key not in matched and token not in toks:
            toks.append(token)
    if toks:
        with open(TOKEN_FILE, "w", encoding="utf-8") as handle:
            handle.write("@".join(toks))


def auto_refresh():
    """启动前自动续期：距上次刷新超10天(或AT快过期)的账号自动刷新"""
    with _token_store_lock():
        # 环境变量里的新RT合并进 store（支持多账号：WORKBUDDY_REFRESH_TOKEN + _1.._10）
        sources = _env_token_sources()
        if sources:
            try:
                store = _load_refresh_store() if os.path.exists(REFRESH_STORE) else {}
            except (OSError, ValueError, TypeError) as exc:
                print("❌ 无法安全读取令牌池，跳过环境变量合并: %s" % str(exc)[:80])
                return
            if not isinstance(store, dict) or any(not isinstance(ent, dict) for ent in store.values()):
                print("❌ 令牌池格式错误，跳过环境变量合并")
                return
            present_slots = {slot for slot, _ in sources}
            existing_identity = {}
            for key, ent in store.items():
                ident = _account_identity(
                    key, ent.get("access_token", ""), ent.get("refresh_token", ""))
                if ident:
                    existing_identity.setdefault(ident, key)
            added = 0
            changed = False
            for slot, raw in sources:
                for user, at, rt in _parse_env_tokens(raw):
                    if not (rt or at):
                        continue
                    ident = _account_identity(user, at, rt)
                    if not ident:
                        # 没有稳定身份：保留 store 里的现有账号，不用环境变量覆盖
                        continue
                    if ident in existing_identity:
                        # 相同稳定身份：重新登录拿到的新 RT 应覆盖旧令牌池。
                        # 用签发时间判断新旧，避免旧环境变量把已轮换的新 RT 又改回去。
                        old_key = existing_identity[ident]
                        ent = store.get(old_key)
                        if isinstance(ent, dict):
                            # 记录账号归属的 Secret 槽位（迁移旧池时也会补上）
                            if ent.get("slot") != slot:
                                ent["slot"] = slot
                                changed = True
                            if (rt and rt != ent.get("refresh_token", "")
                                    and _token_issued_at(rt) > _token_issued_at(ent.get("refresh_token", ""))):
                                ent["refresh_token"] = rt
                                if at:
                                    ent["access_token"] = at
                                changed = True
                        continue
                    key = user or (_token_user(at) if at else "env-%d" % (len(store) + 1))
                    if key in store:       # 同名但不是同一稳定身份：保留旧账号，另起键名
                        base = key
                        suffix = 2
                        while key in store:
                            key = "%s-%d" % (base, suffix)
                            suffix += 1
                    store[key] = {"refresh_token": rt or "", "access_token": at or "",
                                  "slot": slot}
                    existing_identity[ident] = key
                    added += 1
                    changed = True
            # 编号 Secret 被删除/清空后，同步移除其名下账号（旧单变量槽位不做自动删除，避免误删）
            removed = 0
            for key in list(store.keys()):
                ent = store[key]
                slot = ent.get("slot")
                if (isinstance(slot, str) and slot.startswith(ENV_TOKEN_PREFIX)
                        and slot not in present_slots):
                    del store[key]
                    removed += 1
                    changed = True
            if changed:
                _save_refresh_store(store)
                try:
                    _rebuild_token_file(store)
                except Exception as exc:
                    print("⚠️ 令牌池已更新，但 AT 文件重建失败: %s" % str(exc)[:80])
                if added:
                    print("📝 从环境变量新增 %d 个账号的刷新令牌" % added)
                if removed:
                    print("🧹 已移除 %d 个 Secret 已删除的账号" % removed)
        if not os.path.exists(REFRESH_STORE):
            return
        try:
            store = _load_refresh_store()
        except Exception:
            return
        now = time.time()
        due = {}
        for user, ent in list(store.items()):
            at = ent.get("access_token", "")
            if not at:
                # 只有RT没有AT（首次自举）：立即刷新
                due[user] = ent
                continue
            try:
                pay = at.split(".")[1]; pay += "=" * (4 - len(pay) % 4)
                exp = json.loads(base64.urlsafe_b64decode(pay)).get("exp", 0)
            except Exception:
                exp = 0
            try:
                lt = time.mktime(time.strptime(ent.get("updated", ""), "%Y-%m-%d %H:%M"))
            except Exception:
                lt = 0
            # 触发条件: 距上次刷新>10天(离线会话30天失效) 或 AT 7天内过期
            if (now - lt > 10 * 86400) or (exp and exp - now < 7 * 86400):
                due[user] = ent
        if not due:
            return
        print("🔑 检查到 %d 个账号需要续期..." % len(due))
        updated = {}
        bad_rt = 0
        for acct_no, (user, ent) in enumerate(due.items(), 1):
            if not ent.get("refresh_token"):     # 只有 AT：刷不了，别报成“续期失败”
                print("   ℹ️ 账号%d 只有 AT 没有 RT，无法续期（AT 到期后请重新获取一行完整凭据）" % acct_no)
                continue
            tips = _token_sanity(ent.get("refresh_token", ""), ent.get("access_token", ""))
            if tips:
                print("   🩺 账号%d 凭据体检:" % acct_no)
                for t in tips[:3]:
                    print("      · %s" % t)
            try:
                at, nrt = refresh_one(ent.get("refresh_token", ""),
                                      ent.get("access_token", ""))
            except Exception:
                at, nrt = None, "err"
            if at:
                store[user] = {**ent, "refresh_token": nrt or ent.get("refresh_token", ""),
                               "access_token": at, "updated": time.strftime("%Y-%m-%d %H:%M")}
                _save_refresh_store(store)
                _rebuild_token_file(store)
                updated[user] = at
                print("   🔄 账号%d token已自动续期(新有效期90天)" % acct_no)
            else:
                print("   ⚠️ 账号%d 续期失败: %s" % (acct_no, nrt))
                if ("token format error" in str(nrt)) or ("12153" in str(nrt)):
                    bad_rt += 1
            time.sleep(1)
        if bad_rt:
            print("   💡 RT 被服务端判为非法格式（token format error / 12153），常见原因：")
            print("      1) 变量格式不是 手机号:AT:RT（顺序写反、带了引号/空格/换行也算）")
            print("      2) 粘成了别的应用的 token（例：CodeBuddy CLI，或旧版 workbuddy-desktop.info 里另一套）")
            print("      3) 该 RT 已被其他工具轮换过——最稳：python workbuddy_login.py 重新登录拿最新一行")


def _refresh_account_once(acc, log):
    """401 后仅续期令牌池中的当前账号，并保护其他账号的状态。"""
    with _token_store_lock():
        refresh_token = str(acc.get("refresh_token") or "")
        user = str(acc.get("note") or "")
        if not refresh_token:
            log("  ❌ 401 后需要续期，但该账号没有 RT，无法自动恢复")
            return False
        # 在服务端轮换之前确认能够读取原状态，并且账号仍持有同一个 RT。
        try:
            with open(REFRESH_STORE, encoding="utf-8") as handle:
                store = json.load(handle)
            if not isinstance(store, dict) or not isinstance(store.get(user), dict):
                raise ValueError("账号不存在于令牌池")
            current = store[user]
            old_at = acc.get("access_token") or ""
            if (current.get("refresh_token") != refresh_token or
                    (old_at and current.get("access_token") and current["access_token"] != old_at)):
                if not current.get("refresh_token") or not current.get("access_token"):
                    raise ValueError("令牌池中的新凭据不完整")
                acc["access_token"] = current["access_token"]
                acc["refresh_token"] = current["refresh_token"]
                log("  🔄 已载入其他执行者续期的令牌，重试当前账号")
                return True
        except (OSError, ValueError, TypeError) as exc:
            log("  ❌ 401 后无法安全读取账号状态，跳过续期: %s" % str(exc)[:80])
            return False
        try:
            access_token, next_refresh = refresh_one(refresh_token, acc.get("access_token", ""))
        except Exception as exc:
            log("  ❌ 401 后自动续期异常: %s" % str(exc)[:80])
            return False
        if not access_token:
            # 关键回退：令牌池里的 RT 可能已被服务端吊销（invalid_grant: refresh token revoked），
            # 而用户刚在环境变量里换了新的 RT。上面为了协作会优先载入令牌池的旧值，
            # 这里用「用户显式提供的 RT」再试一次，避免换了 RT 却仍用旧值续期（issue #71）。
            fallback_rt = str(acc.get("refresh_token") or "")
            if fallback_rt and fallback_rt != refresh_token:
                log("  🔄 令牌池 RT 已失效（%s），改用环境变量提供的新 RT 重试"
                    % str(next_refresh)[:60])
                try:
                    access_token, next_refresh = refresh_one(fallback_rt, acc.get("access_token", ""))
                except Exception as exc:
                    log("  ❌ 回退续期异常: %s" % str(exc)[:80])
                    return False
        if not access_token:
            log("  ❌ 401 后自动续期失败: %s" % str(next_refresh)[:100])
            if "revoked" in str(next_refresh).lower():
                log("     RT 被服务端吊销（revoked）：重新登录桌面端拿最新一行，"
                    "并删除 wb_refresh_tokens.json 里该账号的旧记录再跑")
            return False
        # 即使非协作写入者在网络请求期间修改了文件，也不能回滚其更新。
        # 本程序的其他写入路径都持有同一把锁。
        rotated = {**store[user], "refresh_token": next_refresh or refresh_token,
                   "access_token": access_token,
                   "updated": time.strftime("%Y-%m-%d %H:%M")}
        try:
            with open(REFRESH_STORE, encoding="utf-8") as handle:
                latest = json.load(handle)
            if not isinstance(latest, dict) or not isinstance(latest.get(user), dict):
                raise ValueError("账号不存在于最新令牌池")
            if (latest[user].get("refresh_token") != refresh_token or
                    latest[user].get("access_token") != store[user].get("access_token")):
                raise ValueError("续期期间账号凭据已变化")
            latest[user] = {**latest[user], "refresh_token": rotated["refresh_token"],
                            "access_token": access_token, "updated": rotated["updated"]}
            store = latest
        except Exception as exc:
            # 最新状态无法合并时保留新令牌供人工恢复。
            store[user] = rotated
            try:
                _write_refresh_recovery(store)
            except Exception:
                pass
            log("  ❌ 续期成功但令牌池无法安全合并: %s" % str(exc)[:80])
            raise RuntimeError("401 续期后的令牌状态未能保存") from exc
        try:
            _save_refresh_store(store)
        except Exception as exc:
            log("  ❌ 续期成功但令牌池保存失败，请检查工作目录: %s" % str(exc)[:80])
            raise RuntimeError("401 续期后的令牌状态未能保存") from exc
        acc["access_token"] = access_token
        acc["refresh_token"] = rotated["refresh_token"]
        try:
            _rebuild_token_file(store)
        except Exception as exc:
            log("  ⚠️ 令牌池已保存，但 AT 文件重建失败: %s" % str(exc)[:80])
        log("  🔄 401 后已续期一次，重试当前账号")
        return True


def load_accounts():
    auto_refresh()  # 依据 RT 变量/json 续期，并同步 token 文件
    with _token_store_lock():
        # 续期池优先：与变量实时同步、以手机号为名；本地 token 文件仅作回退
        # (否则新加账号在下次续期前会被旧 token 文件吞掉)
        if os.path.exists(REFRESH_STORE):
            try:
                store = _load_refresh_store()
                accs = [{"note": user,
                         "access_token": v.get("access_token", ""),
                         "refresh_token": v.get("refresh_token", "")}
                        for user, v in store.items()]
                if accs:
                    no_at = ["账号%d" % (i + 1) for i, a in enumerate(accs)
                             if not a["access_token"]]
                    if no_at:
                        print("⚠️ 以下账号无 AT（续期可能失败），仍会尝试执行: %s" % "、".join(no_at))
                    return accs
            except Exception:
                pass
        env = ""
        if os.path.exists(TOKEN_FILE):  # 回退：本地文件(续期后最新)
            env = open(TOKEN_FILE, encoding="utf-8").read().strip()
        if env:
            items = [x.strip() for x in env.replace("@", "\n").splitlines() if x.strip()]
            return [{"note": "账号%d" % (i + 1), "access_token": t}
                    for i, t in enumerate(items)]
        print("❌ 未找到可用账号（环境变量与本地令牌文件都没给出凭据）")
        _raw = _env_raw_tokens()
        if _raw:
            lines = [x for x in _raw.replace("@", "\n").splitlines() if x.strip()]
            kinds = []
            for x in lines[:5]:
                if "$wbEncrypted" in x or '"envelope"' in x:
                    kinds.append("加密信封 ✗（5.6.2+ AtRestEncryption，需改用 workbuddy_login.py）")
                    continue
                parts = x.split(":", 2)
                if len(parts) >= 3 and not parts[0].startswith("eyJ"):
                    kinds.append("手机号:AT:RT ✓")
                elif len(parts) == 2 and parts[0].strip().startswith("eyJ"):
                    kinds.append("AT:RT ✓（无手机号，已自动识别）")
                elif len(parts) == 2:
                    kinds.append("手机号:RT ✓")
                else:
                    kinds.append("单 token(%s)" % (_token_kind(x.strip()) or "无法识别"))
            print("   ℹ️ 该变量已设置：%d 行；逐行识别：%s" % (len(lines), "、".join(kinds)))
            print("      若出现「无法识别」：复制不完整 / 不是 eyJ 开头的 JWT / 混入了全角逗号冒号；")
            print("      正确姿势（每行一个）：手机号:AT:RT  或  AT:RT（AT/RT 均为 eyJ 长串，英文冒号）")
            print("      青龙用户：确认变量名完全一致、且变量处于「启用」状态；改完直接重跑本任务即可")
            print("      若出现「加密信封」：新版客户端把凭据加了密，无法直接拷贝——请用 workbuddy_login.py")
        else:
            print("   ℹ️ 未读到 WORKBUDDY_REFRESH_TOKEN 或 _1.._10：青龙请确认变量名/启用状态；")
            print("      GitHub Actions 请确认已加到 Settings → Secrets → Actions（名字大小写一致）")
        print("   📖 获取方式：python workbuddy_login.py（短信登录，直接输出一行可粘贴凭据）")
        # 青龙专属坑（issue #16 实证）：裸 python 调用不注入面板变量
        if os.environ.get("QL_DIR") or os.path.exists("/ql"):
            print("   🐧 检测到青龙环境：任务命令请用青龙运行器 —— `task workbuddy_daily.py`（从脚本列表新建任务）")
            print("      不要写裸 `python workbuddy_daily.py`：裸 python 不会注入面板变量，就会报这个错")
        sys.exit(1)


ACCOUNTS = load_accounts()
ONLY = int(sys.argv[sys.argv.index("--only") + 1]) - 1 if "--only" in sys.argv else None
if ONLY is not None:
    ACCOUNTS = [ACCOUNTS[ONLY]]
WRITE_GAP = 1.5  # 写动作间隔秒数（--gap 可覆盖，最低 1.0）
ACCEPT_SETTLE_GAP = 1.5  # accept 落账异步，回读重试间隔秒数
ACCEPT_BATCH_SETTLE = 2.0  # 批量 accept 后首次回读前的等待
ACCEPT_BATCH_TRIES = 3  # 批量回读次数（3 次 × 2s，覆盖服务端异步落账延迟）
REPORT_GAP = 1.05  # 实际执行任务之间的统一间隔，避免连续任务触发上游软限流
QUERY_ONLY = "--query" in sys.argv
SIGN_RETRY_ONLY = "--sign-retry-only" in sys.argv
ACTIVITY_FORCE_CHAT = "--activity-force-chat" in sys.argv
# —— 活动体检报告（只读盘点：在线/过期/下线、已做/未做、领奖状态）——
#   WORKBUDDY_ACTIVITY_AUDIT=0  关闭体检（默认开）
#   WORKBUDDY_AUDIT_ONLY=1 或 --audit  只做体检并发详细通知，不执行任何任务/埋点
def _env_on(name, default=True):
    return (os.environ.get(name, "1" if default else "0").strip().lower()
            in ("1", "true", "yes", "on"))

ACTIVITY_AUDIT = _env_on("WORKBUDDY_ACTIVITY_AUDIT", True)
AUDIT_ONLY = ("--audit" in sys.argv) or _env_on("WORKBUDDY_AUDIT_ONLY", False)
if "--gap" in sys.argv:
    try:
        WRITE_GAP = max(1.0, float(sys.argv[sys.argv.index("--gap") + 1]))
    except (ValueError, IndexError):
        pass
def _parse_task_filter(raw):
    """解析子任务过滤串：逗号/顿号/空格分隔，大小写不敏感。"""
    return {x.strip().lower() for x in re.split(r"[,\uff0c\u3001\s]+", raw or "") if x.strip()}


TASK_ONLY = _parse_task_filter(os.environ.get("WORKBUDDY_TASKS") or os.environ.get("WORKBUDDY_ONLY_TASKS"))
TASK_SKIP = _parse_task_filter(os.environ.get("WORKBUDDY_SKIP_TASKS"))
if "--tasks" in sys.argv:
    try:
        TASK_ONLY = _parse_task_filter(sys.argv[sys.argv.index("--tasks") + 1])
    except IndexError:
        pass
if "--skip-tasks" in sys.argv:
    try:
        TASK_SKIP |= _parse_task_filter(sys.argv[sys.argv.index("--skip-tasks") + 1])
    except IndexError:
        pass


def want(*codes):
    """子任务开关：WORKBUDDY_TASKS（白名单）/ WORKBUDDY_SKIP_TASKS（黑名单）。

    · 黑名单命中即跳过；白名单非空时未列出的也跳过（两者可叠加）
    · 代号大小写不敏感；常用别名：checkin 每日签到 / travel 旅行 / lottery 抽奖 /
      redeem 连登兑换 / gift 礼包补偿 / makeup 补签 / badges 徽章 / blindbox 盲盒 /
      buddy_info Buddy 信息 / discover 发现应用
    · 只影响「主动执行」：accept、领奖、前置补救（first_buddy）不受影响，
      因此被跳过的任务不会被完成，也就不会被领奖计入积分
    """
    if not TASK_ONLY and not TASK_SKIP:
        return True
    names = {str(c).strip().lower() for c in codes}
    if names & TASK_SKIP:
        return False
    if TASK_ONLY and not (names & TASK_ONLY):
        return False
    return True

# ---------- 基础 ----------
def new_api(tok):
    s = requests.Session(); s.trust_env = False
    _uid = uid_of(tok)
    s.headers.update({"Authorization": "Bearer " + tok, "Content-Type": "application/json",
                      "Accept": "application/json, text/plain, */*", "Origin": BASE,
                      "Referer": BASE + "/profile/growth-center", "User-Agent": UA,
                      "X-User-Id": _uid})
    return s


def api_retry(s, method, url, body=None, retries=3, gap=1.0, **kw):
    """带指数退避重试的 API 请求：网络错误/5xx 自动重试，4xx 不重试。"""
    last_err = None
    for i in range(1, retries + 1):
        try:
            if method == "GET":
                r = s.get(url, timeout=25, verify=False, **kw)
            else:
                r = s.post(url, json=body, timeout=25, verify=False, **kw)
            if 500 <= r.status_code < 600 and i < retries:
                last_err = RuntimeError("http %s" % r.status_code)
                time.sleep(gap * i)
                continue
            return r
        except Exception as e:
            last_err = e
            if i < retries:
                time.sleep(gap * i)
            continue
    if last_err:
        raise last_err
    return r






def is_account_restricted(status_code, payload):
    """WorkBuddy 账号级风控：必须同时命中 11140 和明确的账号限制文案。

    同一业务码也会承载模型级限流，且正文里可能只是在讨论这些关键词。这里只读
    结构化错误字段，不扫描任意响应正文，避免把正文示例误判成账号受限。
    """
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except (TypeError, ValueError):
            return False
    if not isinstance(payload, dict):
        return False
    code = payload.get("code")
    if code not in (11140, "11140"):
        return False
    message = " ".join(
        str(payload.get(key) or "")
        for key in ("msg", "message", "displayMsg", "displayTips")
    ).strip().lower()
    if not message:
        return False
    rate_limit_markers = (
        "rate-limiting", "rate limiting", "rate limit",
        "too many requests", "usage limit", "请求过于频繁", "限流",
    )
    if any(marker in message for marker in rate_limit_markers):
        return False
    restriction_markers = (
        "request illegal",
        "account restricted", "account is restricted",
        "account has been restricted", "restricted account",
        "account illegal", "unusual activity",
        "账号受限", "账号被限制", "账号存在异常行为", "账号异常", "账号非法",
        "账户受限", "账户被限制", "账户存在异常行为", "账户异常", "账户非法",
        "已被限制使用",
    )
    return any(marker in message for marker in restriction_markers)


def is_unapproved_channel(status_code, payload):
    """WorkBuddy 11-128：请求内容/渠道指纹被拒，不等同于账号风控或 Token 过期。"""
    code = payload.get("code") if isinstance(payload, dict) else None
    blob = (
        json.dumps(payload, ensure_ascii=False)
        if isinstance(payload, (dict, list))
        else str(payload or "")
    ).lower()
    if code == "11-128":
        return True
    markers = (
        "11-128",
        "unapproved channel",
        "illegal api invocation from an unapproved channel",
        "渠道限制",
    )
    return any(marker in blob for marker in markers)


def nickname_of(tok):
    try:
        return json.loads(base64.urlsafe_b64decode(tok.split(".")[1] + "==")).get("nickname", "") or "用户"
    except Exception:
        return "用户"


def prog(s, code):
    try:
        r = s.get(BASE + "/v2/activity/growth/tasks", timeout=25, verify=False).json()
        for t in r.get("data", {}).get("tasks", []):
            if t.get("task_code") == code:
                pr = t.get("progress") or {}
                return t.get("accept_status", ""), pr.get("current"), pr.get("target")
    except Exception:
        pass
    return None, None, None


def _growth_task_rows(s, headers=None, path="/v2/activity/growth/tasks"):
    """读取一份成长任务原始行；单源失败返回空列表。"""
    try:
        payload = s.get(BASE + path, timeout=25,
                        verify=False, headers=headers).json() or {}
        rows = (payload.get("data") or {}).get("tasks", [])
        return [task for task in rows if isinstance(task, dict)]
    except Exception:
        return []


def _growth_task_status_map(s, headers=None):
    """一次读取完整任务表，按 task_code 返回 accept_status。"""
    states = {}
    for row in _growth_task_rows(s, headers=headers):
        code = _task_code_of(row)
        if code:
            states[code] = _task_status_of(row)
    return states


def _task_code_of(row):
    if not isinstance(row, dict):
        return ""
    return str(row.get("task_code") or row.get("code") or "").strip()


def _task_status_of(row):
    if not isinstance(row, dict):
        return ""
    return str(row.get("accept_status") or row.get("status") or "").strip().lower()


def _task_is_done(row):
    """只认已经领奖；completed 仍需按进度确认是否可补领。"""
    status = _task_status_of(row)
    claimed = row.get("claimed") if isinstance(row, dict) else None
    return (status == "claimed"
            or claimed is True
            or str(claimed).strip().lower() == "true")


def _task_is_ready(row):
    """进度已达标但可能尚未领奖；动作阶段可跳过，最终补领仍会处理。"""
    if not isinstance(row, dict) or row.get("locked"):
        return False
    status = _task_status_of(row)
    claimed = row.get("claimed")
    if status == "claimed" or claimed is True or str(claimed).strip().lower() == "true":
        return False
    if status == "completed":
        return True
    if status not in ("accepted", "completed"):
        return False
    progress = row.get("progress") or {}
    if not isinstance(progress, dict):
        progress = {}
    current = _as_int(progress.get("current"))
    target = _as_int(progress.get("target"))
    return target > 0 and current >= target


def _task_row_needs_action(row):
    return (bool(row) and not row.get("locked")
            and not _task_is_done(row) and not _task_is_ready(row))


def _task_progress_of(row):
    progress = row.get("progress") if isinstance(row, dict) else None
    if not isinstance(progress, dict):
        progress = {}
    return _as_int(progress.get("current")), _as_int(progress.get("target"), 1)


def _task_state_of(row):
    """任务展示态与动作/领奖层共用同一套完成判据。"""
    if not isinstance(row, dict):
        return "未接受"
    if row.get("locked"):
        return "未解锁"
    if _task_is_done(row):
        return "已领奖"
    if _task_is_ready(row):
        return "已达标待领"
    if _task_status_of(row) in ("accepted", "completed"):
        return "进行中"
    return "未接受"


def _merge_growth_task_rows(rows):
    """桌面/小程序按 task_code 合并，优先保留更接近完成的真实状态。"""
    merged = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        code = _task_code_of(row)
        if not code:
            continue
        old = merged.get(code)
        if old is None or (_TASK_STATE_RANK.get(_task_state_of(row), -1)
                           > _TASK_STATE_RANK.get(_task_state_of(old), -1)):
            merged[code] = row
    return list(merged.values())


def _growth_summary(grows):
    grows = grows or []
    return {
        "growth_total": len(grows),
        "manual": sum(1 for g in grows if g.get("manual")),
        "want_claim": sum(1 for g in grows if g.get("state") == "已达标待领"),
        "auto_able": sum(1 for g in grows
                         if g.get("state") in ("进行中", "未接受") and not g.get("manual")),
    }


def _notification_growth_tasks(report):
    grows = list((report or {}).get("growth") or [])
    if AUDIT_ONLY:
        return grows
    return [g for g in grows
            if not (g.get("code") in ONETIME_TASK_CODES and g.get("state") == "已领奖")]


def _growth_counts(grows):
    grows = grows or []
    done = sum(1 for g in grows if g.get("state") == "已领奖")
    rest = [g.get("code") for g in grows
            if g.get("state") != "已领奖" and g.get("code")]
    return done, len(grows), rest



def _merge_task_snapshot_row(snapshot, row, source_label):
    code = _task_code_of(row)
    if not code:
        return
    item = dict(row)
    item["_source"] = source_label
    snapshot["have"].add(code)
    if code not in snapshot["rows"]:
        snapshot["rows"][code] = item
    if _task_is_done(item):
        snapshot["done"].add(code)
        snapshot["actionable"].discard(code)
    elif _task_is_ready(item):
        snapshot["ready"].add(code)
        snapshot["actionable"].discard(code)
    if item.get("locked"):
        snapshot["locked"][code] = str(item.get("valid_start") or "见任务页")[:10]
    elif (code not in snapshot["done"] and code not in snapshot["ready"]
          and _task_row_needs_action(item)):
        snapshot["actionable"].add(code)


def _build_task_snapshot(s, log=None):
    """启动时一次读取桌面/小程序/等级任务表，形成本轮动作快照。

    桌面或小程序任一口径失败时，`complete` 保持 False：显式完成/锁定仍可
    跳过，但「未下发」不作判断，避免一次读失败把所有任务误判为缺失。
    """
    snapshot = {
        "have": set(),
        "done": set(),
        "ready": set(),
        "locked": {},
        "actionable": set(),
        "rows": {},
        "sources": {},
        "errors": [],
        "complete": False,
        "success": False,
    }
    sources = (
        ("desktop", "桌面", None, "/v2/activity/growth/tasks", True),
        ("mp", "小程序", MP_HEADER, "/v2/activity/growth/tasks", True),
        ("level", "等级", None, "/activity/growth/tasks", False),
    )
    for key, label, headers, path, required in sources:
        source = {"ok": False, "rows": [], "error": "", "required": required}
        try:
            response = s.get(BASE + path, timeout=25, verify=False, headers=headers)
            status_code = int(getattr(response, "status_code", 200) or 200)
            if not 200 <= status_code < 300:
                raise RuntimeError("HTTP %s" % status_code)
            payload = response.json() or {}
            if not isinstance(payload, dict):
                raise RuntimeError("响应不是 JSON 对象")
            code = payload.get("code")
            if code is not None and not _api_code_ok(code):
                raise RuntimeError("code %s %s" % (
                    code, str(payload.get("msg") or "")[:40]))
            batch = (payload.get("data") or {}).get("tasks") or []
            if not isinstance(batch, list):
                raise RuntimeError("tasks 不是列表")
        except Exception as exc:
            source["error"] = str(exc)[:80]
            snapshot["errors"].append("%s: %s" % (label, source["error"]))
            snapshot["sources"][key] = source
            continue
        source["ok"] = True
        for row in batch:
            if not isinstance(row, dict):
                continue
            item = dict(row)
            item["_source"] = label
            source["rows"].append(item)
            _merge_task_snapshot_row(snapshot, row, label)
        snapshot["sources"][key] = source
    snapshot["complete"] = all(
        snapshot["sources"].get(key, {}).get("ok")
        for key in ("desktop", "mp"))
    snapshot["success"] = any(
        source.get("ok") for source in snapshot["sources"].values())
    if log and snapshot["errors"]:
        log("   ⚠️任务快照部分口径失败: %s" % "；".join(snapshot["errors"]))
    return snapshot


def _task_snapshot_row(snapshot, code):
    if not isinstance(snapshot, dict):
        return None
    return (snapshot.get("rows") or {}).get(str(code))


def _task_snapshot_prog(snapshot, code):
    row = _task_snapshot_row(snapshot, code)
    if row is None:
        return None, None, None
    progress = row.get("progress") or {}
    return _task_status_of(row), progress.get("current"), progress.get("target")


# 动态发现的新「发现应用」任务 code（如新版 5.12.3 任务），运行时由 _buddy_app_codes 填充
_BUDDY_APP_DYNAMIC_CODES = set()


def _is_growth_task_code(code):
    code = str(code or "")
    return bool(code) and (code in TASK_NAME_CN or code in _BUDDY_APP_DYNAMIC_CODES)


def _task_snapshot_skip_reason(snapshot, code):
    """返回动作阶段跳过原因；空串表示仍应执行并做真实状态回读。"""
    code = str(code or "").strip()
    if not code or not isinstance(snapshot, dict):
        return ""
    if code in (snapshot.get("done") or set()):
        return "已完成/已领奖"
    if code in (snapshot.get("ready") or set()):
        return "已达标待领奖"
    if code in (snapshot.get("actionable") or set()):
        return ""
    if code in (snapshot.get("locked") or {}):
        until = (snapshot.get("locked") or {}).get(code)
        return "未到上线时间%s" % (("（%s）" % until) if until and until != "见任务页" else "")
    if snapshot.get("complete") and code not in (snapshot.get("have") or set()):
        return "该账号未下发此任务"
    return ""


def _task_snapshot_group_skip_reason(snapshot, codes):
    growth_codes = [str(code) for code in codes if _is_growth_task_code(code)]
    if not growth_codes:
        return ""
    reasons = [_task_snapshot_skip_reason(snapshot, code) for code in growth_codes]
    if all(reasons):
        return "；".join(dict.fromkeys(reasons))
    return ""




_QUIET_SKIP_PREFIXES = ("该账号未下发此任务", "已完成/已领奖", "已达标待领奖", "未到上线时间")


def _skip_reason_is_quiet(reason):
    """整组任务都是「该账号没有 / 已领过 / 已达标 / 未到时间」→ 可静默跳过。

    日志里只保留这个账号真正要做的事，避免十几行「未下发」刷屏。
    """
    parts = [p.strip() for p in str(reason or "").split("；") if p.strip()]
    if not parts:
        return False
    return all(any(p.startswith(pre) for pre in _QUIET_SKIP_PREFIXES) for p in parts)


def _run_cloud_task(label, codes, fn, log, snapshot=None, quiet_stats=None):
    """执行一个云端子任务；快照确认无需动作时不发任何上游请求。

    quiet_stats 传入 dict 时，整组「未下发/已领奖/未到时间」的任务静默跳过并计数，
    由调用方在阶段末尾打一行汇总（自动识别账号任务，日志不再刷屏）。
    """
    if not want(*codes):
        log("   ⏭️ %s: 按配置跳过" % label)
        return None
    reason = _task_snapshot_group_skip_reason(snapshot, codes)
    if reason:
        if quiet_stats is not None and _skip_reason_is_quiet(reason):
            quiet_stats["quiet"] = quiet_stats.get("quiet", 0) + 1
            quiet_stats.setdefault("reasons", []).append((label, reason))
            return None
        log("   ⏭️ %s: 快照跳过（%s）" % (label, reason))
        return None
    log("   ▶️ 执行: %s" % label)
    task_t0 = time.time()
    log_before = getattr(log, "n", None)
    try:
        result = fn()
    except Exception as exc:
        log("   ⚠️ %s 异常: %s（%.1fs）" % (label, str(exc)[:80], time.time() - task_t0))
        return None
    spent = time.time() - task_t0
    if log_before is not None and getattr(log, "n", 0) == log_before:
        log("   ℹ️ %s: 无操作（当前无可领取/无需变更）" % label)
    if spent >= 1.0:
        log("   ⏱️ %s 用时 %.1fs" % (label, spent))
    if REPORT_GAP > 0:
        time.sleep(REPORT_GAP)
    return result












def _claim_readback(s, code, headers=None):
    """领奖后实时回读任务，只认 claimed/claimed=true/奖励字段。"""
    sources = [headers]
    fallback = MP_HEADER if headers is None else None
    if fallback not in sources:
        sources.append(fallback)
    for source_headers in sources:
        try:
            response = s.get(BASE + "/v2/activity/growth/tasks", timeout=25,
                             verify=False, headers=source_headers)
            payload = response.json() or {}
            status_code = int(getattr(response, "status_code", 0) or 0)
            if (not 200 <= status_code < 300
                    or not _api_code_ok(payload.get("code"))):
                continue
            rows = (payload.get("data") or {}).get("tasks") or []
        except Exception:
            continue
        for task in rows:
            if not isinstance(task, dict):
                continue
            task_code = str(task.get("task_code") or task.get("code") or "").strip()
            if task_code != code:
                continue
            status = str(task.get("accept_status") or task.get("status") or "").lower()
            claimed = task.get("claimed")
            # 任务行里的 reward_credit/reward_energy 是配置值，不是到账凭据。
            def has_reward_value(value):
                if isinstance(value, (int, float)):
                    return value > 0
                if isinstance(value, (list, tuple, dict, set)):
                    return bool(value)
                if isinstance(value, str):
                    value = value.strip()
                    if (not value
                            or value in ("{}", "[]", "null", "None", "false", "False")):
                        return False
                    try:
                        return float(value) > 0
                    except ValueError:
                        return True
                return value is not None

            has_actual_reward = any(
                has_reward_value(task.get(key))
                for key in ("actual_credit", "credited_credit", "granted_credit",
                            "actual_energy", "credited_energy", "granted_energy"))
            if (status == "claimed" or claimed is True
                    or str(claimed).strip().lower() == "true" or has_actual_reward):
                return task
    return None


def _claim_response_ok(response, payload):
    """领取回执必须带实际奖励、claimed，或明确幂等已领。"""
    code = payload.get("code") if isinstance(payload, dict) else None
    data = payload.get("data") if isinstance(payload, dict) else None
    data = data if isinstance(data, dict) else {}
    message = str(payload.get("msg") or "").lower() if isinstance(payload, dict) else ""
    http_ok = 200 <= response.status_code < 300

    def has_reward_value(value):
        if isinstance(value, (int, float)):
            return value > 0
        if isinstance(value, (list, tuple, dict, set)):
            return bool(value)
        if isinstance(value, str):
            value = value.strip()
            if not value or value in ("{}", "[]", "null", "None", "false", "False"):
                return False
            try:
                return float(value) > 0
            except ValueError:
                return True
        return value is not None

    has_reward = any(
        has_reward_value(data.get(key))
        for key in ("credit", "energy", "reward_credit", "reward_energy",
                    "reward", "rewards"))
    claimed_value = data.get("claimed")
    success = (http_ok and _api_code_ok(code)
               and (has_reward or claimed_value is True
                    or str(claimed_value).strip().lower() == "true"))
    already = (http_ok and (
        bool(data.get("already_claimed"))
        or any(marker in message for marker in ("already", "已领取", "已领过"))))
    return success or already, data, message


def _claim_receipt_is_confirmed(receipt):
    """回执是否足以证明已经领奖；与终态计分保持同一判据。"""
    if not isinstance(receipt, dict):
        return False
    if receipt.get("readback_claimed"):
        return True

    class ReceiptResponse:
        status_code = 200

    ok, _, _ = _claim_response_ok(
        ReceiptResponse(), {"code": 0, "data": receipt})
    return ok


def claim(s, code, log):
    """M15 领奖：chat 域 400 时自动降级 web 域（x-client-platform: web）。"""
    r = s.post(BASE + "/activity/growth/tasks/%s/claim" % code, json={}, timeout=20, verify=False)
    if r.status_code == 400:
        # 降级 web 域
        r = s.post(BASE + "/activity/growth/tasks/%s/claim" % code, json={},
                   timeout=20, verify=False,
                   headers={"Origin": BASE, "Referer": BASE + "/profile/growth-center",
                            "x-client-platform": "web"})
    try:
        payload = r.json() or {}
    except Exception:
        payload = {}
    ok, data, message = _claim_response_ok(r, payload)
    http_ok = (200 <= r.status_code < 300
               and _api_code_ok(payload.get("code")))
    receipts = getattr(s, "_workbuddy_claim_receipts", None)
    if not isinstance(receipts, dict):
        receipts = {}
        setattr(s, "_workbuddy_claim_receipts", receipts)
    unconfirmed = getattr(s, "_workbuddy_unconfirmed_claims", None)
    if not isinstance(unconfirmed, set):
        unconfirmed = set()
        setattr(s, "_workbuddy_unconfirmed_claims", unconfirmed)
    if data.get("already_claimed") or any(marker in message for marker in ("already", "已领取", "已领过")):
        receipts[code] = {"already_claimed": True}
        unconfirmed.discard(code)
        log("   🎁领奖[%s]: 已领过" % code)
        return True
    if ok:
        receipts[code] = dict(data)
        unconfirmed.discard(code)
        credit = data.get("credit", data.get("reward_credit"))
        energy = data.get("energy", data.get("reward_energy"))
        if credit is None and energy is None:
            log("   🎁领奖[%s]: 回执确认已领取" % code)
        else:
            log("   🎁领奖[%s]: +%s积分+%s能量" % (
                code, credit, energy))
        return True
    if http_ok:
        time.sleep(1)
        task = _claim_readback(s, code)
        if task is not None:
            receipts[code] = {"readback_claimed": True}
            unconfirmed.discard(code)
            log("   🎁领奖[%s]: 回读确认已领取（回执未提供到账额）" % code)
            return True
        unconfirmed.add(code)
        log("   🎁领奖[%s]: 回执未确认到账，本轮不再重复空 claim" % code)
        return False
    log("   领奖[%s]: 失败 HTTP %s %s" % (
        code, r.status_code, message[:60]))
    return False


# ---- 判据上报诊断（仅排障，不改变判据判断/返回值）----
_REPORT_DIAG = {"status": None, "body": "", "count": 0}


def _note_report_diag(resp):
    """记下最近一次 /v2/report 响应，供「判据延迟未落库」时打印。"""
    try:
        _REPORT_DIAG["status"] = getattr(resp, "status_code", None)
        _REPORT_DIAG["body"] = (getattr(resp, "text", "") or "")[:400]
        _REPORT_DIAG["count"] += 1
    except Exception:
        pass


def report(s, uid, nick, events, base=None, headers=None):
    """events: list of dict；自动补全信封"""
    mid = derive_id(uid, "machine")   # 稳定指纹：同账号每次相同
    out = []
    for e in events:
        env = {"timestamp": int(time.time() * 1000), "reportDelay": 0,
               "userId": uid, "userNickname": nick,
               "ideName": "WorkBuddy", "ideType": "WorkBuddy",
               "ideVersion": DESKTOP_VERSION_CN,
               "machineId": mid, "sessionId": derive_id(uid, "session"),
               "mode": "CLOUD", "userAgent": WORKBUDDY_UA_CN, "os": "Win32", "arch": "x64",
               "osVersion": "10.0.28000", "timezone": "Asia/Shanghai",
               "product": "SaaS", "releaseDate": DESKTOP_RELEASE_CN,
               "commit": DESKTOP_COMMIT_CN, "qimei36": derive_id(uid, "qimei"),
               "extName": "workbuddy-desktop", "extVersion": DESKTOP_VERSION_CN,
               "cpuModel": "11th Gen Intel(R) Core(TM) i5-11320H @ 3.20GHz",
               "cpuCores": 8, "memorySize": 16}
        env.update(e)
        out.append(env)
    try:
        r = s.post((base or BASE) + "/v2/report", json=out, timeout=15,
                   headers=headers, verify=False)
        _note_report_diag(r)
        return r.status_code
    except Exception:
        return 0


def _web_conversation_limit_hit(status, payload):
    if status != 429 and (not isinstance(payload, dict)
                          or payload.get("code") not in (10105, "10105")):
        return False
    try:
        blob = json.dumps(payload, ensure_ascii=False).lower()
    except Exception:
        blob = str(payload).lower()
    return ("10105" in blob
            or "maximum number of active conversations" in blob)


def _web_conversation_action(s, conversation_id, action):
    """结束/删除网页会话；返回上游是否受理。清理失败不影响主流程。"""
    if not conversation_id:
        return False
    try:
        response = s.post(
            BASE + WEB_CONVERSATIONS_PATH + "/"
            + requests.utils.quote(str(conversation_id), safe="") + "/" + action,
            json={}, timeout=15, verify=False)
        payload = response.json() or {}
        code = payload.get("code") if isinstance(payload, dict) else None
        return 200 <= response.status_code < 300 and code in (0, None)
    except Exception:
        return False


def _web_conversation_prune(s, prefix, keep=WEB_CONVERSATION_PRUNE_KEEP):
    """撞到 10105 时，停掉最旧的活跃会话，最多保留 keep 条。

    上限是**账号级**的，不是按任务名前缀分组：专家任务每个 code 都有自己的
    `expert-<slug>` 前缀，只清同前缀会在跨任务累计到 10 条时永远清不掉。
    `prefix` 保留仅为兼容调用方。
    """
    try:
        response = s.get(
            BASE + WEB_CONVERSATIONS_PATH,
            params={"page": 1, "pageSize": 50},
            timeout=20, verify=False)
        payload = response.json() or {}
        data = payload.get("data") if isinstance(payload, dict) else {}
        rows = data.get("conversations") if isinstance(data, dict) else []
    except Exception:
        return 0
    active = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        status = str(row.get("status") or "").lower()
        if status not in WEB_CONVERSATION_ACTIVE_STATUSES:
            continue
        active.append(row)
    if len(active) < 10:
        return 0
    active.sort(key=lambda row: str(row.get("createdAt") or ""))
    stopped = 0
    for row in active:
        if len(active) - stopped <= keep:
            break
        if _web_conversation_action(s, row.get("id"), "stop"):
            stopped += 1
    return stopped


def _web_conversation_release(s, conversation_id, delete=False):
    stopped = _web_conversation_action(s, conversation_id, "stop")
    if delete:
        return _web_conversation_action(s, conversation_id, "delete") or stopped
    return stopped


def _web_conversation_create(s, conv_name):
    body = {"name": conv_name + "-" + uuid.uuid4().hex[:8]}
    try:
        response = s.post(BASE + WEB_CONVERSATIONS_PATH, json=body,
                          timeout=20, verify=False)
        payload = response.json() or {}
    except Exception:
        return ""
    data = payload.get("data") if isinstance(payload, dict) else None
    conversation_id = str(data.get("conversationId") or "") if isinstance(data, dict) else ""
    if _web_conversation_limit_hit(response.status_code, payload):
        freed = _web_conversation_prune(s, conv_name)
        if freed:
            try:
                response = s.post(BASE + WEB_CONVERSATIONS_PATH, json=body,
                                  timeout=20, verify=False)
                payload = response.json() or {}
                data = payload.get("data") if isinstance(payload, dict) else None
                conversation_id = (str(data.get("conversationId") or "")
                                   if isinstance(data, dict) else "")
            except Exception:
                return ""
    code = payload.get("code") if isinstance(payload, dict) else None
    if not (200 <= response.status_code < 300) or code not in (0, None):
        return ""
    return conversation_id


def webchat2(s, conv_name, prompt, meta=None, model="glm-5.2"):
    """真实对话：返回 (conversationId, 回复正文, 服务端消息id)。

    服务端消息 id 取 SSE 首块的 "id"（形如 cmb-<32hex>）——上游 panel 实测：专家/技能类
    任务的 requestId / messageId 必须是真实会话的服务端 id，自造 uuid 不计数。
    """
    conv_id = _web_conversation_create(s, conv_name)
    if not conv_id:
        return "", "", ""
    payload = {"messages": [{"role": "user", "content": prompt}], "model": model, "stream": True,
               "conversationId": conv_id}
    if meta:
        payload["_meta"] = meta
    headers = dict(s.headers); headers["Accept"] = "text/event-stream"
    txt = ""; srv_mid = ""
    finished = False
    try:
        with s.post(BASE + "/console/chat/completions", json=payload, timeout=90, verify=False,
                    stream=True, headers=headers) as r:
            if not (200 <= r.status_code < 300):
                return conv_id, txt, srv_mid
            for line in r.iter_lines(decode_unicode=True):
                if line and line.startswith("data: "):
                    d = line[6:]
                    if d.strip() in ("[DONE]", "[完成]", "[✅完成]"):
                        finished = True
                        break
                    try:
                        jj = json.loads(d)
                        if not srv_mid and jj.get("id"):
                            srv_mid = str(jj["id"])
                        for c in jj.get("choices", []):
                            cp = c.get("delta", {}).get("content", "")
                            if cp:
                                txt += cp
                    except Exception:
                        pass
    except Exception:
        pass
    else:
        finished = finished or bool(txt or srv_mid)
    finally:
        # 网页会话占用上游活跃名额；无论成功失败都必须收尾。
        _web_conversation_release(s, conv_id, delete=not finished)
    return conv_id, txt, srv_mid






# ---------- 查询 ----------
def _json_or_empty(r):
    """容错取 JSON：非 JSON 响应（401/403 空体、HTML 错误页）返回 {}，不抛异常。

    背景（issue #12/#13）：AT/RT 失效时上游返回非 JSON，旧代码直接 .json() 会把
    JSONDecodeError 抛出 run_account，整个运行崩掉、后续账号全部丢失。
    """
    try:
        d = r.json()
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _clean_num(v):
    """把数值清理成简洁显示：整数去小数点；非整数最多 2 位小数，去掉尾 0。
    （API 返回值可能是 str/float，且带浮点二进制噪声如 390.67000198 → 390.67）"""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    r = round(f, 2)
    if r == int(r):
        return str(int(r))
    return ("%.2f" % r).rstrip("0").rstrip(".")


def _credit_parse_end(value):
    try:
        return datetime.datetime.strptime(
            str(value).strip().replace("T", " ")[:19], "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return None


def _credit_precise_num(account, key):
    for name in (key + "Precise", key):
        if name not in account:
            continue
        try:
            number = float(account.get(name))
        except (TypeError, ValueError):
            continue
        if math.isfinite(number):
            return number
    return None


def _credit_account_remain(account, monthly=False):
    if ("CycleCapacityRemain" in account
            or "CycleCapacityRemainPrecise" in account):
        return _credit_precise_num(account, "CycleCapacityRemain")
    if monthly:
        return None
    return _credit_precise_num(account, "CapacityRemain")


def _credit_is_monthly(account):
    try:
        capacity_type = int(float(account.get("CapacityType")))
    except (TypeError, ValueError):
        capacity_type = None
    if capacity_type is not None:
        return capacity_type == 4
    cycle_end = _credit_parse_end(account.get("CycleEndTime"))
    deduction_end = _credit_parse_end(account.get("DeductionEndTime"))
    return bool(cycle_end and deduction_end
                and deduction_end - cycle_end > datetime.timedelta(days=2))


def _credit_account_end(account, monthly):
    if monthly:
        return (_credit_parse_end(account.get("CycleEndTime"))
                or _credit_parse_end(account.get("DeductionEndTime")))
    return (_credit_parse_end(account.get("ExpiredTime"))
            or _credit_parse_end(account.get("CycleEndTime")))


def _credit_expiry_line(accounts, now=None, days=7):
    """Format live monthly-plan and promotional-credit expiry buckets."""
    now = now or beijing_now().replace(tzinfo=None)
    live = []
    for account in accounts or []:
        if not isinstance(account, dict):
            continue
        monthly = _credit_is_monthly(account)
        remain = _credit_account_remain(account, monthly)
        if remain is None or remain <= 0:
            continue
        end = _credit_account_end(account, monthly)
        if not end or (not monthly and end <= now):
            continue
        live.append((remain, monthly, end))
    if not live:
        return "", ""
    live.sort(key=lambda item: item[2])
    horizon = now + datetime.timedelta(days=days)
    buckets = []
    for remain, monthly, end in live:
        if buckets and buckets[-1][0] == end:
            buckets[-1][1] += remain
            buckets[-1][2] = buckets[-1][2] or monthly
        else:
            buckets.append([end, remain, monthly])

    def segment(bucket):
        end, remain, monthly = bucket
        left = (end.date() - now.date()).days
        when = "今天" if left <= 0 else "%d 天后" % left
        tag = "月包清零" if monthly else "到期"
        return "%s %s %g 分（%s）" % (
            end.strftime("%m-%d"), tag, remain, when)

    soon = [bucket for bucket in buckets if bucket[0] <= horizon]
    later = [bucket for bucket in buckets if bucket[0] > horizon]
    parts = [segment(bucket) for bucket in soon[:2]]
    if len(soon) > 2:
        parts.append("%d 天内共 %d 批 %g 分" % (
            days, len(soon), sum(bucket[1] for bucket in soon)))
    shown = [bucket[0] for bucket in soon[:2]]
    if later:
        next_promo = next((bucket for bucket in later if not bucket[2]), None)
        if next_promo and next_promo[0] not in shown:
            parts.append(segment(next_promo))
            shown.append(next_promo[0])
        for bucket in later:
            if bucket[2] and bucket[0] not in shown:
                parts.append(segment(bucket))
                shown.append(bucket[0])
                break
    line = "⏰ " + "｜".join(parts)
    warning = ""
    if soon:
        warning = "⚠️ 积分到期预警：%g 分将在 %d 天内失效（最早 %s，%s）" % (
            sum(bucket[1] for bucket in soon), days,
            soon[0][0].strftime("%m-%d"), segment(soon[0]).rsplit("（", 1)[1][:-1])
    return line, warning


def _credit_extract_accounts(payload):
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        return []
    response = data.get("Response")
    if isinstance(response, dict):
        inner = response.get("Data")
        if isinstance(inner, dict) and isinstance(inner.get("Accounts"), list):
            return inner["Accounts"]
    return data.get("Accounts") if isinstance(data.get("Accounts"), list) else []


def queryCreditExpiry(s):
    """Read per-package credit expiry from the billing resource endpoint."""
    now = beijing_now().replace(tzinfo=None)
    end = now + datetime.timedelta(days=CREDITS_EXPIRY_WINDOW_DAYS)
    body = {
        "PageNumber": 1,
        "PageSize": CREDITS_PAGE_SIZE,
        "ProductCode": CREDITS_PRODUCT_CODE,
        "Status": list(CREDITS_PACKAGE_STATUS),
        "PackageEndTimeRangeBegin": now.strftime("%Y-%m-%d %H:%M:%S"),
        "PackageEndTimeRangeEnd": end.strftime("%Y-%m-%d %H:%M:%S"),
    }
    try:
        payload = api_retry(
            s, "POST", BASE + "/billing/meter/get-user-resource",
            body=body, retries=3, gap=2.0).json()
        return _credit_expiry_line(_credit_extract_accounts(payload), now)
    except Exception as error:
        return "", "积分到期查询失败: " + str(error)[:60]


def queryCredits(s, meta=None):
    """积分查询：剩余积分合计 + 各套餐明细（对齐客户端 App 顶部显示的剩余积分）。

    App 顶部"剩余积分"= 所有套餐 CycleRemainCapacity 之和（如 2425.4 = 主套餐1925.4
    + 加量包1 500 + 加量包2 0），脚本改为合计在前、明细在后，避免"看着不匹配"。
    """
    try:
        # 瞬时错误（网络/5xx）有界重试：2s/4s 退避，业务错误不重试（上游 panel 同款口径）
        r = api_retry(s, "POST", BASE + "/billing/meter/get-user-resource-summary", body={},
                      retries=3, gap=2.0).json()
        pkgs = r.get("data", {}).get("Packages", [])
        paid = r.get("data", {}).get("IsPaidUser")
        total_remain = 0.0
        out = []
        for i, p in enumerate(pkgs):
            remain_f = float(p.get("CycleRemainCapacity", 0) or 0)
            total_f = float(p.get("CycleTotalCapacity", 0) or 0)
            used_f = float(p.get("CycleUsedCapacity", 0) or 0)
            total_remain += remain_f
            pkg_name = "主套餐" if i == 0 else "加量包%d" % i
            out.append("%s剩余%s(共%s,已用%s)" % (pkg_name,
                       _clean_num(remain_f), _clean_num(total_f), _clean_num(used_f)))
        if meta is not None:
            meta["total_remain"] = total_remain
        text = ("暂无套餐" if not out
                else "剩余积分合计%s（%s）" % (
                    _clean_num(total_remain), "；".join(out)))
        expiry, expiry_warning = queryCreditExpiry(s)
        if expiry:
            text += "\n   " + expiry
        if meta is not None:
            meta["expiry_line"] = expiry
            meta["expiry_warning"] = expiry_warning
        return text, paid
    except Exception as e:
        return "查询失败:" + str(e)[:40], False


def queryUsage(s):
    """用量查询：资源总数/总用量"""
    try:
        r = api_retry(s, "POST", BASE + "/billing/meter/get-user-resource", body={},
                      retries=3, gap=2.0).json()
        resp = r.get("data", {}).get("Response", {}).get("Data", {}) or {}
        return "共%d类资源，本月已使用%s次" % (resp.get("TotalCount", "?"), resp.get("TotalDosage", "?"))
    except Exception:
        return "用量数据延迟2-3小时"


# ---------- 各任务配方（全部经过实测） ----------
def _checkin_activity_warn(sd):
    """签到活动到期预警（只读判断，对齐上游 checkin_activity.go 口径）。

    CN 字段：active / end_time（"YYYY-MM-DD HH:MM:SS" CST）/ activity_name。
    距 end_time 不足 7 天、或活动已关闭时给出提示，避免“活动结束才发现收入断档”。
    """
    import datetime
    name = sd.get("activity_name") or "签到活动"
    if sd.get("active") is False:
        return "⚠️%s已结束" % name
    raw = str(sd.get("end_time") or "")
    if len(raw) < 19:
        return ""
    try:
        end = datetime.datetime.strptime(raw[:19], "%Y-%m-%d %H:%M:%S")
    except Exception:
        return ""
    days = (end - beijing_now().replace(tzinfo=None)).total_seconds() / 86400.0
    if days < 0:
        return "⚠️%s已到期" % name
    if days <= 7:
        # 当日用「今日」，其余直接给日期（天数四舍五入容易歧义）
        when = "今日" if end.date() == beijing_today() else "%d-%d" % (end.month, end.day)
        return "⚠️%s%s结束" % (name, when)
    return ""


def _checkin_status(s):
    """签到活动读数（只读）：streak_days / total_credits / is_streak_day / next_streak_day / end_time。

    与成长中心的「活跃连签」（/v2/activity/growth/streak，热力墙/使用事件驱动）是两套
    完全不同的指标——日志/推送里一律写作「签到连签」以免混淆（issue #21）。
    """
    try:
        return (s.post(BASE + "/v2/billing/meter/checkin-activity-status", json={}, timeout=20,
                       verify=False).json().get("data") or {})
    except Exception:
        return {}


def _checkin_tail(s):
    """签到活动读数尾注：签到连签 / 累计积分 / 连签奖励日 / 到期预警（只读，失败返回空串）。

    上游多仓共用口径：POST /v2/billing/meter/checkin-activity-status 返回
    today_checked_in / streak_days / total_credits / is_streak_day / next_streak_day。
    """
    try:
        sd = _checkin_status(s)
        parts = []
        if sd.get("streak_days") is not None:
            parts.append("签到连签%s天" % sd["streak_days"])
        if sd.get("total_credits") is not None:
            parts.append("累计%s" % sd["total_credits"])
        if sd.get("is_streak_day"):
            parts.append("🎉今日为连签奖励日")
        elif sd.get("next_streak_day"):
            parts.append("距下一连签奖励 %s 天" % sd["next_streak_day"])
        warn = _checkin_activity_warn(sd)
        if warn:
            parts.append(warn)
        return "（%s）" % "，".join(parts) if parts else ""
    except Exception:
        return ""


def _heatmap_today_score(s):
    """读取成长热力图今日 score；未找到或查询失败返回 None。"""
    try:
        payload = s.get(
            BASE + "/v2/activity/growth/heatmap",
            timeout=20, verify=False).json() or {}
        data = payload.get("data") or {}
        today_value = data.get("today")
        if isinstance(today_value, dict):
            today = str(today_value.get("date") or "")[:10]
        else:
            today = str(today_value or "")[:10]
        if not today:
            today = beijing_today().isoformat()
        for cell in data.get("cells") or []:
            if not isinstance(cell, dict):
                continue
            if str(cell.get("date") or "")[:10] != today:
                continue
            score = cell.get("score")
            if type(score) in (int, float):
                return score
        return None
    except Exception:
        return None


def t_daily_activity(s, uid, nick, log):
    """点亮成长中心活跃连登。

    签到接口只推进签到活动自己的连签；成长中心的 `growth/streak` 与热力图
    只认 `/v2/report` 的 `chat_request_send`。每天补发一条，幂等。
    """
    state_file = os.getenv("WORKBUDDY_ACTIVITY_STATE", "").strip() or os.path.join(
        STATE_DIR, "workbuddy_activity_state.json")
    today = beijing_today().isoformat()
    state = {}
    try:
        if os.path.isfile(state_file):
            with open(state_file, "r", encoding="utf-8") as handle:
                value = json.load(handle)
                state = value if isinstance(value, dict) else {}
    except Exception:
        state = {}
    def _ping():
        """跑一次真实对话（默认免费模型 glm-5.2）并回读热力图。"""
        try:
            ping_conv, _ping_reply, _ping_mid = webchat2(s, "activity", "你好，回答OK即可")
        except Exception as exc:
            log("   🔥每日活跃: 真实对话失败 %s" % str(exc)[:60])
            return False, None
        if not ping_conv:
            log("   🔥每日活跃: 真实对话未建立会话")
            return False, None
        time.sleep(3)
        ping_score = _heatmap_today_score(s)
        return bool(ping_score and ping_score > 0), ping_score

    if state.get(uid) == today:
        log("   🔥每日活跃: 今日已上报，跳过")
        return

    # 强制模式：不发合成事件，直接调免费模型完成一次真实对话。
    # 对应 issue #68 —— 「活跃地图」只认真实对话的账号用这个开关。
    _force_raw = (os.environ.get("WORKBUDDY_ACTIVITY_FORCE_CHAT") or "").strip().lower()
    if globals().get("ACTIVITY_FORCE_CHAT", False) or _force_raw in ("1", "true", "yes", "on"):
        log("   🔥每日活跃: 强制真实对话模式（跳过合成事件）")
        score = _heatmap_today_score(s)
        if score and score > 0:
            log("   🔥每日活跃: 热力图已有点数 %s 分，无需补" % score)
            ok = True
        else:
            ok, score = _ping()
        if ok:
            log("   🔥每日活跃: 真实对话已点亮，热力图 %s 分" % score)
            try:
                state[uid] = today
                with open(state_file, "w", encoding="utf-8", newline="\n") as handle:
                    json.dump(state, handle, ensure_ascii=False, indent=2)
                    handle.write("\n")
            except Exception as exc:
                log("   🔥每日活跃: 本地去重状态保存失败 %s" % str(exc)[:50])
        else:
            log("   🔥每日活跃: 真实对话未点亮热力图，下轮继续重试")
        return

    now = int(time.time() * 1000)
    conv_id = _new_conversation_id()
    request_id = _new_message_id()
    event = {
        "eventCode": "chat_request_send",
        "timestamp": now,
        "reportDelay": 0,
        "mode": "craft",
        "conversationId": conv_id,
        "requestId": request_id,
        "inputLength": 12,
        "requestModelId": "deepseek-v4-flash",
        "requestModelName": "DeepSeek V4 Flash",
        "isPlan": False,
        "isAutoExecuteTerminal": False,
        "isAutoModify": False,
        "codebaseEnable": False,
        "maxToken": 0,
        "maxSteps": 0,
        "temperature": 0,
        "maxRetries": 0,
        "mentionContexts": [],
        "knowledgeId": [],
        "knowledgeName": [],
        "codebaseId": "",
        "mentionContextCount": 0,
        "command": "",
        "expertId": "",
        "recommendId": "",
        "skillId": "",
        "skillCount": 0,
        "totalCount": 0,
        "fileUri": "",
        "presentAt": now,
        "traceId": "",
        "rootRequestId": request_id,
        "parentConversationId": conv_id,
        "agentName": "default",
        "agentType": "conversation",
        "userId": uid,
    }
    status = report(
        s, uid, nick, [event],
        base=CBDOMAIN,
        headers={
            "Origin": CBDOMAIN,
            "Referer": CBDOMAIN + "/",
            "User-Agent": WORKBUDDY_UA_CN,
            "X-User-Id": uid,
            "X-Domain": "copilot.tencent.com",
        },
    )
    if status not in (200, 201):
        log("   🔥每日活跃: 上报失败 HTTP %s" % status)
        return

    # HTTP 200 只代表事件已受理，必须由热力图 score 确认真正计分。
    score = _heatmap_today_score(s)
    if score is None:
        log("   🔥每日活跃: 合成事件已发送，热力图回读失败（不写本地完成标记）")
    elif score > 0:
        log("   🔥每日活跃: 热力图已点亮 %s 分" % score)
    elif _env_enabled("WORKBUDDY_ACTIVITY_CHAT_FALLBACK", True):
        log("   🔥每日活跃: 合成事件未计分，尝试一次真实对话兜底")
        ok, score = _ping()
        if ok:
            log("   🔥每日活跃: 真实对话兜底成功，热力图 %s 分" % score)
    else:
        log("   🔥每日活跃: 合成事件未计分，真实对话兜底已关闭")

    if not score or score <= 0:
        log("   🔥每日活跃: 今日计分仍未确认，下轮继续重试")
        return
    try:
        state[uid] = today
        with open(state_file, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    except Exception as exc:
        log("   🔥每日活跃: 本地去重状态保存失败 %s" % str(exc)[:50])
    try:
        data = (s.get("https://copilot.tencent.com/activity/growth/streak",
                      timeout=20, verify=False).json().get("data") or {})
        days = (data.get("streak") or {}).get("days")
        if days in (None, 0):
            log("   🔥每日活跃: 已上报，连登读数稍后刷新")
        else:
            log("   🔥每日活跃: 已点亮，连登 %s 天" % days)
    except Exception:
        log("   🔥每日活跃: 已上报")


def _sign_retry_path():
    return (os.environ.get("WORKBUDDY_SIGN_RETRY", "").strip()
            or SIGN_RETRY_FILE)


def _sign_retry_key(uid):
    """用 UID 哈希隔离账号，状态文件不落手机号、UID 或凭据。"""
    return hashlib.sha256(
        ("workbuddy-sign-retry:%s" % str(uid or "")).encode("utf-8")
    ).hexdigest()[:16]


def _sign_retry_load():
    path = _sign_retry_path()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return path, data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return path, {}


def _sign_retry_save(path, data):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = "%s.tmp-%s" % (path, os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def _sign_retry_record(uid, now=None):
    """返回该账号当日补签记录及是否到点；跨日旧状态视为不存在。"""
    _path, data = _sign_retry_load()
    record = data.get(_sign_retry_key(uid))
    if not isinstance(record, dict):
        return None, False
    today = beijing_today().isoformat()
    if str(record.get("day") or "") != today:
        return None, False
    now = int(time.time() if now is None else now)
    return dict(record), now >= _as_int(record.get("next_at"))


def _schedule_sign_retry(uid, now=None):
    """从首次失败时刻起排队 10/40 分钟两轮；第三轮失败即清空并标记耗尽。"""
    path, data = _sign_retry_load()
    today = beijing_today().isoformat()
    data = {
        key: value for key, value in data.items()
        if isinstance(value, dict) and str(value.get("day") or "") == today
    }
    key = _sign_retry_key(uid)
    record = data.get(key)
    now = int(time.time() if now is None else now)
    if not isinstance(record, dict):
        record = {"day": today, "started_at": now, "round": 0}
    round_index = _as_int(record.get("round"))
    if round_index >= len(SIGN_RETRY_DELAYS):
        data.pop(key, None)
        _sign_retry_save(path, data)
        return None, True
    record["day"] = today
    record["started_at"] = _as_int(record.get("started_at"), now)
    record["round"] = round_index + 1
    record["next_at"] = record["started_at"] + SIGN_RETRY_DELAYS[round_index]
    record["last_failure_at"] = now
    data[key] = record
    _sign_retry_save(path, data)
    return dict(record), False


def _sign_retry_clear(uid):
    path, data = _sign_retry_load()
    key = _sign_retry_key(uid)
    if key not in data:
        return False
    data.pop(key, None)
    _sign_retry_save(path, data)
    return True


def _is_retryable_checkin_failure(status_code, payload):
    """只认生产实测的 500 + code=10001 + 明确“稍后重试”。"""
    if _as_int(status_code, -1) != 500 or not isinstance(payload, dict):
        return False
    if _as_int(payload.get("code"), -1) != 10001:
        return False
    message = str(payload.get("msg") or payload.get("message") or "")
    return "稍后重试" in message


def t_sign(s, uid, nick, log, status_out=None, retry_only=False):
    """每日签到 + 签到活动读数（连签天数 / 累计积分 / 连签奖励日）

    先查活动状态，确认在活动期且今天未签才 POST。daily-checkin 对瞬时错误
    （网络/5xx）有界重试；credit_delayed=true 会明确记为待入账，不当领取失败。
    只有 HTTP 500 + code=10001 + “稍后重试”进入跨进程补签队列；retry_only
    只处理已到点的补签状态，不执行主动任务或每日活跃。

    `status_out` 为调用方传入的 dict，用于回传签到结论供通知策略判断：
      checked_in   True=今天确实已签（含幂等命中「今天已签到」）
    """
    now = int(time.time())
    retry_record, retry_due = _sign_retry_record(uid, now)
    if retry_only and retry_record is None:
        log("   ℹ️签到补签: 无待处理状态，跳过")
        return
    if retry_record is not None and not retry_due:
        next_at = _as_int(retry_record.get("next_at"))
        wait_minutes = max(1, int(math.ceil(max(0, next_at - now) / 60.0)))
        log("   ⏳签到补签: 已排队，约 %d 分钟后到点" % wait_minutes)
        if status_out is not None:
            status_out["pending_retry"] = True
            status_out["retry_at"] = next_at
            status_out["retry_round"] = _as_int(retry_record.get("round"))
        return
    retry_attempt = retry_record is not None

    def clear_retry_state():
        if not retry_attempt:
            return
        try:
            _sign_retry_clear(uid)
        except Exception as exc:
            log("   ⚠️签到补签状态清理失败: %s" % str(exc)[:60])

    def after_sign():
        if not retry_only:
            t_daily_activity(s, uid, nick, log)

    def handle_inconclusive_retry(reason):
        """消费已到点的补签轮次，避免网络异常后每个 cron 重复请求。"""
        if not retry_attempt:
            return
        try:
            record, exhausted = _schedule_sign_retry(
                uid, now=int(time.time()))
        except Exception as exc:
            log("   ❌签到补签%s，且状态落盘失败: %s" % (
                reason, str(exc)[:60]))
            return
        if status_out is not None:
            status_out["pending_retry"] = bool(record)
            status_out["retry_exhausted"] = exhausted
            if record:
                status_out["retry_at"] = record.get("next_at")
                status_out["retry_round"] = record.get("round")
        if record:
            log("   ⏳签到补签%s，已排下一轮" % reason)
        else:
            log("   ⚠️签到补签%s，两轮机会已用完" % reason)

    try:
        status_response = api_retry(
            s, "POST", BASE + "/v2/billing/meter/checkin-activity-status",
            body={}, retries=3, gap=2.0)
        status_payload = status_response.json() or {}
    except Exception as exc:
        handle_inconclusive_retry("状态查询异常")
        log("   ❌签到状态查询失败（网络/5xx 重试后仍失败）: %s" % str(exc)[:60])
        return
    if is_enterprise_denial(status_response.status_code, status_payload):
        clear_retry_state()
        log("   🏢 企业版账号：上游不支持签到与个人成长任务（本次跳过）")
        return
    if not (200 <= status_response.status_code < 300):
        clear_retry_state()
        log("   ❌签到状态查询失败: HTTP %s" % status_response.status_code)
        return
    status_code = status_payload.get("code")
    if status_code is not None and not _api_code_ok(status_code):
        clear_retry_state()
        log("   ❌签到状态查询失败: %s" % str(
            status_payload.get("msg") or "code %s" % status_code)[:60])
        return
    status_data = status_payload.get("data") or {}
    if status_data.get("active") is False:
        name = str(status_data.get("activity_name") or "").strip()
        clear_retry_state()
        log("   ℹ️签到活动未开启%s" % ("（%s）" % name if name else ""))
        after_sign()
        return
    if status_data.get("today_checked_in") in (True, 1):
        clear_retry_state()
        log("   ✅签到: 今天已签到%s" % _checkin_tail(s))
        if status_out is not None:
            status_out["checked_in"] = True
        after_sign()
        return

    try:
        claim_response = api_retry(
            s, "POST", BASE + "/v2/billing/meter/daily-checkin",
            body={}, retries=3, gap=2.0)
        claim_payload = claim_response.json() or {}
    except Exception as exc:
        handle_inconclusive_retry("领取请求异常")
        log("   ❌签到请求失败（网络/5xx 重试后仍失败）: %s" % str(exc)[:60])
        return
    if is_enterprise_denial(claim_response.status_code, claim_payload):
        clear_retry_state()
        log("   🏢 企业版账号：上游不支持签到与个人成长任务（本次跳过）")
        return
    if _is_retryable_checkin_failure(
            claim_response.status_code, claim_payload):
        try:
            record, exhausted = _schedule_sign_retry(
                uid, now=int(time.time()))
        except Exception as exc:
            log("   ❌签到瞬时失败，且补签状态落盘失败: %s" % str(exc)[:60])
            return
        if status_out is not None:
            status_out["pending_retry"] = bool(record)
            status_out["retry_exhausted"] = exhausted
            if record:
                status_out["retry_at"] = record.get("next_at")
                status_out["retry_round"] = record.get("round")
        if record:
            log("   ⏳签到瞬时失败（500/10001），已排第 %s 轮补签" % (
                record.get("round")))
        else:
            log("   ⚠️签到两轮补签均遇瞬时失败，今日补签队列已结束")
        return
    if not (200 <= claim_response.status_code < 300):
        clear_retry_state()
        log("   ❌签到失败: HTTP %s" % claim_response.status_code)
        return
    claim_code = claim_payload.get("code")
    claim_data = claim_payload.get("data") or {}
    message = str(claim_payload.get("msg") or "").strip()
    message_lower = message.lower()
    credit = claim_data.get("credit")
    credit_delayed = claim_data.get("credit_delayed") is True
    if _api_code_ok(claim_code) and (credit is not None or credit_delayed):
        fresh = _checkin_status(s)
        pending = fresh and fresh.get("today_checked_in") not in (True, 1)
        if credit is not None:
            reward_text = "+%s积分" % credit
        else:
            reward_text = "积分待入账（credit_delayed=true）"
        log("   ✅签到成功 %s%s%s" % (
            reward_text, _checkin_tail(s),
            "（状态稍后刷新）" if pending else ""))
        clear_retry_state()
        if status_out is not None:
            status_out["checked_in"] = True
        after_sign()
        return
    if _api_code_ok(claim_code) and any(
            marker in message_lower for marker in ("已签到", "已领取", "already")):
        clear_retry_state()
        log("   ✅签到: %s%s" % (message, _checkin_tail(s)))
        if status_out is not None:
            status_out["checked_in"] = True
        after_sign()
        return
    if claim_code in (10001, "10001"):
        clear_retry_state()
        fresh = _checkin_status(s)
        if fresh.get("today_checked_in") in (True, 1):
            log("   ✅签到: 状态回读确认今日已签%s" % _checkin_tail(s))
            if status_out is not None:
                status_out["checked_in"] = True
            after_sign()
            return
        log("   ❌签到未确认: code 10001 但状态未显示今日已签 %s" % message[:60])
        after_sign()
        return
    clear_retry_state()
    log("   ❌签到未确认: %s" % (
        message or ("code %s，回执缺少 credit" % claim_code))[:80])
    after_sign()


def _accept_response_settled(status, message=""):
    """接受回执是否已结算；already completed 以 message 形式出现时同样算完成。"""
    status = str(status or "").strip().lower()
    if status in ("accepted", "already_accepted", "completed", "already_completed", "claimed"):
        return True
    message = str(message or "").strip().lower()
    return any(marker in message for marker in (
        "task already completed",
        "already completed",
        "already been completed",
        "already claimed",
        "已领取",
        "已完成",
    ))


def t_accept_all(s, uid, nick, log, rows=None, done_codes=None):
    """接受全部未接受任务：批量 accept → 解析逐项结果 → 前置依赖补救 → 未落账逐个重试。

    ⚠️ accept 响应是**逐任务**返回状态：
        {"code":0, "data":{"results":[{"task_code":..,"status":"accepted"|"error","message":..}]}}
    顶层 code=0 只代表请求送达，不代表每项都登记成功（实测存在整体 error 的形态）。
    ⚠️ 部分任务带前置条件：message 为 `prerequisite not met: <task_code>`（如 first_buddy
       表示该账号还没有 Buddy 实例），此时先补跑前置任务再重试登记。
    """
    if rows is None:
        try:
            r = s.get(BASE + "/v2/activity/growth/tasks", timeout=25, verify=False).json()
            rows = (r.get("data") or {}).get("tasks") or []
        except Exception as e:
            log("   📋批量接受读取任务失败: %s" % str(e)[:60])
            return
    else:
        rows = list(rows)
    done_codes = set(done_codes or ())
    todo = []
    seen = set()
    for task in rows:
        if not isinstance(task, dict) or task.get("locked"):
            continue
        status = str(task.get("accept_status") or task.get("status") or "").strip().lower()
        claimed = task.get("claimed")
        if (status != "not_accepted"
                or claimed is True
                or str(claimed).strip().lower() == "true"):
            continue
        code = str(task.get("task_code") or task.get("code") or "").strip()
        if code and code not in done_codes and code not in seen:
            seen.add(code)
            todo.append(code)
    if not todo:
        return
    # ---- 1) 批量接受 + 解析逐项结果 ----
    resp = {}
    bad = []
    try:
        r2 = s.post(BASE + "/v2/activity/growth/tasks/accept",
                    json={"task_codes": todo}, timeout=20, verify=False)
        d2 = r2.json()
        for x in ((d2.get("data") or {}).get("results") or []):
            if isinstance(x, dict) and x.get("task_code"):
                resp[x["task_code"]] = (x.get("status") or "", x.get("message") or "")
        ok = [c for c in todo
              if _accept_response_settled(*resp.get(c, ("", "")))]
        bad = [(c, resp[c][0], resp[c][1]) for c in todo
               if c in resp and not _accept_response_settled(*resp[c])]
        nolog = [c for c in todo if c not in resp]
        log("   📋批量接受 %d 项 → 已结算 %d / 待回读 %d%s" % (
            len(todo), len(ok), len(bad) + len(nolog),
            ("（%d 项无返回）" % len(nolog)) if nolog else ""))
        for c, st, m in bad[:6]:
            log("      … %s 待回读: %s %s" % (c, st, m[:70]))
        if len(bad) > 6:
            log("      ...另 %d 项" % (len(bad) - 6))
    except Exception as e:
        log("   📋批量接受异常: %s" % str(e)[:60])
    # ---- 1.5) 前置依赖补救：message 形如 "prerequisite not met: first_buddy (...)" ----
    need = {}
    for c, st, m in bad:
        if "prerequisite not met:" in m:
            pcode = m.split("prerequisite not met:", 1)[1].strip().split(" ")[0].strip("()[]")
            need.setdefault(pcode, []).append(c)
    for pcode, ptasks in need.items():
        log("   🧩 %d 项待前置「%s」满足: %s" % (len(ptasks), pcode, ",".join(ptasks[:6])))
        if pcode == "first_buddy":
            if ensure_first_buddy(s, uid, nick, log):
                log("      ✅ Buddy 已就绪，进入重试登记")
            else:
                log("      ⚠️ 服务端仍无 Buddy 实例：该账号需先在桌面端/小程序完成一次领养引导，本次 %d 项保持未登记" % len(ptasks))
        else:
            log("      ⚠️ 前置「%s」脚本暂无法自动完成" % pcode)
    # ---- 2) 回读验证 + 逐个重试（上游存在 200+OK 但未落账的形态）----
    # 落账是异步的：批量 accept 回 accepted 后，任务列表要过几秒才翻状态。
    # 旧实现只 sleep(2) 读一次，把还在途中的 10 项判成「未落账」，
    # 重试又撞上 already_accepted 再判失败，整条任务链被误跳过。
    time.sleep(ACCEPT_BATCH_SETTLE)
    settled = ("accepted", "already_accepted", "completed", "claimed")
    pending = list(todo)
    for round_index in range(max(1, ACCEPT_BATCH_TRIES)):
        states = _growth_task_status_map(s)
        pending = [c for c in todo if states.get(c) not in settled]
        if not pending:
            break
        if round_index + 1 < max(1, ACCEPT_BATCH_TRIES):
            time.sleep(ACCEPT_BATCH_SETTLE)
    if not pending:
        log("   ✅ 全部登记生效（%d 项）" % len(todo))
        return
    log("   🔁 %d 项未落账，逐个重试..." % len(pending))
    still = []
    for c in pending:
        try:
            accepted = _accept_with_verify(s, c, log)
        except Exception as exc:
            log("      ⚠️ %s 重试异常: %s" % (c, str(exc)[:80]))
            accepted = False
        if not accepted:
            still.append(c)
        time.sleep(1.0)
    if still:
        log("   ⚠️ 仍无法登记 %d 项: %s" % (len(still), ",".join(still[:10])))
        log("      （这些任务的上报可能不被计数，请把本段日志反馈给作者）")
    else:
        log("   ✅ 重试后全部登记生效")




def _buddy_app_codes(snapshot=None, rows=None):
    """Buddy 应用任务代码：固定两个 + 动态发现的「发现应用」类新任务。

    WorkBuddy 会不定时上线新版「体验 WorkBuddy『发现应用』」任务（不同 task_code，
    可能带客户端版本门槛）。这里按标题/描述匹配，避免新 code 未收录就被漏掉。
    """
    codes = ["Buddy_APP_Click"]
    if rows is None and isinstance(snapshot, dict):
        rows = list((snapshot.get("rows") or {}).values())
    for row in (rows or []):
        if not isinstance(row, dict):
            continue
        code = str(row.get("task_code") or row.get("code") or "").strip()
        if not code or code in codes:
            continue
        blob = " ".join(str(row.get(k) or "") for k in
                        ("title", "task_title", "task_name", "task_desc", "description"))
        if "发现应用" in blob or "Buddy 应用" in blob or "Buddy应用" in blob:
            codes.append(code)
            globals().setdefault("_BUDDY_APP_DYNAMIC_CODES", set()).add(code)
    return codes


def t_buddy_apps(s, uid, nick, log):
    """发现应用/企鹅教师助手：desktop_buddy5_sequence + report_desktop_events"""
    try:
        codes = _buddy_app_codes(rows=_growth_task_rows(s))
    except NameError:
        # 单测按源码装载本函数时不会带上这两个 helper，退回固定 code
        codes = ["Buddy_APP_Click"]
    for task in codes:
        st, cur, tgt = prog(s, task)
        if st is None:
            # 未下发（如 Buddy_App_QQ 已下线）→ 静默跳过，不发 buddyapp 五连
            continue
        if st in ("completed", "claimed"):
            continue
        # 统一用真机验证过的「企鹅教师助手」Buddy（cb_y5Dy46tPQGGWtueMxXbe）：
        # 实测进入它会把 Buddy_App（进入任意一个 Buddy 应用）与 Buddy_App_QQ 一并点亮；
        # 旧代码给 Buddy_App 用的 "buddy-app-default" 是占位 id，不是真实应用。
        buddy_id = QQ_TPL
        buddy_name = "企鹅教师助手"
        evs = desktop_buddy5_sequence(uid, nick, buddy_id, buddy_name)
        try:
            report_status = report_desktop_events(s, uid, nick, evs)
            if report_status < 200 or report_status >= 300:
                log("   %s: buddyapp 五连上报失败 HTTP %s" % (
                    task, report_status))
                continue
            time.sleep(4)
            st2, cur2, tgt2 = prog(s, task)
            log("   %s: buddyapp 五连已受理，回读 %s %s/%s" % (
                task, st2, cur2, tgt2))
            if st2 == "completed":
                claim(s, task, log)
        except Exception as e:
            log("   %s: buddyapp failed %s" % (task, str(e)[:60]))
    log("   发现应用/企鹅教师助手: %s" % " / ".join(
        "%s=%s" % (c, prog(s, c)[0]) for c in codes))




























# ---------- 互动玩法（经实测验证的成长中心链路） ----------
def t_lottery(s, uid, nick, log):
    """抽奖：查剩余次数并全部抽完"""
    try:
        r = s.get(BASE + "/v2/activity/growth/lottery/chances", timeout=20, verify=False).json()
        cd = r.get("data", {})
        chances = cd.get("balance", cd.get("chances", cd.get("remaining", 0)))
        if not chances:   # 备用口径：/lottery/summary 的 chances
            try:
                sd = s.get(BASE + "/v2/activity/growth/lottery/summary", timeout=20,
                         verify=False).json().get("data") or {}
                chances = sd.get("chances", sd.get("balance", 0))
            except Exception:
                chances = 0
        if not chances or chances <= 0:
            log("   🎰抽奖: 无次数")
            return
        won = []
        for i in range(int(chances)):
            if i > 0:
                time.sleep(2)
            rr = s.post(BASE + "/v2/activity/growth/lottery/draw",
                        json={"client_token": "draw-" + str(uuid.uuid4())}, timeout=20, verify=False).json()
            if rr.get("code") == 0:
                dd = rr.get("data", {})
                prize = str(dd.get("prize_name", dd.get("name", "?")))
                if dd.get("prize_type") == "physical":
                    prize += "（实物奖，需在成长中心填写收货地址）"
                won.append(prize)
            else:
                log("   🎰抽奖失败: %s" % str(rr.get("msg", ""))[:40])
                break
        log("   🎰抽奖: %s" % ("、".join(won) if won else "无结果"))
    except Exception as e:
        log("   🎰抽奖异常: %s" % str(e)[:50])


def t_blindbox(s, uid, nick, log, travel_state=None):
    """盲盒：仅在旅行状态已确认 idle 时开（每次10能量，最多5次）。"""
    state = (travel_state or {}).get("state") if isinstance(travel_state, dict) else ""
    if state != "idle":
        log("   📦盲盒: 旅行状态%s，跳过" % (state or "未知"))
        return 0
    try:
        q = s.get(BASE + "/v2/activity/growth/buddy/quota", timeout=20, verify=False).json()
        qd = q.get("data", {})
        affordable = qd.get("affordable", 0)
        if not affordable or affordable <= 0:
            log("   📦盲盒: 能量不足 (%s/10)" % qd.get("balance", "?"))
            return 0
        n = min(affordable, 5)
        got = []
        for _ in range(n):
            rr = s.post(BASE + "/v2/activity/growth/buddy/open", json={"count": 1}, timeout=20, verify=False).json()
            if rr.get("code") == 0:
                results = rr.get("data", {}).get("results", [])
                if results:
                    it = results[0]
                    ins = it.get("instance", {}); tpl = it.get("template", {})
                    got.append("%s(%s)" % (ins.get("name", tpl.get("name", "?")), ins.get("rarity", tpl.get("rarity", ""))))
            else:
                break
            time.sleep(1.5)
        log("   📦盲盒: %s" % ("、".join(got) if got else "开启失败"))
        return len(got)
    except Exception as e:
        log("   📦盲盒异常: %s" % str(e)[:50])
        return 0


def t_buddy_info(s, uid, nick, log):
    """Buddy 信息，返回 Buddy 数据供通知展示。"""
    try:
        r = s.get(BASE + "/v2/activity/growth/buddy/info", timeout=20, verify=False).json()
        if r.get("code") == 0:
            b = r.get("data", {}).get("buddy", r.get("data", {}))
            log("   🐱Buddy: %s (%s)%s" % (b.get("name", "?"), b.get("rarity", ""),
                                           ", " + b.get("personality") if b.get("personality") else ""))
            return b
    except Exception:
        pass
    return None


def _read_travel_status(s, log):
    """读取并校验旅行状态；未知状态返回 None，调用方不得继续开盒或派出。"""
    st = s.get(BASE + "/v2/activity/growth/buddy/travel/status",
               timeout=20, verify=False).json()
    if not _api_code_ok(st.get("code")):
        log("   🐾旅行: 状态获取失败")
        return None
    data = st.get("data") or {}
    state = str(data.get("state") or "").strip().lower()
    if state not in ("idle", "traveling", "arrived"):
        log("   🐾旅行: 状态无法识别(%s)，跳过盲盒与派出" % (state or "空"))
        return None
    return data, state


def _travel_observe(s, uid, nick, log, claim_arrived):
    """读取旅行状态；启用旅行时领取 arrived 礼物并回读确认 idle。"""
    try:
        vis = s.get(BASE + "/v2/activity/growth/buddy/visible", timeout=20, verify=False).json()
        if _api_code_ok(vis.get("code")):
            vd = vis.get("data") or {}
            if not vd.get("buddy_visible", True) or not vd.get("has_buddy", True):
                log("   🐾旅行: 无Buddy，跳过盲盒与派出")
                return {"state": "no_buddy"}
        observed = _read_travel_status(s, log)
        if observed is None:
            return None
        sd, state = observed
        if state == "arrived":
            if not claim_arrived:
                log("   🐾旅行: 已到达但礼物尚未领取，跳过盲盒")
                return {"state": "arrived", "daily_limit_reached": bool(
                    sd.get("daily_limit_reached"))}
            record_id = sd.get("record_id")
            if record_id in (None, "", 0):
                log("   🐾旅行: 已到达但状态缺少 record_id，本轮不领奖也不重新派出")
                return None
            claim_response = s.post(
                BASE + "/v2/activity/growth/buddy/travel/claim",
                json={"record_id": record_id}, timeout=20, verify=False)
            try:
                rr = claim_response.json() or {}
            except Exception:
                rr = {}
            reward = _dig(rr, "reward_credit")
            if (200 <= claim_response.status_code < 300
                    and _api_code_ok(rr.get("code"))
                    and reward is not None):
                log("   🐾旅行: 🎉领取礼物 +%s积分" % reward)
            else:
                log("   🐾旅行: 领取未确认 %s" % str(
                    rr.get("msg") or "HTTP %s" % claim_response.status_code)[:60])
                return None
            observed = _read_travel_status(s, log)
            if observed is None:
                return None
            sd, state = observed
            if state != "idle":
                log("   🐾旅行: 领取后状态仍为 %s，跳过盲盒与派出" % state)
                return {"state": state, "daily_limit_reached": bool(
                    sd.get("daily_limit_reached"))}
        if state == "traveling":
            remain = max(0, (sd.get("arrive_at", 0) - sd.get("server_now", 0)) // 60)
            log("   🐾旅行: 旅行中，约%s分钟后到达" % remain)
            return {"state": "traveling"}
        return {"state": "idle",
                "daily_limit_reached": bool(sd.get("daily_limit_reached"))}
    except Exception as e:
        log("   🐾旅行异常: %s" % str(e)[:50])
        return None


def t_travel_prepare(s, uid, nick, log):
    """旅行前置：处理 arrived 礼物，并仅在回读确认 idle 后允许开盒/派出。"""
    return _travel_observe(s, uid, nick, log, claim_arrived=True)


def t_travel_probe(s, uid, nick, log):
    """旅行禁用但盲盒启用时，只读探测；arrived 不领奖且不允许开盒。"""
    return _travel_observe(s, uid, nick, log, claim_arrived=False)


def t_travel_depart(s, uid, nick, log, travel_state=None):
    """在旅行状态已确认 idle 且今日次数未用尽时派出。"""
    if (not isinstance(travel_state, dict)
            or travel_state.get("state") != "idle"):
        return False
    if travel_state.get("daily_limit_reached"):
        log("   🐾旅行: 今日次数已用尽")
        return False
    try:
        cfg = s.get(BASE + "/v2/activity/growth/buddy/travel/config", timeout=20, verify=False).json()
        locs = (cfg.get("data") or {}).get("locations", [])
        if not locs:
            log("   🐾旅行: 无目的地")
            return False
        rr = s.post(BASE + "/v2/activity/growth/buddy/travel/depart",
                    json={"location_id": locs[0].get("id")}, timeout=20, verify=False).json()
        if rr.get("code") == 0:
            remain = max(0, (rr.get("data", {}).get("arrive_at", 0) - rr.get("data", {}).get("server_now", 0)) // 3600)
            log("   🐾旅行: ✅已出发，约%s小时后到达（下次运行自动领取）" % remain)
            return True
        else:
            log("   🐾旅行: 出发失败 %s" % str(rr.get("msg", ""))[:40])
            return False
    except Exception as e:
        log("   🐾旅行异常: %s" % str(e)[:50])
        return False




def t_travel_blindbox_cycle(s, uid, nick, log, do_travel=True, do_blindbox=True):
    """固定顺序：旅行礼物/状态 → 盲盒 → 旅行派出。"""
    travel_state = (
        t_travel_prepare(s, uid, nick, log)
        if do_travel else t_travel_probe(s, uid, nick, log)
    )
    if do_blindbox:
        t_blindbox(s, uid, nick, log, travel_state=travel_state)
    if do_travel:
        departed = t_travel_depart(s, uid, nick, log, travel_state=travel_state)
        if departed:
            travel_state = {"state": "traveling", "departed": True}
    return travel_state


def t_redeem(s, uid, nick, log, streak_days=None):
    """连登奖励兑换（7d/14d/28d 三档）

    以服务端 `redemption_status` 为准（上游 panel 实测：tier_7d/14d/28d_status =
    available / claimed / locked），已领取的档位不再发请求；本地连签天数仅作兜底。
    每次都必须用新的 client_token——复用旧键会被幂等去重吞掉本次领取。
    """
    tiers = [("7d", 7, "入门"), ("14d", 14, "进阶"), ("28d", 28, "巅峰")]
    status = {}
    try:
        stt = s.get(BASE + "/v2/activity/growth/streak", timeout=20, verify=False).json().get("data") or {}
        rs = stt.get("redemption_status") or {}
        status = {"7d": rs.get("tier_7d_status", ""), "14d": rs.get("tier_14d_status", ""),
                  "28d": rs.get("tier_28d_status", "")}
    except Exception:
        pass
    if not any(status.values()):   # 备用口径：/redeem/summary 的 starter/advanced/legendary_status
        try:
            rm = s.get(BASE + "/v2/activity/growth/redeem/summary", timeout=20,
                     verify=False).json().get("data") or {}
            for tier, key in (("7d", "starter"), ("14d", "advanced"), ("28d", "legendary")):
                if rm.get(key + "_status"):
                    status[tier] = rm[key + "_status"]
        except Exception:
            pass
    for tier, need, label in tiers:
        tst = status.get(tier, "")
        if tst == "claimed":
            continue  # 已兑换：静默
        if tst == "locked" or (streak_days is not None and streak_days < need):
            continue
        rr = s.post(BASE + "/v2/activity/growth/redeem",
                    json={"tier": tier, "client_token": "redeem-" + tier + "-" + str(uuid.uuid4())},
                    timeout=20, verify=False).json()
        code = rr.get("code", -1)
        if code == 0:
            d = rr.get("data", {})
            extra = " +%s补签卡" % d["cards_granted"] if d.get("cards_granted") else ""
            log("   🎁兑换%s档: +%s积分 +%s能量 +%s抽奖%s" % (label, d.get("credit_granted", 0),
                                                        d.get("energy_granted", 0),
                                                        d.get("chances_granted", 0), extra))
        elif code == 409:
            pass  # 已兑换：静默
        # 403=天数不足，静默


def t_badges(s, uid, nick, log):
    try:
        r = s.get(BASE + "/v2/activity/growth/badges", timeout=20, verify=False).json()
        badges = r.get("data", {}).get("badges", r.get("data", {}).get("list", []))
        earned = sum(1 for b in badges if isinstance(b, dict) and b.get("earned"))
        log("   🏅徽章: %s个" % earned)
    except Exception:
        pass


# ---------- 桌面端换血任务（RichMeow / skill_1） ----------
# 2026-09 桌面端升级为 -ai 变体：认证文件与数据目录都换了名字
_INFO_DIR = os.path.join(os.path.expanduser("~"), "AppData", "Local", "CodeBuddyExtension", "Data", "Public", "auth")
INFO_PATH = os.path.join(_INFO_DIR, "workbuddy-desktop-ai.info")
if not os.path.exists(INFO_PATH):  # 旧版桌面端回落
    INFO_PATH = os.path.join(_INFO_DIR, "workbuddy-desktop.info")






















def _benefit_state_path():
    return (os.environ.get("WORKBUDDY_BENEFIT_STATE", "").strip()
            or BENEFIT_STATE_FILE)


def _benefit_state_load():
    path = _benefit_state_path()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            value = json.load(handle)
            return value if isinstance(value, dict) else {}
    except Exception:
        return {}


def _benefit_state_save(state):
    path = _benefit_state_path()
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp_path, path)


def _benefit_guard_key(kind, uid, end_time):
    raw = "%s|%s|%s" % (kind, uid, end_time or "unknown")
    return "v1|" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _benefit_guard_get(kind, uid, end_time):
    return _benefit_state_load().get(_benefit_guard_key(kind, uid, end_time))


def _benefit_guard_mark(kind, uid, end_time, status, actual_credit=None):
    state = _benefit_state_load()
    state[_benefit_guard_key(kind, uid, end_time)] = {
        "status": status,
        "actual_credit": actual_credit,
        "recorded_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    _benefit_state_save(state)


def _benefit_status(s, path):
    response = api_retry(
        s, "POST", CBDOMAIN + path, body={}, retries=3, gap=1.5)
    try:
        payload = response.json() or {}
    except Exception:
        payload = {}
    if not (200 <= response.status_code < 300):
        raise RuntimeError("HTTP %s" % response.status_code)
    if is_enterprise_denial(response.status_code, payload):
        raise PermissionError("企业版账号不支持该福利")
    if payload.get("code") not in (0, 200, None):
        raise RuntimeError(str(payload.get("msg") or "code %s" % payload.get("code"))[:80])
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ValueError("状态回执缺少 data")
    return data


def _benefit_claim(s, path):
    response = api_retry(
        s, "POST", CBDOMAIN + path, body={}, retries=3, gap=1.5)
    try:
        payload = response.json() or {}
    except Exception:
        payload = {}
    return response.status_code, payload


def _benefit_actual_credit(payload):
    data = payload.get("data") if isinstance(payload, dict) else None
    if isinstance(data, dict) and "credit" in data:
        return data.get("credit")
    return None


def t_compensation(s, uid, log):
    """查询一次性补偿；同一账号同一活动期只尝试一次。"""
    try:
        current = _benefit_status(s, "/billing/meter/compensation-status")
    except PermissionError:
        log("   🏢补偿: 企业版账号不支持")
        return
    except Exception as exc:
        log("   ⚠️补偿状态查询失败: %s" % str(exc)[:80])
        return
    if not current.get("active"):
        return
    if current.get("claimed"):
        log("   🎊补偿积分: 已领取")
        return
    credit_num = _as_int(current.get("credit_num"))
    if credit_num <= 0:
        return

    deadline = str(current.get("end_time") or "")
    handled = _benefit_guard_get("compensation", uid, deadline)
    if handled:
        log("   🎊补偿: 本期已处理，跳过重复领取（本地防重）")
        return
    log("   🎊补偿待领取: %s积分%s" % (
        credit_num, "（截止%s）" % deadline if deadline else ""))
    try:
        status_code, result = _benefit_claim(
            s, "/billing/meter/claim-compensation")
    except Exception as exc:
        log("   ⚠️补偿领取请求失败: %s（下轮重试）" % str(exc)[:80])
        return

    business_code = result.get("code")
    actual_credit = _benefit_actual_credit(result)
    if 200 <= status_code < 300 and _api_code_ok(business_code):
        try:
            _benefit_guard_mark(
                "compensation", uid, deadline, "processed", actual_credit)
        except Exception as exc:
            log("   ⚠️补偿本地防重状态保存失败: %s" % str(exc)[:60])
        if actual_credit is not None and _as_int(actual_credit) > 0:
            log("   ✅补偿领取成功: +%s积分" % actual_credit)
        elif isinstance(result.get("data"), dict) and result["data"].get("already_claimed"):
            log("   🎊补偿: 已领取")
        else:
            log("   ℹ️补偿本期已处理；本次回执未提供实际到账额")
        return

    message = str(result.get("msg") or "HTTP %s" % status_code)
    if is_enterprise_denial(status_code, result):
        log("   🏢补偿: 企业版账号不支持")
    elif any(marker in message.lower() for marker in ("already", "已领取")):
        try:
            _benefit_guard_mark(
                "compensation", uid, deadline, "already_claimed", 0)
        except Exception:
            pass
        log("   🎊补偿: 已领取")
    else:
        log("   ⚠️补偿领取未确认: %s（下轮重试）" % message[:80])


def _claim_gift(s, uid, log):
    try:
        current = _benefit_status(s, "/billing/meter/check-gift-claimed")
    except PermissionError:
        log("   🎁新手礼包: 企业版账号不支持")
        return
    except Exception as exc:
        log("   ⚠️礼包状态查询失败: %s" % str(exc)[:80])
        return
    if not current.get("active") or current.get("claimed"):
        return
    credit_num = _as_int(current.get("credit_num"))
    if credit_num <= 0:
        return
    deadline = str(current.get("end_time") or "")
    if _benefit_guard_get("gift", uid, deadline):
        log("   🎁新手礼包: 本期已处理，跳过重复领取（本地防重）")
        return
    try:
        status_code, result = _benefit_claim(s, "/billing/meter/claim-gift")
    except Exception as exc:
        log("   ⚠️新手礼包领取请求失败: %s（下轮重试）" % str(exc)[:80])
        return
    business_code = result.get("code")
    actual_credit = _benefit_actual_credit(result)
    if 200 <= status_code < 300 and _api_code_ok(business_code):
        try:
            _benefit_guard_mark("gift", uid, deadline, "processed", actual_credit)
        except Exception as exc:
            log("   ⚠️礼包本地防重状态保存失败: %s" % str(exc)[:60])
        if actual_credit is not None and _as_int(actual_credit) > 0:
            log("   🎊新手礼包: +%s积分" % actual_credit)
        elif isinstance(result.get("data"), dict) and result["data"].get("already_claimed"):
            log("   🎁新手礼包: 已领取")
        else:
            log("   ℹ️新手礼包本期已处理；本次回执未提供实际到账额")
        return
    message = str(result.get("msg") or "HTTP %s" % status_code)
    if any(marker in message.lower() for marker in ("already", "已领取")):
        try:
            _benefit_guard_mark("gift", uid, deadline, "already_claimed", 0)
        except Exception:
            pass
        log("   🎁新手礼包: 已领取")
    else:
        log("   ⚠️新手礼包领取未确认: %s（下轮重试）" % message[:80])


def t_gift_compensation(s, uid, nick, log):
    """礼包(每号一次) + 活动补偿。"""
    _claim_gift(s, uid, log)
    t_compensation(s, uid, log)


def _makeup_candidates(streak_body, heatmap_body):
    """从服务端日历选出可补日期；已补过的 makeup_dates 不再提交。"""
    import datetime

    def parse_date(value):
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("补签日期格式无效")
        return datetime.date.fromisoformat(value)

    today_value = _dig(heatmap_body, "today")
    if isinstance(today_value, dict):
        today = parse_date(today_value.get("date"))
    else:
        today = parse_date(today_value)
    launch_value = _dig(streak_body, "launch_date")
    launch = parse_date(launch_value) if launch_value else datetime.date(2026, 6, 17)
    start = max(today.replace(day=1), launch, datetime.date(2026, 6, 17))

    streak = _dig(streak_body, "streak")
    if not isinstance(streak, dict):
        raise ValueError("连登状态缺少 streak")
    made_up_raw = streak.get("makeup_dates", [])
    if not isinstance(made_up_raw, list):
        raise ValueError("makeup_dates 格式无效")
    made_up = {parse_date(value) for value in made_up_raw}

    cells = _dig(heatmap_body, "cells")
    if not isinstance(cells, list):
        raise ValueError("活跃日历缺少 cells")
    scores = {}
    for cell in cells:
        if not isinstance(cell, dict):
            raise ValueError("活跃日历记录格式无效")
        day = parse_date(cell.get("date"))
        score = cell.get("score")
        if type(score) not in (int, float) or not math.isfinite(score) or score < 0:
            raise ValueError("活跃日历分数无效")
        if day in scores and scores[day] != score:
            raise ValueError("活跃日历同一日期记录冲突")
        scores[day] = score

    return sorted(
        (day.isoformat() for day, score in scores.items()
         if start <= day < today and score == 0 and day not in made_up),
        reverse=True)


def t_makeup(s, uid, nick, log):
    """补签卡：按服务端日历选断点，每轮默认只补最近一张。"""
    try:
        streak_response = s.get(
            BASE + "/v2/activity/growth/streak", timeout=20, verify=False)
        heatmap_response = s.get(
            BASE + "/v2/activity/growth/heatmap", timeout=20, verify=False)
        streak_body = streak_response.json() or {}
        heatmap_body = heatmap_response.json() or {}
        current_streak = _dig(streak_body, "streak")
        current_days = current_streak.get("days") if isinstance(current_streak, dict) else None

        cards = _dig(streak_body, "makeup_cards")
        if isinstance(cards, dict):
            balance = _as_int(cards.get("balance"))
        elif isinstance(cards, (int, float, str)):
            balance = _as_int(cards)
        else:
            balance = _as_int(_dig(streak_body, "makeup_card_count"))

        candidates = _makeup_candidates(streak_body, heatmap_body)
        if not candidates:
            log("   🩹无漏签，无需补签")
            return current_days
        if balance <= 0:
            log("   🩹发现%s个可补日期，但无补签卡" % len(candidates))
            return current_days

        max_per_run = min(10, max(1, _as_int(
            os.environ.get("WORKBUDDY_MAKEUP_MAX_PER_RUN", "1"), 1)))
        use_count = min(balance, max_per_run, len(candidates))
        repaired = []
        for target_date in candidates[:use_count]:
            response = s.post(
                BASE + "/v2/activity/growth/makeup-cards/use",
                json={"target_date": target_date}, timeout=20, verify=False)
            try:
                payload = response.json() or {}
            except Exception:
                payload = {}
            if (200 <= response.status_code < 300
                    and _api_code_ok(payload.get("code"))):
                repaired.append(target_date)
            else:
                log("   🩹补签%s失败: %s" % (
                    target_date, str(payload.get("msg") or "HTTP %s"
                                      % response.status_code)[:60]))
                break

        if repaired:
            fresh = s.get(
                BASE + "/v2/activity/growth/streak", timeout=20, verify=False).json() or {}
            fresh_streak = _dig(fresh, "streak")
            current_days = (fresh_streak.get("days")
                            if isinstance(fresh_streak, dict) else current_days)
            log("   🩹补签成功: %s（活跃连签%s天）" % (
                "、".join(repaired), current_days if current_days is not None else "待刷新"))
        return current_days
    except Exception as exc:
        log("   🩹补签检查异常: %s" % str(exc)[:60])
        return None


def has_buddy(s):
    """服务端是否已存在 Buddy 实例（旅行 / 其他任务 accept 的真实前置判据）。

    返回 True / False / None（None = 查询失败，状态未知）。
    """
    try:
        v = s.get(BASE + "/v2/activity/growth/buddy/visible", timeout=20, verify=False).json()
        d = v.get("data") or {}
        if "has_buddy" in d:
            return bool(d.get("has_buddy"))
        info = s.get(BASE + "/v2/activity/growth/buddy/info", timeout=20, verify=False).json()
        return bool((info.get("data") or {}).get("buddy"))
    except Exception:
        return None


def ensure_first_buddy(s, uid, nick, log):
    """确保账号有 Buddy 实例 —— 其余任务 accept 的前置条件。

    服务端对无 Buddy 实例的账号会拒绝登记这些任务：
        {"status": "error", "message": "prerequisite not met: first_buddy (no buddy instance)"}
    真实判据是 /buddy/visible 的 has_buddy，而非 first_buddy 任务的 accept_status（任务可
    已 claimed 但实例缺失）。链路：buddy_agreement_view 上报 → POST /buddy/agreement
    → POST /buddy/first。返回 True 表示前置已满足。
    """
    if has_buddy(s) is True:
        return True
    try:
        report(s, uid, nick, [{"eventCode": "buddy_agreement_view", "timestamp": int(time.time() * 1000)}])
        time.sleep(2)
        s.post(BASE + "/v2/activity/growth/buddy/agreement", json={"agree": True},
               timeout=20, verify=False)
        time.sleep(WRITE_GAP)
        r = s.post(BASE + "/v2/activity/growth/buddy/first", json={}, timeout=20, verify=False).json()
        credit = (r.get("data") or {}).get("credit", 0)
        energy = (r.get("data") or {}).get("energy", 0)
        log("   🐱首只Buddy: %s (credit=+%s energy=+%s)" % (
            "领养成功" if r.get("code") == 0 else str(r.get("msg", ""))[:40], credit, energy))
        time.sleep(2)
        return has_buddy(s) is True
    except Exception as e:
        log("   🐱首只Buddy异常: %s" % str(e)[:40])
        return False


def t_first_buddy(s, uid, nick, log, initial_state=None):
    """领取第一只Buddy（在 t_accept_all 之前执行，满足其他任务的前置条件）"""
    st, cur, tgt = (initial_state if initial_state is not None
                    else prog(s, "first_buddy"))
    have = has_buddy(s)
    if st in ("completed", "claimed") and have is not False:
        return  # 已完成：静默
    if have is False and st in ("completed", "claimed"):
        log("   🐱首只Buddy: 任务已 %s，但服务端无 Buddy 实例 → 尝试补建" % st)
    ensure_first_buddy(s, uid, nick, log)




















MP_HEADER = {"X-Client-Platform": "miniprogram",
             "User-Agent": "Mozilla/5.0 (Linux; Android 14; MicroMessenger/8.0.49 WeChat/0.8.0 "
                           "MiniProgramEnv/android; wkbrowser xweb)"}

# ---- 小程序埋点协议（对齐 workbuddy2api-panel internal/upstream/school.go，三账号实测）----



























































# ── App 云端会话收尾 ──
# 「解锁 App 强大能力」的判据是「真跑完一轮 App 云端对话」，跑完会在客户端会话列表
# 里留下一条记录（标题由平台按内容生成，于是成了 "Simple greeting test"）。
# 这里在判据轮询结束后尽力删掉会话；删不掉不影响任务本身（issue #70）。
















# ============ 活动体检报告（只读盘点，不推进度、不领奖、不埋点）============
def collect_activity_audit(s, uid, log=None):
    """只读盘点：成长中心当前下发的任务 + 每日签到状态。

    纯 GET/只读状态查询，不执行任务、不埋点、不领奖。返回结构化 dict 供渲染。
    """
    report = {"growth": [], "checkin": {}, "summary": {},
              # 已下线活动留档：明确告知「不是没查到，是已结束」
              "retired": ["星巴克协作（2026-11-16 结束）", "记者节福利（2026-11-30 结束）"]}

    rows = []
    for headers in (None, MP_HEADER):
        rows.extend(_growth_task_rows(s, headers=headers))
    for t in _merge_growth_task_rows(rows):
        code = _task_code_of(t)
        cur, target = _task_progress_of(t)
        report["growth"].append({
            "code": code, "title": t.get("title") or code,
            "cur": cur, "target": target, "state": _task_state_of(t),
            "manual": code in MANUAL_TASK_CODES,
            "valid_end": str(t.get("valid_end") or "")[:10]})

    try:
        sd = _checkin_status(s)
        if isinstance(sd, dict) and sd:
            report["checkin"] = {
                "active": sd.get("active"),
                "today_checked_in": sd.get("today_checked_in"),
                "streak_days": sd.get("streak_days"),
                "daily_credit": sd.get("daily_credit"),
                "end_time": str(sd.get("end_time") or "")[:10],
            }
    except Exception:
        pass

    report["summary"] = _growth_summary(report["growth"])
    if log:
        ck = report["checkin"].get("today_checked_in")
        log("   🩺 活动体检: 成长任务%d项（自动可做%d · 需人工%d · 待领%d）· 今日签到%s" % (
            report["summary"]["growth_total"], report["summary"]["auto_able"],
            report["summary"]["manual"], report["summary"]["want_claim"],
            "✅已签" if ck else ("未签" if ck is False else "?")))
    return report


def build_activity_audit_text(report, note=""):
    """把 collect_activity_audit 的结果渲染成详细中文通知段落。

    note 参数保留只为兼容旧调用；公开日志/摘要不输出手机号。
    """
    if not report:
        return []
    lines = []
    grows = _notification_growth_tasks(report)
    sm = _growth_summary(grows)
    lines.append("🩺 活动体检")
    lines.append("   成长中心下发 %d 项 ｜ 自动可做 %d ｜ 需人工 %d ｜ 待领奖 %d" % (
        sm.get("growth_total", 0), sm.get("auto_able", 0),
        sm.get("manual", 0), sm.get("want_claim", 0)))

    ck = report.get("checkin") or {}
    if ck:
        if ck.get("active") is False:
            st = "已结束"
        elif ck.get("today_checked_in"):
            st = "✅今日已签"
        elif ck.get("today_checked_in") is False:
            st = "⏳今日未签"
        else:
            st = "?"
        extra = []
        if ck.get("streak_days") is not None:
            extra.append("连签%s天" % ck["streak_days"])
        if ck.get("daily_credit") is not None:
            extra.append("日签%s积分" % ck["daily_credit"])
        if ck.get("end_time"):
            extra.append("活动截止%s" % ck["end_time"])
        lines.append("   每日签到：%s%s" % (
            st, ("（" + "，".join(extra) + "）") if extra else ""))

    lines.append("   ── 成长中心任务 ──")
    if not grows:
        lines.append("      （当前无任务下发）")
    for g in grows:
        mark = {"已领奖": "✅", "已达标待领": "🎁", "进行中": "⏳",
                "未接受": "⬜", "未解锁": "🔒"}.get(g["state"], "·")
        tag = " · 需人工" if g.get("manual") else ""
        ve = " · 截止%s" % g["valid_end"] if g.get("valid_end") else ""
        lines.append("      %s %s %s/%s %s%s%s" % (
            mark, g["title"], g["cur"], g["target"], g["state"], tag, ve))
    retired = report.get("retired") or []
    if retired:
        lines.append("   ⏹️ 已过期/下线（不再检查）：%s" % "、".join(retired))
    return lines


def _mp_claim(s, code, log):
    """小程序口径领奖（缺头会 400）。"""
    try:
        r = s.post(BASE + "/activity/growth/tasks/%s/claim" % code, json={},
                   timeout=20, verify=False, headers=MP_HEADER)
        payload = r.json() or {}
        ok, data, message = _claim_response_ok(r, payload)
        http_ok = (200 <= r.status_code < 300
                   and _api_code_ok(payload.get("code")))
        receipts = getattr(s, "_workbuddy_claim_receipts", None)
        if not isinstance(receipts, dict):
            receipts = {}
            setattr(s, "_workbuddy_claim_receipts", receipts)
        unconfirmed = getattr(s, "_workbuddy_unconfirmed_claims", None)
        if not isinstance(unconfirmed, set):
            unconfirmed = set()
            setattr(s, "_workbuddy_unconfirmed_claims", unconfirmed)
        if data.get("already_claimed") or any(
                marker in message for marker in ("already", "已领取", "已领过")):
            receipts[code] = {"already_claimed": True}
            unconfirmed.discard(code)
            log("   🎁领奖[%s]: 已领过" % code)
            return True
        if ok:
            receipts[code] = dict(data)
            unconfirmed.discard(code)
            credit = data.get("credit", data.get("reward_credit"))
            energy = data.get("energy", data.get("reward_energy"))
            if credit is None and energy is None:
                log("   🎁领奖[%s]: 回执确认已领取" % code)
            else:
                log("   🎁领奖[%s]: +%s积分+%s能量" % (
                    code, credit, energy))
            return True
        if http_ok:
            time.sleep(1)
            task = _claim_readback(s, code, headers=MP_HEADER)
            if task is not None:
                receipts[code] = {"readback_claimed": True}
                unconfirmed.discard(code)
                log("   🎁领奖[%s]: 回读确认已领取（回执未提供到账额）" % code)
                return True
            unconfirmed.add(code)
            log("   🎁领奖[%s]: 回执未确认到账，本轮不再重复空 claim" % code)
            return False
        log("   🎁领奖[%s]: 失败 HTTP %s %s" % (
            code, r.status_code, message[:60]))
        return False
    except Exception as e:
        log("   🎁领奖[%s]: 失败 %s" % (code, str(e)[:50]))
        return False


































def t_unknown_tasks(s, uid, nick, log, snapshot=None):
    """任务列表体检：动态发现尚未覆盖的新任务。

    桌面 /v2、小程序 /v2、等级族无 /v2 三源并不互为超集，合并后按 code 去重；
    单侧失败不阻断另一侧或后续补领。这里的 snapshot 只用于发现阶段复用已读任务，
    不参与最终有效期提醒或完成度汇报。
    """
    known = set(TASK_NAME_CN) | set(globals().get("_BUDDY_APP_DYNAMIC_CODES", set()))
    rows_by_code = {}
    errors = []
    if snapshot is not None:
        rows_by_code = dict(snapshot.get("rows") or {})
        errors = list(snapshot.get("errors") or [])
    else:
        sources = (
            (None, "桌面", "/v2/activity/growth/tasks"),
            (MP_HEADER, "小程序", "/v2/activity/growth/tasks"),
            (None, "等级", "/activity/growth/tasks"),
        )
        for headers, label, path in sources:
            try:
                r = s.get(BASE + path, timeout=25, verify=False,
                          headers=headers).json()
                batch = (r.get("data") or {}).get("tasks") or []
            except Exception as e:
                errors.append("%s: %s" % (label, str(e)[:50]))
                continue
            for t in batch:
                if not isinstance(t, dict):
                    continue
                code = str(t.get("task_code") or t.get("code") or "").strip()
                if code and code not in rows_by_code:
                    item = dict(t)
                    item["_source"] = label
                    rows_by_code[code] = item
    if errors:
        log("   ⚠️任务发现部分口径失败: %s" % "；".join(errors))
    rows = list(rows_by_code.values())
    if not rows:
        log("   ⚠️任务发现未取得任何任务行")
        return
    level_items = []
    for t in rows:
        if not isinstance(t, dict):
            continue
        code = t.get("task_code") or t.get("code") or ""
        st = t.get("accept_status") or t.get("status") or ""
        if code in known or str(code).startswith("expert_use_") or st in ("claimed", "completed"):
            continue
        title = str(t.get("title") or t.get("task_title") or t.get("task_name") or "")
        desc = str(t.get("task_desc") or t.get("description") or "")[:50]
        if code in LEVEL_TASK_CODES:
            # 等级任务是客户端侧行为，脚本只读：合并成一行，不逐条刷屏
            level_items.append("%s=%s" % (title or code, st or "?"))
            continue
        elif "subscribe" in code.lower() or "公众号" in (title + desc):
            log("   ⚠️新任务需手动: %s %s (%s) — 需微信扫码关注公众号" % (code, title, desc))
        elif "donat" in code.lower() or "捐款" in desc or "公益" in title:
            log("   ⚠️新任务需手动: %s %s (%s) — 涉及真实捐款" % (code, title, desc))
        else:
            log("   ⚠️未覆盖新任务: %s %s (%s) — 请反馈更新脚本" % (code, title, desc))
    if level_items:
        log("   ℹ️ 等级任务 %d 项（客户端侧，脚本只读）：%s"
            % (len(level_items), " · ".join(level_items)))


def claim_ready_tasks(s, log):
    """领取所有进度已达标但尚未入账的任务。

    以 progress.current >= progress.target 为准，不依赖可能延迟或回滚的
    accept_status。桌面与小程序任务分开扫描，按 task_code 去重；同一任务
    两边都可领时优先小程序口径。
    """
    merged = {}
    done_codes = set()
    receipts = getattr(s, "_workbuddy_claim_receipts", None)
    if not isinstance(receipts, dict):
        receipts = {}
        setattr(s, "_workbuddy_claim_receipts", receipts)
    unconfirmed = getattr(s, "_workbuddy_unconfirmed_claims", None)
    if not isinstance(unconfirmed, set):
        unconfirmed = set()
        setattr(s, "_workbuddy_unconfirmed_claims", unconfirmed)

    class ReceiptResponse:
        status_code = 200

    def receipt_confirmed(code):
        receipt = receipts.get(code)
        if not isinstance(receipt, dict):
            return False
        if receipt.get("readback_claimed"):
            return True
        ok, _, _ = _claim_response_ok(
            ReceiptResponse(), {"code": 0, "data": receipt})
        return ok

    confirmed_codes = {
        code for code in receipts if receipt_confirmed(code)
    }

    def claimable(task):
        if task.get("locked"):
            return False
        status = str(task.get("accept_status") or task.get("status") or "").strip().lower()
        claimed_value = task.get("claimed")
        if claimed_value is True or str(claimed_value).lower() == "true":
            return False
        if status not in ("accepted", "completed"):
            return False
        if status == "completed":
            return True
        progress = task.get("progress") or {}
        current = _as_int(progress.get("current"))
        target = _as_int(progress.get("target"))
        if target > 0 and current >= target:
            return True
        return False

    def collect(headers=None, mp=False):
        try:
            response = s.get(BASE + "/v2/activity/growth/tasks", timeout=25,
                             verify=False, headers=headers)
            payload = response.json() or {}
            rows = (payload.get("data") or {}).get("tasks", [])
        except Exception as exc:
            log("   ⚠️领奖扫描失败(%s): %s" % ("小程序" if mp else "桌面", str(exc)[:50]))
            return
        for task in rows:
            if not isinstance(task, dict):
                continue
            code = str(task.get("task_code") or task.get("code") or "").strip()
            if not code:
                continue
            status = str(
                task.get("accept_status") or task.get("status") or "").strip().lower()
            claimed_value = task.get("claimed")
            if (status == "claimed" or claimed_value is True
                    or str(claimed_value).strip().lower() == "true"):
                done_codes.add(code)
                unconfirmed.discard(code)
                continue
            can_claim = claimable(task)
            old = merged.get(code)
            if old is None:
                merged[code] = {"task": task, "mp": mp, "desktop": not mp,
                                "claimable": can_claim}
            elif can_claim and not old["claimable"]:
                merged[code] = {"task": task, "mp": mp,
                                "desktop": old.get("desktop", False),
                                "claimable": True}
            elif can_claim and old["claimable"] and mp and not old["mp"]:
                merged[code] = {"task": task, "mp": True,
                                "desktop": old.get("desktop", False),
                                "claimable": True}

    collect()
    collect(MP_HEADER, mp=True)
    claimed = 0
    for code, item in merged.items():
        if code in done_codes or not item["claimable"]:
            continue
        if code in confirmed_codes:
            log("   🎁领奖[%s]: 已有确认回执，跳过重复 POST" % code)
            continue
        if code in unconfirmed:
            log("   🎁领奖[%s]: 本轮已尝试但未确认到账，跳过重复空 claim" % code)
            continue
        # 专家任务默认走桌面 claim；只有「桌面列表根本没有、只在 MP 列表出现」
        # 的账号才改用 MP claim。两个列表都有时仍按桌面口径，保持既有行为。
        use_mp = bool(item["mp"])
        try:
            if use_mp:
                _mp_claim(s, code, log)
            else:
                claim(s, code, log)
        except Exception as exc:
            log("   ⚠️领奖[%s]异常: %s" % (code, str(exc)[:60]))
        receipt = receipts.get(code)
        confirmed = receipt_confirmed(code)
        if not confirmed and receipt is None:
            task = _claim_readback(
                s, code, headers=MP_HEADER if use_mp else None)
            if task is not None:
                receipts[code] = {"readback_claimed": True}
                confirmed = True
        if confirmed:
            unconfirmed.discard(code)
            confirmed_codes.add(code)
            claimed += 1
        else:
            unconfirmed.add(code)
            log("   🎁领奖[%s]: 未确认到账，本轮不计完成且不再重复空 claim" % code)
        time.sleep(1)
    if claimed == 0:
        log("   无达标未领奖励")
    else:
        log("   🎁 达标补领完成: %d 项" % claimed)


def _summarize_task_completion(rows, receipts=None):
    """终态计分只认明确 claimed 或本轮已确认 receipt 的任务。"""
    receipts = receipts if isinstance(receipts, dict) else {}

    done = 0
    rest = []
    for task in rows:
        if not isinstance(task, dict):
            continue
        code = str(task.get("task_code") or task.get("code") or "").strip()
        if not code:
            continue
        if (_task_is_done(task)
                or _claim_receipt_is_confirmed(receipts.get(code))):
            done += 1
        else:
            rest.append(code)
    return done, rest


def _log_task_expiry_reminders(rows, log, receipts=None, today=None):
    """对终态任务行打印 7 天内到期提醒，并返回本次提醒项。

    只消费终态 `st_all`：claimed/claimed=true/本轮回执确认都算已结算；
    completed 但仍未领奖仍需提醒。locked 无从操作，活动域任务走独立契约，
    都不混入成长任务的到期提醒。
    """
    import datetime as _dt

    receipts = receipts if isinstance(receipts, dict) else {}
    today = today or beijing_today()
    grouped = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        code = _task_code_of(row)
        if not code:
            continue
        grouped.setdefault(code, []).append(row)

    soon = []
    for code, task_rows in grouped.items():
        if any(_task_is_done(row) for row in task_rows):
            continue
        if _claim_receipt_is_confirmed(receipts.get(code)):
            continue
        active_rows = [row for row in task_rows if not row.get("locked")]
        if not active_rows:
            continue
        valid_ends = []
        for row in active_rows:
            value = str(row.get("valid_end") or "")[:10]
            try:
                valid_ends.append((_dt.date(*[int(x) for x in value.split("-")]), value))
            except (TypeError, ValueError):
                continue
        if not valid_ends:
            continue
        expiry, value = min(valid_ends, key=lambda item: item[0])
        left = (expiry - today).days
        if left < 0:
            soon.append((code, value, "已过期"))
        elif left <= 7:
            soon.append((code, value, "%d 天后到期" % left))

    if soon:
        log("   ⏰ 任务有效期提醒（未完成/未领奖）:")
        for code, value, when in soon[:6]:
            log("      · %s %s（%s）" % (code, value, when))
    return soon


# ---------- 稳定指纹 & 事件构建（从 task_runner.py 移植） ----------
def derive_id(uid, salt):
    """由 uid 稳定派生 36 位 hex 设备标识（sha256[:18]，对齐上游 deriveID，幂等）。"""
    return hashlib.sha256(("%s:%s" % (salt, uid)).encode()).hexdigest()[:36]


def desktop_fingerprint(uid, nick):
    """公共桌面指纹（注入每个桌面事件，覆盖同名业务键）。"""
    now = int(time.time() * 1000)
    return {
        "timezone": "Asia/Shanghai", "reportDelay": 2000,
        "userId": uid, "username": nick, "userNickname": nick,
        "product": "SaaS", "releaseDate": DESKTOP_RELEASE_CN,
        "commit": DESKTOP_COMMIT_CN, "qimei36": derive_id(uid, "qimei"),
        "ideName": "WorkBuddy", "ideType": "WorkBuddy",
        "ideVersion": DESKTOP_VERSION_CN,
        "machineId": derive_id(uid, "machine"), "sessionId": derive_id(uid, "session"),
        "extName": "workbuddy-desktop", "extVersion": DESKTOP_VERSION_CN,
        "os": "win32", "arch": "x64", "osVersion": "10.0.28000",
        "cpuModel": "11th Gen Intel(R) Core(TM) i5-11320H @ 3.20GHz",
        "cpuCores": 8, "memorySize": 16,
        "timestamp": now, "presentAt": now,
    }




def beijing_now():
    """北京时间（UTC+8）。不依赖系统 TZ：Actions runner 是 UTC，直接用会算错日期。"""
    import datetime as _dt
    return _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=8)))


def beijing_today():
    """北京日期（date 对象）。补签等日期逻辑必须用它，不能用 date.today()。"""
    return beijing_now().date()




def desktop_buddy5_sequence(uid, nick, buddy_id, buddy_name):
    """五连「进入 Buddy 应用」事件（点亮 Buddy_App/_QQ）。"""
    ev = []
    def mk(code, extra):
        e = {"eventCode": code, "mode": "LOCAL",
             "buddyId": buddy_id, "buddyName": buddy_name}
        e.update(extra)
        ev.append(e)
    mk("buddyapp_discover_click", {})
    mk("buddyapp_show", {"elementId": buddy_id, "elementName": buddy_name, "position": 2})
    mk("buddyapp_enter_click",
       {"elementId": buddy_id, "elementName": buddy_name, "position": 2,
        "isFirstPage": True})
    mk("buddyapp_auth_confirm_click", {"elementId": buddy_id, "elementName": buddy_name})
    mk("buddyapp_bindaccount_skip_click", {"elementId": buddy_id, "elementName": buddy_name})
    return ev


DESKTOP_UA = WORKBUDDY_UA_CN
DESKTOP_BASE = "https://copilot.tencent.com"


def report_desktop_events(s, uid, nick, events):
    """桌面指纹上报：copilot.tencent.com/v2/report，**裸数组** + 桌面头族。

    对齐上游 ReportDesktopEvent：desktopBase=chatBase(copilot 域)、body 为裸数组、
    头含 X-Domain/X-Product/X-Request-ID/X-User-Id + 桌面 UA。
    """
    fp = desktop_fingerprint(uid, nick)
    arr = []
    for e in events:
        m = dict(fp)          # 先铺指纹
        m.update(e)           # 业务字段优先（可覆盖同名设备键）
        arr.append(m)
    hdr = {"Authorization": s.headers.get("Authorization", ""),
           "Accept": "application/json, text/plain, */*",
           "Content-Type": "application/json;charset=UTF-8",
           "User-Agent": DESKTOP_UA,
           "X-Domain": "copilot.tencent.com", "X-Product": "SaaS",
           "X-Request-ID": _new_message_id()}
    if uid:
        hdr["X-User-Id"] = uid
    s2 = requests.Session(); s2.trust_env = False
    try:
        r = s2.post(DESKTOP_BASE + "/v2/report", json=arr, headers=hdr,
                    timeout=20, verify=False)
        return r.status_code
    except Exception:
        return 0




def _accept_with_verify(s, code, log):
    """accept 并验证登记生效（以回读 accept_status 为准）。

    ⚠️ 两个历史坑（线上日志实证）：
      1) 上游对**已登记**的任务返回 `status="already_accepted"`，这不是失败；
         旧实现只认 `status == "accepted"`，导致 14 项全部接受成功却被判成
         「未落账」，随后整轮任务（skill_share / expert_use_* 等）被跳过。
      2) accept 的落账是异步的：接口立刻回 accepted，任务列表要过几秒才翻状态。
         所以每轮 post 之后读两次（间隔 1.5s），任一次读到 settled 就算成功。
    """
    settled = ("accepted", "completed", "claimed")
    last_result = "无回执"
    for attempt in (1, 2):
        try:
            r = s.post(BASE + "/v2/activity/growth/tasks/accept",
                       json={"task_codes": [code]}, timeout=20, verify=False)
            try:
                d = r.json()
            except Exception as exc:
                last_result = "响应解析异常(%s)" % type(exc).__name__
                if attempt < 2:
                    time.sleep(WRITE_GAP)
                continue
            d = d if isinstance(d, dict) else {}
            results = (d.get("data") or {}).get("results") or []
            status = (results[0].get("status") or "") if results else (d.get("msg") or "")
            ast = prog(s, code)[0]
            if r.status_code == 200 and ast not in settled:
                time.sleep(ACCEPT_SETTLE_GAP)
                ast = prog(s, code)[0]
            if r.status_code == 200 and ast in settled:
                return True
            last_result = "accept %s 回读=%s" % (status or "无返回", ast)
        except Exception as exc:
            last_result = "%s: %s" % (type(exc).__name__, str(exc)[:60])
        if attempt < 2:
            time.sleep(WRITE_GAP)
    log("      ✗ %s: %s" % (code, last_result))
    return False


# ---------- 单账号全流程 ----------
def is_enterprise_denial(status_code, payload):
    """企业版账号「无个人成长体系」判定（上游 2026-10-07 A/B 实测口径，panel 仓库同款）。

    企业号：GET /activity/growth/* 与 /v2/activity/growth/tasks 一律 403
    「growth system is only available for personal users」；签到 / claim-gift /
    claim-compensation 走 400 code 10001「企业账号不支持该操作」。
    命中即按企业版处理：跳过签到与全部成长/互动任务，不再误报「凭据失效」。
    """
    if isinstance(payload, dict):
        try:
            blob = json.dumps(payload, ensure_ascii=False).lower()
        except Exception:
            blob = str(payload).lower()
    else:
        blob = str(payload or "").lower()
    if status_code == 403:
        return (("growth system" in blob) or ("personal user" in blob)
                or ("成长" in blob and "个人" in blob))
    code = payload.get("code") if isinstance(payload, dict) else None
    if status_code in (400, None) and code == 10001:
        return ("企业" in blob) or ("enterprise" in blob)
    return False


def run_account(idx, acc):
    msgs = []
    tag = "账号%d" % idx
    def log(m):
        ts = time.strftime("%H:%M:%S")
        line = "[%s][%s] %s" % (ts, tag, m)
        print(line, flush=True)
        msgs.append(line)
        log.n = getattr(log, "n", 0) + 1
    log.n = 0

    summary = {"idx": idx, "note": acc.get("note", ""), "credits": "", "usage": "", "growth": "",
               "done": 0, "total": 0, "rest": [], "level": "?", "energy": "?",
               "source_counts": {}, "activity_audit": None}
    tok = acc.get("access_token", "")
    if not tok:
        log("")
        log("╭─ 👤 账号%d" % idx)
        log("  ❌ AT 为空（续期失败或凭据缺失），跳过此账号")
        return msgs, {"idx": idx, "note": acc.get("note", ""), "done": 0, "total": 0,
                      "rest": ["凭据缺失"], "level": "?", "energy": "?"}
    uid = uid_of(tok)
    nick = nickname_of(tok)
    s = new_api(tok)

    log("")
    log("╭─ 👤 账号%d" % idx)
    # 先探成长域：企业版账号在这里就能识别（无个人成长体系），
    # 避免把上游 403 误报成「凭据失效」、也避免对注定被拒的端点空发请求。
    for probe_attempt in (1, 2):
        rp = s.get(BASE + "/v2/activity/growth/profile", timeout=25, verify=False)
        pj = _json_or_empty(rp)
        if probe_attempt == 1 and rp.status_code == 401:
            if _refresh_account_once(acc, log):
                tok = acc.get("access_token", "")
                uid = uid_of(tok)
                nick = nickname_of(tok)
                s = new_api(tok)
                continue
        break
    if is_unapproved_channel(rp.status_code, pj or rp.text):
        log("  🚫 WorkBuddy 渠道指纹拦截（HTTP %s / 11-128）：本轮停止，不刷新、不重试" % rp.status_code)
        log("     请检查 system 提示词与脱敏规则；这不等于 Token 过期或账号受限")
        summary["channel_rejected"] = True
        summary["rest"] = ["渠道拦截（11-128）"]
        return msgs, summary
    if is_account_restricted(rp.status_code, pj or rp.text):
        log("  🚫 WorkBuddy 账号受限（HTTP %s / 11140）：本轮停止，不刷新、不重试" % rp.status_code)
        log("     这不等同于 Token 过期；请先在官方客户端确认账号状态")
        summary["restricted"] = True
        summary["rest"] = ["账号受限（11140）"]
        return msgs, summary
    if rp.status_code in (401, 403) or not pj:
        if is_enterprise_denial(rp.status_code, pj):
            log("  🏢 企业版账号：无个人成长体系（上游对签到/成长端点一律拒绝，实测口径）")
            log("     已跳过签到与全部成长/互动任务；积分额度请在企业后台或企业接口查询")
            summary["enterprise"] = True
            summary["rest"] = ["企业版账号（无个人成长体系）"]
            return msgs, summary
        log("  ❌ 凭据失效（HTTP %s）：AT/RT 已过期或被轮换 —— 请重新登录桌面端，或用 workbuddy_login.py" % rp.status_code)
        log("     重新获取一行「手机号:AT:RT」后更新变量，本账号本次跳过（不影响其他账号）")
        return msgs, {"idx": idx, "note": acc.get("note", ""), "done": 0, "total": 0,
                      "rest": ["凭据失效"], "level": "?", "energy": "?"}
    # 查询
    credit_meta = {}
    credits, paid = queryCredits(s, credit_meta)
    usage = queryUsage(s)
    prof = pj.get("data", {}) or {}
    energy = (_json_or_empty(s.get(BASE + "/v2/activity/growth/energy", timeout=25,
                                            verify=False)).get("data") or {}).get("balance")
    streak = ((_json_or_empty(s.get(BASE + "/v2/activity/growth/streak", timeout=25,
                                             verify=False)).get("data") or {}).get("streak") or {})
    summary["credits"] = credits
    summary["credits_before"] = credit_meta.get("total_remain")
    summary["credits_expiry"] = credit_meta.get("expiry_line")
    summary["usage"] = usage
    summary["streak"] = streak.get("days", "?")
    _ck = _checkin_status(s)          # 签到活动口径（与活跃连签分开显示，issue #21）
    summary["checkin_streak"] = _ck.get("streak_days", "?")
    log("💰 积分: %s" % credits)
    log("📊 用量: %s" % usage)
    try:
        hm = s.get(BASE + "/v2/activity/growth/heatmap", timeout=20, verify=False).json()
        cells = hm.get("data", {}).get("cells", [])
        signed = sum(1 for c in cells if isinstance(c, dict) and c.get("score", 0) > 0)
    except Exception:
        signed = "?"
    log("🌱 成长: 等级%s 签到连签%s天 活跃连签%s天 能量%s 累签%s天"
        % (prof.get("level", "?"), summary["checkin_streak"], streak.get("days", "?"), energy, signed))
    if QUERY_ONLY:
        return msgs, {"idx": idx, "note": acc.get("note", ""), "done": 0, "total": 0, "rest": [], "level": "?", "energy": "?"}
    # 阶段 0：一次构建 have/done/ready/locked 快照，后续逐项调度用它决定是否启动；
    # 动作内部的写后状态回读和最终补领仍走实时接口。
    log("  📋 ── 任务阶段快照 ──")
    task_snapshot = _build_task_snapshot(s, log)
    task_done_codes = set(task_snapshot.get("done") or set())
    desktop_snapshot_ok = bool(
        (task_snapshot.get("sources") or {}).get("desktop", {}).get("ok"))
    desktop_rows = ((task_snapshot.get("sources") or {}).get("desktop", {}).get("rows") or [])
    # —— 活动体检（只读盘点：成长中心任务 / 每日签到）——
    if ACTIVITY_AUDIT:
        try:
            summary["activity_audit"] = collect_activity_audit(s, uid, log)
        except Exception as _ae:
            log("   ⚠️ 活动体检失败: %s" % str(_ae)[:100])
    if AUDIT_ONLY:
        # 只体检不执行任何任务/埋点；补一份积分与等级让报告更完整
        try:
            _q = {}
            queryCredits(s, _q)
            summary["credits"] = _clean_num(_q.get("total_remain", ""))
            summary["credits_before"] = _q.get("total_remain")
            _p = (_json_or_empty(s.get(BASE + "/v2/activity/growth/profile",
                                        timeout=25, verify=False)).get("data") or {})
            summary["level"] = _p.get("level", "?")
            summary["energy"] = energy
            summary["checked_in"] = True
            # 体检模式不执行任务：完成度直接取自体检结果，避免报告出现「0/0 全部完成」
            _audit = summary.get("activity_audit") or {}
            _grows = _audit.get("growth") or []
            summary["done"] = sum(1 for g in _grows if g.get("state") == "已领奖")
            summary["total"] = len(_grows)
            summary["rest"] = [g.get("code") for g in _grows
                               if g.get("state") != "已领奖" and g.get("code")]
        except Exception:
            pass
        return msgs, summary

    # 任务
    log("  ☁️ ── 云端任务 ──")
    if TASK_ONLY or TASK_SKIP:
        log("   ⚙️ 任务过滤生效：%s%s" % (
            ("仅执行 " + ",".join(sorted(TASK_ONLY))) if TASK_ONLY else "",
            (("；跳过 " + ",".join(sorted(TASK_SKIP))) if TASK_SKIP else "")))

    task_stats = {"quiet": 0, "reasons": []}

    def _run(label, codes, fn):
        return _run_cloud_task(label, codes, fn, log, snapshot=task_snapshot,
                               quiet_stats=task_stats)

    # 前置：无 Buddy 实例时，其余任务 accept 会被服务端拒绝（prerequisite not met: first_buddy）
    first_row = _task_snapshot_row(task_snapshot, "first_buddy")
    first_reason = _task_snapshot_skip_reason(task_snapshot, "first_buddy")
    if first_reason and not _skip_reason_is_quiet(first_reason):
        log("   🐱首只Buddy: 快照状态「%s」，仍回读实例前置" % first_reason)
    t_first_buddy(
        s, uid, nick, log,
        initial_state=(_task_snapshot_prog(task_snapshot, "first_buddy")
                       if first_row is not None else (None, None, None)))
    accept_rows = desktop_rows if desktop_snapshot_ok else None
    t_accept_all(
        s, uid, nick, log, rows=accept_rows,
        done_codes=task_done_codes)
    _checkin_state = {}
    _run("每日签到", ["checkin"], lambda: t_sign(s, uid, nick, log, _checkin_state))
    _run("发现应用/企鹅教师助手", _buddy_app_codes(snapshot=task_snapshot),
         lambda: t_buddy_apps(s, uid, nick, log))
    # 盲盒/旅行/抽奖都消耗能量；先把已达标任务的奖励结算掉，
    # 否则今天任务发的能量要等到下一轮才可见（盲盒会误报能量不足）。
    claim_ready_tasks(s, log)
    _run("徽章", ["badges"], lambda: t_badges(s, uid, nick, log))
    summary["buddy"] = _run(
        "Buddy 信息", ["buddy_info"], lambda: t_buddy_info(s, uid, nick, log)) or {}
    if want("travel") or want("blindbox"):
        try:
            summary["travel_state"] = t_travel_blindbox_cycle(
                s, uid, nick, log,
                do_travel=want("travel"), do_blindbox=want("blindbox")) or {}
        except Exception as e:
            log("   ⚠️旅行/盲盒异常: %s" % str(e)[:80])
        if REPORT_GAP > 0:
            time.sleep(REPORT_GAP)
    else:
        log("   ⏭️ 旅行/盲盒: 按配置跳过")
    streak_days_for_redeem = streak.get("days")
    makeup_days = _run("补签", ["makeup"], lambda: t_makeup(s, uid, nick, log))
    if makeup_days is not None:
        streak_days_for_redeem = makeup_days
    _run("连登兑换", ["redeem"],
         lambda: t_redeem(s, uid, nick, log, streak_days_for_redeem))
    _run("抽奖", ["lottery"], lambda: t_lottery(s, uid, nick, log))
    _run("礼包/补偿", ["gift"], lambda: t_gift_compensation(s, uid, nick, log))
    try:
        t_unknown_tasks(s, uid, nick, log, snapshot=task_snapshot)
    except Exception as e:
        log("   ⚠️任务发现异常: %s" % str(e)[:80])
    # 自动识别账号任务：只留这个账号真正要做的事，其余静默跳过并汇总一行
    if task_stats.get("quiet") and isinstance(task_snapshot, dict):
        # 只统计成长任务（桌面 / 小程序两源）；等级任务是客户端侧只读，不算「待做」
        _have = set()
        for _src_key in ("desktop", "mp"):
            for _row in (((task_snapshot.get("sources") or {}).get(_src_key) or {})
                         .get("rows") or []):
                _code = _task_code_of(_row)
                if _code:
                    _have.add(_code)
        _act = sorted((task_snapshot.get("actionable") or set()) & _have)
        _rdy = sorted((task_snapshot.get("ready") or set()) & _have)
        _act_known = [c for c in _act if _is_growth_task_code(c)]
        _act_manual = [c for c in _act if c not in _act_known]
        _names = "、".join(TASK_NAME_CN.get(c, c) for c in _act_known[:6])
        if len(_act_known) > 6:
            _names += " 等 %d 项" % len(_act_known)
        _manual_txt = ""
        if _act_manual:
            _manual_txt = " · 需手动 %d：%s" % (
                len(_act_manual), "、".join(TASK_NAME_CN.get(c, c) for c in _act_manual[:4]))
        log("   📋 任务自动识别：本账号下发 %d 项（待做 %d%s · 待领奖 %d%s）· 静默跳过 %d 组（未下发/已领奖/未到时间）"
            % (len(_have), len(_act_known),
               ("：" + _names) if _names else "", len(_rdy), _manual_txt,
               task_stats["quiet"]))
    # 领奖：按进度补领，不依赖 accept_status 的瞬时状态
    log("  🎁 ── 领奖 ──")
    claim_ready_tasks(s, log)
    # issue #44：推送里给出本轮操作前/后的积分与差值
    credit_after = {}
    queryCredits(s, credit_after)
    summary["credits_after"] = credit_after.get("total_remain")
    before = summary.get("credits_before")
    after = summary.get("credits_after")
    if isinstance(before, (int, float)) and isinstance(after, (int, float)):
        summary["credits_delta"] = float(after) - float(before)
    # 终态
    st_all = (_json_or_empty(s.get(BASE + "/v2/activity/growth/tasks", timeout=25,
                                      verify=False)).get("data") or {}).get("tasks", [])
    claim_receipts = getattr(s, "_workbuddy_claim_receipts", {})
    _log_task_expiry_reminders(st_all, log, receipts=claim_receipts)
    done, rest = _summarize_task_completion(
        st_all, claim_receipts)
    prof2 = (_json_or_empty(s.get(BASE + "/v2/activity/growth/profile", timeout=25,
                                       verify=False)).get("data") or {})
    source_counts = {
        key: len((source or {}).get("rows") or [])
        for key, source in (task_snapshot.get("sources") or {}).items()
    }
    source_labels = (("desktop", "桌面"), ("mp", "小程序"), ("level", "等级"))
    source_text = " / ".join(
        "%s%d" % (label, source_counts[key])
        for key, label in source_labels if key in source_counts
    )
    summary.update({"done": done, "total": len(st_all), "rest": rest,
                    "source_counts": source_counts,
                    "level": prof2.get("level", "?"), "energy": energy})
    # 本轮操作清单（供通知展示「做了什么 / 跳过了什么」）
    ops_done, ops_skip = [], []
    for _line in msgs:
        if "▶️ 执行: " in _line:
            _label = _line.split("▶️ 执行: ", 1)[1].strip()
            if _label and _label not in ops_done:
                ops_done.append(_label)
        elif "⏭️ " in _line:
            _skip = _line.split("⏭️ ", 1)[1].strip()
            if _skip and _skip not in ops_skip:
                ops_skip.append(_skip)
    summary["ops_done"] = ops_done
    summary["ops_skip"] = ops_skip
    # 活动体检：用执行后的终态覆盖，通知里反映「现在的真实状态」
    if ACTIVITY_AUDIT:
        try:
            summary["activity_audit"] = collect_activity_audit(s, uid, log=None)
        except Exception:
            pass
    # 签到结论：供 WORKBUDDY_NOTIFY 判断本轮是否「正常」
    summary["checked_in"] = bool(_checkin_state.get("checked_in"))
    log("🏁 账号%d: 成长任务完成%s/%s%s 等级%s 剩余: %s" % (
        idx, done, len(st_all),
        ("（任务行 %s）" % source_text) if source_text else "",
        prof2.get("level", "?"),
        ", ".join(task_cn(code) for code in rest) if rest else "无"))
    return msgs, summary



# ---------- 推送摘要（精简版，避免超长截断） ----------
def _buddy_status_line(sm):
    buddy = sm.get("buddy") or {}
    travel = sm.get("travel_state") or {}
    name = str(buddy.get("name") or "").strip()
    state = str(travel.get("state") or "").strip().lower()
    if travel.get("departed") or state == "traveling":
        travel_text = "旅行中"
    elif state == "idle" and travel.get("daily_limit_reached"):
        travel_text = "今日已派"
    elif state == "idle":
        travel_text = "待派"
    elif state == "no_buddy":
        travel_text = "未领取"
    else:
        travel_text = ""
    if not name and not travel_text:
        return ""
    parts = []
    if name:
        parts.append("🐱 " + name)
    if travel_text:
        parts.append("🐾 " + travel_text)
    return " · ".join(parts)


def build_summary(summaries):
    """每个账号详细中文报告 + 总计统计"""
    summaries.sort(key=lambda x: x.get("idx", 0))
    total_done = total_tasks = 0
    lines = []
    lines.append("📊 各账号运行报告")
    lines.append("")

    for sm in summaries:
        idx = sm.get("idx", 0)
        audit = sm.get("activity_audit") or {}
        display_grows = _notification_growth_tasks(audit)
        if "growth" in audit:
            done, total, rest = _growth_counts(display_grows)
        else:
            done = sm.get("done", 0)
            total = sm.get("total", 0)
            rest = sm.get("rest") or []
        total_done += done
        total_tasks += total
        credits = sm.get("credits", "")
        usage = sm.get("usage", "")
        energy = sm.get("energy", "?")
        level = sm.get("level", "?")
        streak = sm.get("streak", "?")
        source_counts = sm.get("source_counts") or {}
        source_labels = (("desktop", "桌面"), ("mp", "小程序"), ("level", "等级"))
        source_text = " / ".join(
            "%s%d" % (label, source_counts[key])
            for key, label in source_labels if key in source_counts
        )
        # 翻译任务代码为中文
        rest_cn = [task_cn(r) for r in rest]

        lines.append("👤 账号%d" % idx)
        before = sm.get("credits_before")
        after = sm.get("credits_after")
        if isinstance(before, (int, float)) and isinstance(after, (int, float)):
            delta = float(after) - float(before)
            sign = "+" if delta > 0 else ""
            lines.append("   💰 积分: %s → %s（本轮 %s%s）" % (
                _clean_num(before), _clean_num(after), sign, _clean_num(delta)))
        else:
            lines.append("   💰 %s" % (credits if credits else "暂无数据"))
        if sm.get("credits_expiry"):
            lines.append("   " + sm["credits_expiry"])
        lines.append("   📊 %s" % (usage if usage else "暂无数据"))
        lines.append("   🌱 等级%s | 签到连签%s天 | 活跃连签%s天 | 能量%s"
                     % (level, sm.get("checkin_streak", "?"), streak, energy))
        buddy_line = _buddy_status_line(sm)
        if buddy_line:
            lines.append("   " + buddy_line)
        if source_text:
            lines.append("   🧭 任务行: %s" % source_text)
        ops_done = sm.get("ops_done") or []
        ops_skip = sm.get("ops_skip") or []
        if ops_done:
            lines.append("   🔧 本轮执行: %s" % "、".join(ops_done))
        if ops_skip:
            lines.append("   ⏭️ 本轮跳过: %s" % "；".join(ops_skip))
        if str(streak).strip() in ("0", "0.0"):
            lines.append("      ℹ️ 活跃连签=0 属正常：它由成长中心「使用事件（热力墙）」驱动，与积分签到无关")
        if rest_cn:
            lines.append("   ⏳ 成长任务未完成: %s" % "、".join(rest_cn))
        else:
            lines.append("   ✅ 成长任务已全部完成！")
        # 活动体检详细报告（在线/下线/过期、做了什么/没做什么、领奖状态）
        audit_lines = build_activity_audit_text(sm.get("activity_audit"))
        if audit_lines:
            lines.append("")
            lines.extend(audit_lines)
        lines.append("")

    lines.append("📊 ══ 总计 ══")
    lines.append("👥 共%d个账号，成长任务完成 %d/%d 项"
                 % (len(summaries), total_done, total_tasks))

    # 汇总待办分布（中文）
    all_rest = {}
    for sm in summaries:
        for r in (sm.get("rest") or []):
            cn = task_cn(r)
            all_rest[cn] = all_rest.get(cn, 0) + 1
    if all_rest:
        lines.append("")
        for cn, cnt in sorted(all_rest.items(), key=lambda x: -x[1]):
            lines.append("   · %s（%d个账号待完成）" % (cn, cnt))

    lines.append("")
    lines.append("🕐 %s" % time.strftime("%Y-%m-%d %H:%M"))
    return chr(10).join(lines)


_BARK_GROW_MARK = {
    "已领奖": "✅", "已达标待领": "🎁", "进行中": "⏳",
    "未接受": "⬜", "未解锁": "🔒",
}
_BARK_GROW_ORDER = {"已达标待领": 0, "进行中": 1, "未接受": 2, "未解锁": 3, "已领奖": 4}


def _bark_width(text):
    """估算手机通知正文宽度：半角字符=1，中文/全角符号/emoji=2。"""
    w = 0
    for ch in str(text or ""):
        o = ord(ch)
        if o < 0x2E80 or ch in "·—…":
            w += 1
        else:
            w += 2
    return w


def _bark_pack(items, max_width=34, sep=" · "):
    """按宽度把短语打包成多行：只在短语边界换行，避免手机端把词从中间折断。"""
    lines, cur = [], ""
    for item in items:
        item = str(item or "").strip()
        if not item:
            continue
        if not cur:
            cur = item
        elif _bark_width(cur + sep + item) <= max_width:
            cur = cur + sep + item
        else:
            lines.append(cur)
            cur = item
    if cur:
        lines.append(cur)
    return lines


def _bark_short_title(title):
    """成长任务标题压缩成适合通知一行展示的短名。"""
    t = str(title or "").strip()
    for old, new in (
        ("关注「腾讯 WorkBuddy」公众号与视频号", "关注公众号/视频号"),
        ("体验 WorkBuddy「发现应用」", "体验发现应用"),
        ("体验「发现应用」", "体验发现应用"),
        ("领取一只 Buddy", "领取 Buddy"),
        ("领取一只", "领取"),
    ):
        t = t.replace(old, new)
    return t


def _bark_expiry_items(expiry):
    """把 credits_expiry 拆成 [(排序键, 短文本)]，按到期先后排列。"""
    items = []
    for raw in re.split(r"[｜|]", str(expiry or "")):
        raw = re.sub(r"^[⏰\s]+", "", str(raw or "").strip())
        if not raw:
            continue
        batch = re.search(r"(\d+)\s*天内共\s*(\d+)\s*批\s*([\d,.]+)\s*分", raw)
        if batch:
            items.append((10 ** 9, "%s 天内共 %s 批 · %s 分" % (
                batch.group(1), batch.group(2), batch.group(3))))
            continue
        day_m = re.search(r"(\d+)\s*天后", raw)
        if day_m:
            day = int(day_m.group(1))
        elif "今天" in raw:
            day = 0
        else:
            day = 10 ** 9
        date_m = re.search(r"(?<!\d)(\d{1,2})-(\d{1,2})(?!\d)", raw)
        amount_m = re.search(r"([\d,]+(?:\.\d+)?)\s*分", raw)
        tag_m = re.search(r"(月包清零|到期)", raw)
        if date_m and amount_m:
            text = "%s-%s" % (date_m.group(1).zfill(2), date_m.group(2).zfill(2))
            if tag_m:
                text += " " + tag_m.group(1)
            text += " %s 分" % amount_m.group(1)
            if day_m:
                text += "（%s 天后）" % day
            elif "今天" in raw:
                text += "（今天）"
        elif amount_m and day_m:
            text = "%s 分（%s 天后）" % (amount_m.group(1), day)
        else:
            text = raw
        items.append((day, text))
    items.sort(key=lambda x: (x[0], x[1]))
    return items


def build_bark_title(summaries):
    """Bark 通知标题：只给最关键的结论。"""
    if len(summaries) == 1:
        sm = summaries[0]
        if sm.get("checked_in") is True:
            streak = sm.get("checkin_streak")
            return "🌱 WorkBuddy · 已签到%s" % (
                " · 连签 %s 天" % streak if streak not in (None, "", "?") else "")
        if sm.get("checked_in") is False:
            return "⚠️ WorkBuddy · 未确认签到"
    return "🌱 WorkBuddy · 签到报告"


def build_bark_subtitle(summaries):
    """Bark 通知副标题：积分 / 成长任务 / 时间。"""
    if len(summaries) != 1:
        return "%d 个账号 · %s" % (len(summaries), time.strftime("%m-%d %H:%M"))
    sm = summaries[0]
    parts = []
    after = sm.get("credits_after")
    if isinstance(after, (int, float)):
        parts.append("积分 %s" % _clean_num(after))
    if sm.get("total"):
        parts.append("成长 %s/%s" % (sm.get("done", 0) or 0, sm.get("total") or 0))
    parts.append(time.strftime("%m-%d %H:%M"))
    return " · ".join(parts)


def build_bark_summary(summaries):
    """Bark 纯文本报告：分块 + 空行 + 短行，手机一屏内清晰可读。

    版式约定：每行宽度控制在约 23 个汉字以内，只在块内短语边界换行，
    避免 iOS 通知正文自动折行时把「体验」这类词拆开。
    """
    ordered = sorted(summaries, key=lambda x: x.get("idx", 0))
    multi = len(ordered) > 1
    out = []
    total_done = total_tasks = 0

    for account_no, sm in enumerate(ordered):
        idx = sm.get("idx", account_no + 1)
        audit = sm.get("activity_audit") or {}
        grows = _notification_growth_tasks(audit)
        if "growth" in audit:
            done, total, _ = _growth_counts(grows)
        else:
            done = sm.get("done", 0) or 0
            total = sm.get("total", 0) or 0
        total_done += done
        total_tasks += total
        blocks = []
        if multi:
            blocks.append(["━━ 账号 %d ━━" % idx])

        # 块 1：今日状态
        status = []
        streak = sm.get("checkin_streak")
        streak_txt = ("，连签 %s 天" % streak
                      if str(streak) not in ("", "None", "?", "0", "0.0") else "")
        if sm.get("checked_in") is True:
            status.append("✅ 今日已签到%s" % streak_txt)
        elif sm.get("checked_in") is False:
            status.append("⚠️ 今日未确认签到%s" % streak_txt)
        else:
            status.append("ℹ️ 签到状态未知%s" % streak_txt)

        before = sm.get("credits_before")
        after = sm.get("credits_after")
        if isinstance(before, (int, float)) and isinstance(after, (int, float)):
            delta = float(after) - float(before)
            if delta > 0:
                dtext = "（本轮 +%s）" % _clean_num(delta)
            elif delta < 0:
                dtext = "（本轮 -%s）" % _clean_num(abs(delta))
            else:
                dtext = ""
            status.append("💰 积分 %s%s" % (_clean_num(after), dtext))
        else:
            credits = str(sm.get("credits") or "").strip()
            m = re.search(r"剩余积分合计\s*([\d,.]+)", credits)
            if m:
                status.append("💰 积分 %s" % m.group(1))
            elif credits:
                status.append("💰 %s" % credits[:40])
        metrics = []
        if str(sm.get("level", "?")) not in ("", "?", "None"):
            metrics.append("Lv.%s" % sm.get("level"))
        if str(sm.get("energy", "?")) not in ("", "?", "None"):
            metrics.append("能量 %s" % sm.get("energy"))
        streak_active = sm.get("streak")
        if str(streak_active) not in ("", "?", "None", "0", "0.0"):
            metrics.append("活跃连签 %s 天" % streak_active)
        if metrics:
            status.append("🏅 " + " · ".join(metrics))
        buddy_line = _buddy_status_line(sm)
        if buddy_line:
            status.append(buddy_line)
        blocks.append(status)

        # 块 2：成长任务（待办在前，已领奖在后；每项单独一行）
        growth = []
        if grows:
            if total:
                head = "成长任务 %s/%s" % (done, total)
            else:
                gdone = sum(1 for g in grows if g.get("state") == "已领奖")
                head = "成长任务 %s/%s" % (gdone, len(grows))
            growth.append("🎯 " + head)
            grows_sorted = sorted(
                enumerate(grows),
                key=lambda p: (_BARK_GROW_ORDER.get(p[1].get("state"), 5), p[0]))
            for _, g in grows_sorted:
                mark = _BARK_GROW_MARK.get(g.get("state"), "·")
                name = _bark_short_title(g.get("title"))
                if g.get("manual") and g.get("state") != "已领奖":
                    name += "（需人工）"
                growth.append("%s %s" % (mark, name))
        elif total:
            growth.append("🎯 成长任务 %s/%s" % (done, total))
            rest = sm.get("rest") or []
            if rest:
                growth.append("⏳ 待办：" + "、".join(task_cn(c) for c in rest))
        else:
            growth.append("🎯 成长任务：当前无下发")
        blocks.append(growth)

        # 块 3：本轮做了什么 / 跳过了什么
        ops_done = sm.get("ops_done") or []
        ops_skip = sm.get("ops_skip") or []
        if ops_done:
            block = ["🔧 本轮完成 %d 项" % len(ops_done)]
            block.extend(_bark_pack(ops_done))
            blocks.append(block)
        if ops_skip:
            skipped = []
            for item in ops_skip:
                item = re.sub(r"^\s*⏭️\s*", "", str(item)).strip()
                item = item.replace(": 快照跳过（已领奖）", "（已领奖）")
                item = re.sub(r"^([^:：]+)\s*[:：]\s*(.+)$", r"\1（\2）", item)
                if item:
                    skipped.append(item)
            if skipped:
                blocks.append(["⏭ 本轮跳过 %d 项" % len(skipped)]
                              + ["· " + x for x in skipped])

        # 块 4：积分到期（每批单独一行，按临近程度排序）
        exp_items = _bark_expiry_items(sm.get("credits_expiry"))
        if exp_items:
            block = ["⏰ 积分到期"]
            for _, text in exp_items[:4]:
                block.append("· " + text)
            if len(exp_items) > 4:
                block.append("· 另有 %d 批" % (len(exp_items) - 4))
            blocks.append(block)

        # 已下线活动只在体检模式显示（日常推送里是固定噪音）
        if AUDIT_ONLY:
            retired = audit.get("retired") or []
            if retired:
                blocks.append(["🚫 已下线活动"] + ["· " + str(x) for x in retired])

        out.append("\n\n".join("\n".join(b) for b in blocks))

    if multi:
        out.append("━━ 汇总 ━━\n👥 %d 个账号 · 成长任务 %s/%s" % (
            len(ordered), total_done, total_tasks))
    return "\n\n".join(out)


# ---------- 推送通知（内置 PushPlus + Bark，无需外部模块） ----------
def _wecom_notify(title, content):
    """企业微信群机器人推送；未配置 WECOM_WEBHOOK 则跳过。

    WECOM_WEBHOOK 支持两种形态：
      · 完整 webhook URL：https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxx
      · 仅 key：xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx（自动补全 URL）
    企业微信 text 消息上限 2048 字节，超长自动截断。
    """
    raw = os.environ.get("WECOM_WEBHOOK", "").strip()
    if not raw:
        return False
    url = raw if raw.startswith("http") else (
        "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=" + raw)
    msg = "%s\n%s" % (title, content)
    if len(msg.encode("utf-8")) > 2000:
        msg = msg.encode("utf-8")[:1900].decode("utf-8", "ignore") + "\n...(内容过长已截断)"
    try:
        s = requests.Session(); s.trust_env = False
        r = s.post(url, json={"msgtype": "text", "text": {"content": msg}},
                   timeout=20, verify=False)
        d = r.json()
        if d.get("errcode") == 0:
            print("📢 企业微信推送成功")
            return True
        print("📢 企业微信推送失败: %s" % str(d.get("errmsg", ""))[:80])
    except Exception as e:
        print("📢 企业微信异常: %s" % str(e)[:80])
    return False


def _bark_notify(title, content, subtitle=""):
    """Bark 推送（iOS）；未配置 BARK_URL 则跳过。直接 POST 到 BARK_URL（/:device_key 路由），
    不加 /push 后缀——bark-server 会把 URL 路径第二段解析为 body 参数覆盖 JSON。"""
    url = os.environ.get("BARK_URL", "").strip().rstrip("/")
    if not url:
        return False
    try:
        s = requests.Session(); s.trust_env = False
        payload = {"title": title, "body": content, "group": "WorkBuddy"}
        if subtitle:
            payload["subtitle"] = subtitle
        r = s.post(url, json=payload, timeout=20, verify=False)
        d = r.json()
        if d.get("code") == 200:
            print("📢 Bark 推送成功")
            return True
        print("📢 Bark 推送失败: %s" % str(d.get("message", ""))[:80])
    except Exception as e:
        print("📢 Bark 异常: %s" % str(e)[:80])
    return False


def _wxpusher_notify(title, content):
    """WxPusher 推送（微信）；未配置 WXPUSHER_APP_TOKEN / WXPUSHER_UID 则跳过。

    与其它渠道并列，配了就推。UID 支持多个（逗号/分号分隔）。
    注：接口外层 code=1000 仅表示「受理成功」，实际送达要看 data[] 里每个 uid 的状态码，
    因此这里要求至少一个接收人 code=1000 才算推送成功。
    """
    token = os.environ.get("WXPUSHER_APP_TOKEN", "").strip()
    uids = [u.strip() for u in re.split(r"[,;，\s]+", os.environ.get("WXPUSHER_UID", "")) if u.strip()]
    if not token or not uids:
        return False
    try:
        s = requests.Session(); s.trust_env = False
        r = s.post("https://wxpusher.zjiecode.com/api/send/message",
                   json={"appToken": token, "content": content, "summary": title[:100],
                         "contentType": 1, "uids": uids, "verifyPayType": 0},
                   timeout=20, verify=False)
        d = r.json()
        if d.get("code") == 1000:
            items = d.get("data") or []
            ok = [x for x in items if x.get("code") == 1000]
            if ok:
                print("📢 WxPusher 推送成功（%d/%d 个接收人）" % (len(ok), len(uids)))
                return True
            why = "；".join(sorted({str(x.get("status") or x.get("code"))[:80] for x in items}))
            print("📢 WxPusher 未送达: %s" % (why[:120] or "无明细"))
            return False
        print("📢 WxPusher 推送失败: %s" % str(d.get("msg", ""))[:80])
    except Exception as e:
        print("📢 WxPusher 异常: %s" % str(e)[:80])
    return False


def send_notify(title, content):
    """PushPlus 推送；未配置 PUSHPLUS_TOKEN 则跳过"""
    token = os.environ.get("PUSHPLUS_TOKEN", "").strip()
    if not token:
        return False
    # 内容过长时截断（PushPlus 上限约 2 万字）
    if len(content) > 18000:
        content = content[:18000] + "\n...(内容过长已截断)"
    try:
        s = requests.Session(); s.trust_env = False
        r = s.post("https://www.pushplus.plus/send",
                   json={"token": token, "title": title, "content": content, "template": "txt"},
                   timeout=20, verify=False)
        d = r.json()
        if d.get("code") == 200:
            print("📢 推送成功")
            return True
        print("📢 推送失败: %s" % str(d.get("msg", ""))[:80])
    except Exception as e:
        print("📢 推送异常: %s" % str(e)[:80])
    return False


def _dingtalk_notify(title, content):
    """钉钉群机器人；未配置 DINGTALK_WEBHOOK 则跳过。

    · 关键词模式：机器人安全设置选「自定义关键词」时，标题里带该词即可
    · 加签模式：另配 DINGTALK_SECRET，自动拼 timestamp + sign（HMAC-SHA256→Base64→URL 编码）
    """
    url = os.environ.get("DINGTALK_WEBHOOK", "").strip()
    if not url:
        return False
    secret = os.environ.get("DINGTALK_SECRET", "").strip()
    try:
        if secret:
            ts = str(int(time.time() * 1000))
            sign = base64.b64encode(hmac.new(secret.encode("utf-8"),
                                             ("%s\n%s" % (ts, secret)).encode("utf-8"),
                                             hashlib.sha256).digest())
            url = "%s%stimestamp=%s&sign=%s" % (url, "&" if "?" in url else "?", ts,
                                            requests.utils.quote(sign))
        s = requests.Session(); s.trust_env = False
        r = s.post(url, json={"msgtype": "text", "text": {"content": "%s\n%s" % (title, content)}},
                   timeout=20, verify=False)
        d = r.json()
        if d.get("errcode") == 0:
            print("📢 钉钉推送成功")
            return True
        print("📢 钉钉推送失败: %s" % str(d.get("errmsg", ""))[:80])
    except Exception as e:
        print("📢 钉钉异常: %s" % str(e)[:80])
    return False


def _serverchan_notify(title, content):
    """Server酱 推送（微信）；未配置 SERVERCHAN_SENDKEY 则跳过。

    · SendKey 以 sctp 开头的是「方糖」专属通道，需走 https://{uid}.push.ft07.com/send/{key}.send
      （uid 取 SendKey 里 sctp 与 t 之间的数字）；其余走 sctapi.ftqq.com/{key}.send
    · title 不能含换行，先压成单行；desp 支持 Markdown，原样发
    · 免费额度每天 5 条，脚本只在收尾汇总推一条，别挪到循环里
    """
    key = os.environ.get("SERVERCHAN_SENDKEY", "").strip()
    if not key:
        return False
    if key.startswith("sctp"):
        uid = re.sub(r"^sctp(\d+)t.*$", r"\1", key)
        url = "https://%s.push.ft07.com/send/%s.send" % (uid, key)
    else:
        url = "https://sctapi.ftqq.com/%s.send" % key
    title = re.sub(r"[\r\n]+", " ", title).strip()   # title 不允许换行
    if len(content) > 30000:
        content = content[:30000] + "\n...(内容过长已截断)"
    try:
        s = requests.Session(); s.trust_env = False
        r = s.post(url, data={"title": title, "desp": content}, timeout=20, verify=False)
        d = r.json()
        if d.get("code") == 0:
            print("📢 Server酱 推送成功")
            return True
        print("📢 Server酱 推送失败: %s" % str(d.get("message", ""))[:80])
    except Exception as e:
        print("📢 Server酱 异常: %s" % str(e)[:80])
    return False


def _ql_base():
    """青龙面板地址：QL_URL / QL_BASE_URL 显式指定，默认本机 5700。"""
    return (os.environ.get("QL_URL", "").strip() or os.environ.get("QL_BASE_URL", "").strip()
            or "http://127.0.0.1:5700").rstrip("/")


def _ql_open_token():
    """新版青龙（2.18+ 不再写 auth.json）：用「应用授权」的 client_id/secret 换令牌。

    面板 → 应用授权 → 新建应用（勾选 system 权限）→ 拿 client_id / client_secret，
    存两个环境变量 QL_CLIENT_ID / QL_CLIENT_SECRET 即可（青龙里直接建同名变量）。
    令牌 30 天有效，这里每次运行现换一个新的，不存在过期问题。
    """
    cid = os.environ.get("QL_CLIENT_ID", "").strip()
    sec = os.environ.get("QL_CLIENT_SECRET", "").strip()
    if not (cid and sec):
        return ""
    try:
        s = requests.Session(); s.trust_env = False
        r = s.get(_ql_base() + "/open/auth/token",
                  params={"client_id": cid, "client_secret": sec}, timeout=15, verify=False)
        return ((r.json() or {}).get("data") or {}).get("token", "")
    except Exception:
        return ""


def _ql_notify(title, content):
    """青龙面板自带的默认通知渠道（面板里配好的那种）。

    两种鉴权都支持，自动选：
      ① 新版：应用授权 QL_CLIENT_ID / QL_CLIENT_SECRET（青龙 2.18+ 不再写 auth.json）
         → GET /open/auth/token 换令牌 → PUT /open/system/notify（应用需勾选 system 权限）
      ② 旧版：QL_TOKEN 变量，或读 $QL_DIR/config/auth.json（2.18 前）与
         $QL_DIR/data/config/auth.json（2.18+ 数据目录）里的面板 token → /api/system/notify

    旧版路由各版本不一（/api/system/notify 与 /api/system/message 都出现过），逐个试；
    鉴权先试 Authorization 头、再试 ?token= 查询参数。全程失败只打一行提示。
    可用 QL_DIR / QL_URL / QL_TOKEN / QL_CLIENT_ID / QL_CLIENT_SECRET 显式指定。
    """
    payload = {"title": title, "content": content}
    base = _ql_base()
    # ① 新版：应用授权（client_id / client_secret）
    open_tok = _ql_open_token()
    if open_tok:
        try:
            s = requests.Session(); s.trust_env = False
            r = s.put(base + "/open/system/notify", json=payload,
                      headers={"Authorization": "Bearer " + open_tok}, timeout=20, verify=False)
            d = r.json() if r.content else {}
            if r.status_code == 200 and str(d.get("code")) in ("200", "0"):
                print("📢 青龙通知推送成功（应用授权）")
                return True
            print("📢 青龙通知（应用授权）失败：HTTP %s %s（检查应用是否勾选 system 权限）"
                  % (r.status_code, str(d.get("message") or d.get("msg") or "")[:80]))
        except Exception as e:
            print("📢 青龙通知（应用授权）异常: %s" % str(e)[:80])
    # ② 旧版：QL_TOKEN，或 auth.json（兼容 2.18 前后的两种数据目录）
    ql_dir = os.environ.get("QL_DIR", "").strip() or "/ql"
    token = os.environ.get("QL_TOKEN", "").strip()
    if not token:
        for rel in (os.path.join("config", "auth.json"),
                    os.path.join("data", "config", "auth.json")):
            try:
                token = json.load(open(os.path.join(ql_dir, rel),
                                         encoding="utf-8")).get("token", "")
                if token:
                    break
            except Exception:
                token = ""
    if not token:
        return False          # 非青龙环境（或未配置授权）：静默跳过，不算失败
    for path in ("/api/system/notify", "/api/system/message"):
        for use_query in (False, True):
            try:
                s = requests.Session(); s.trust_env = False
                url = base + path + (("?token=" + token) if use_query else "")
                hdrs = {} if use_query else {"Authorization": "Bearer " + token}
                r = s.post(url, json=payload, headers=hdrs, timeout=20, verify=False)
                d = r.json() if r.content else {}
                if r.status_code == 200 and str(d.get("code")) in ("200", "0"):
                    print("📢 青龙通知推送成功")
                    return True
            except Exception:
                continue
    print("📢 青龙通知推送失败（面板可能未配置通知渠道或路由不同；新版面板请到「应用授权」建应用，"
          "配 QL_CLIENT_ID + QL_CLIENT_SECRET（需勾选 system 权限）；旧版可配 QL_TOKEN / QL_URL）")
    return False


def send_notify_all(title, content, bark_content=None, bark_title=None, bark_subtitle=None):
    """推送到所有已配置渠道；Bark 可使用独立的短格式，其余渠道保持原摘要。"""
    results = [send_notify(title, content),        # PushPlus
               _bark_notify(bark_title or title,
                            bark_content if bark_content is not None else content,
                            subtitle=bark_subtitle or ""),  # Bark
               _wxpusher_notify(title, content),   # WxPusher (微信)
               _serverchan_notify(title, content),  # Server酱
               _wecom_notify(title, content),      # 企业微信
               _dingtalk_notify(title, content),   # 钉钉
               _ql_notify(title, content)]         # 青龙默认通知
    if not any(results):
        configured = any(os.environ.get(k, "").strip() for k in (
            "PUSHPLUS_TOKEN", "BARK_URL", "WXPUSHER_APP_TOKEN", "SERVERCHAN_SENDKEY",
            "WECOM_WEBHOOK", "DINGTALK_WEBHOOK"))
        if configured:
            print("::warning::已配置的推送渠道本轮全部发送失败，请查看上方推送日志定位原因")
        else:
            print("ℹ️ 未配置推送渠道（PUSHPLUS_TOKEN / BARK_URL / WXPUSHER_APP_TOKEN+WXPUSHER_UID / "
                  "SERVERCHAN_SENDKEY / WECOM_WEBHOOK / DINGTALK_WEBHOOK / "
                  "青龙应用授权 QL_CLIENT_ID+QL_CLIENT_SECRET 任选其一）")
    return any(results)


def run_sign_retry_only():
    """外部 cron 专用：只处理到点的签到补签状态，不执行完整任务套件。"""
    print("╔════════════════════════════════════════╗")
    print("║ ⏳ WorkBuddy 签到补签                  ║")
    print("╚════════════════════════════════════════╝")
    print("👥 待检查账号数: %d" % len(ACCOUNTS))
    processed = 0
    for idx, acc in enumerate(ACCOUNTS, 1):
        tag = "账号%d" % idx
        tok = acc.get("access_token", "")
        if not tok:
            print("[%s][%s] ❌ AT 为空，跳过" % (time.strftime("%H:%M:%S"), tag))
            continue
        uid = uid_of(tok)
        record, due = _sign_retry_record(uid)
        if record is None:
            continue
        if not due:
            continue

        def log(message, _tag=tag):
            print("[%s][%s] %s" % (
                time.strftime("%H:%M:%S"), _tag, message), flush=True)

        state = {}
        processed += 1
        try:
            t_sign(
                new_api(tok), uid, nickname_of(tok), log, state,
                retry_only=True)
        except Exception as exc:
            log("❌补签异常: %s" % str(exc)[:100])
            continue
        if state.get("checked_in"):
            log("✅补签完成")
        elif state.get("retry_exhausted"):
            log("⚠️今日补签队列已耗尽")
        elif state.get("pending_retry"):
            log("⏳仍待下一轮补签")
    print("🏁 本次补签检查完成，触发账号数: %d" % processed)


def main():
    started_at = time.time()
    if "--refresh" in sys.argv:
        print("╔═══════════════════════════════════╗")
        print("║ 🔐 WorkBuddy Token 续期工具       ║")
        print("╚═══════════════════════════════════╝")
        updated = refresh_all()
        if updated:
            print("✅ 共续期 %d 个账号" % len(updated))
        else:
            print("⚠️ 无账号续期（检查 wb_refresh_tokens.json 是否存在）")
        print("📄 WORKBUDDY_ACCESS_TOKEN.txt 已同步更新")
        return
    if SIGN_RETRY_ONLY:
        run_sign_retry_only()
        return
    print("╔════════════════════════════════════════╗")
    print("║ 🌱 WorkBuddy 全能脚本                  ║")
    print("║ 🔐续期 💰积分 📊用量 🌱成长            ║")
    print("║ ✅任务 🎮玩法 🎁领奖 📢推送            ║")
    print("╚════════════════════════════════════════╝")
    if AUDIT_ONLY:
        print("🩺 活动体检模式：只盘点不发任务/埋点，详细结果见推送")
    print("👥 账号数: %d" % len(ACCOUNTS))
    all_msgs = []
    summaries = []
    if QUERY_ONLY:
        with ThreadPoolExecutor(max_workers=min(6, len(ACCOUNTS))) as ex:
            futs = {ex.submit(run_account, i + 1, acc): i for i, acc in enumerate(ACCOUNTS)}
            for f in as_completed(futs):
                try:
                    msgs_part, sm = f.result()
                except Exception as e:      # 单账号异常不拖垮整个查询
                    i = futs[f]
                    msgs_part = ["[%s][账号%d] ❌ 查询异常: %s" % (time.strftime("%H:%M:%S"), i + 1, str(e)[:120])]
                    print(msgs_part[0])
                    sm = {"idx": i + 1, "note": ACCOUNTS[i].get("note", ""), "done": 0, "total": 0,
                          "rest": ["异常中断"], "level": "?", "energy": "?"}
                all_msgs.extend(msgs_part)
                summaries.append(sm)
    else:
        # 账号顺序执行（旧版桌面任务已移除）
        for i, acc in enumerate(ACCOUNTS):
            try:
                msgs_part, sm = run_account(i + 1, acc)
            except Exception as e:      # 单账号异常不拖垮后续账号（issue #12/#13）
                msgs_part = ["[%s][账号%d] ❌ 本账号异常已跳过（不影响其他账号）: %s"
                             % (time.strftime("%H:%M:%S"), i + 1, str(e)[:140])]
                print(msgs_part[0])
                sm = {"idx": i + 1, "note": acc.get("note", ""), "done": 0, "total": 0,
                      "rest": ["异常中断"], "level": "?", "energy": "?"}
            all_msgs.extend(msgs_part)
            summaries.append(sm)
            time.sleep(2)
    # 推送摘要（完整日志见青龙日志/控制台）
    _notify_or_skip(summaries)
    print("🏁 本次运行完成，总用时 %.1f 秒" % (time.time() - started_at), flush=True)


def _notify_ok(summaries):
    """本轮是否「一切正常」。

    判据只看签到结论：成功分支（含幂等命中「今天已签到」）会写 checked_in=True。
    账号级异常中断（run_account 抛错）也视为不正常——那种 summary 没有
    checked_in 字段，自然落到 False。
    """
    if not summaries:
        return False
    return all(bool(sm.get("checked_in")) for sm in summaries)


def _write_step_summary(text, title="🌱 WorkBuddy 运行报告"):
    """GitHub Actions 专用：把本次报告写入 Job Summary 页面（非 Actions 环境静默跳过）。"""
    path = (os.environ.get("GITHUB_STEP_SUMMARY") or "").strip()
    if not path or not text:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("## %s\n\n```\n%s\n```\n" % (title, text))
    except Exception:
        pass


def _notify_or_skip(summaries):
    """按 WORKBUDDY_NOTIFY 策略决定是否推送。

    always（默认，保持原行为）  每次运行都推
    fail                        仅本轮不「一切正常」时推
    0 / off / none              完全不推
    """
    mode = (os.environ.get("WORKBUDDY_NOTIFY") or "always").strip().lower()
    title = "🩺 WorkBuddy 活动体检报告" if AUDIT_ONLY else "🌱 WorkBuddy 签到报告"
    report = build_summary(summaries)
    _write_step_summary(report, title)      # Actions 页面摘要，不依赖推送渠道
    if mode in ("0", "off", "no", "false", "none"):
        return
    # 体检模式是「专门要看结果」的运行，不受 fail 静默影响
    if mode == "fail" and _notify_ok(summaries) and not AUDIT_ONLY:
        print("ℹ️ 本轮无异常，按 WORKBUDDY_NOTIFY=fail 跳过推送")
        return
    if AUDIT_ONLY:
        bark_title = "🩺 WorkBuddy · 活动体检"
    else:
        bark_title = build_bark_title(summaries)
    send_notify_all(
        title,
        report,
        bark_content=build_bark_summary(summaries),
        bark_title=bark_title,
        bark_subtitle=build_bark_subtitle(summaries),
    )


from concurrent.futures import ThreadPoolExecutor, as_completed

if __name__ == "__main__":
    main()
