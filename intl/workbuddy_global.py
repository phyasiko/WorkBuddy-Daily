#!/usr/bin/env python3
"""WorkBuddy 国际版每日签到（独立脚本，仅签到与积分查询）。

凭据来源：
  1) Actions Secrets WORKBUDDY_GLOBAL_TOKEN（账号1）与 _2 ~ _10（各放一个账号，互不干扰）
  2) 加密令牌池 wb_intl_tokens.json.enc（与国内版共用 WORKBUDDY_STORE_KEY 解密）
格式：uid:access_token:refresh_token（也支持单行 JSON；旧版单 Secret 多行仍兼容）。
刷新后的新令牌写回明文池，工作流负责加密为 .enc 提交；明文池已被 .gitignore 忽略。
所有请求 30 秒超时；最多一次 401 自动刷新；日志与推送不输出任何凭据。
"""

import datetime
import hashlib
import json
import math
import os
import re
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from wb_common import ROOT_DIR, DIVIDER, bark_notify, redact

BASE = "https://www.workbuddy.ai"
REFRESH_URL = BASE + "/v2/plugin/auth/token/refresh"
EP_STATUS = "/v2/billing/meter/checkin-activity-status"
EP_STATUS_FALLBACK = "/v2/billing/meter/checkin-status"
EP_CHECKIN = "/v2/billing/meter/daily-checkin"
EP_RESOURCE = "/v2/billing/meter/get-user-resource"
APP_VERSION = "5.12.5"
TIMEOUT = 30
POST_RETRIES = 3
POST_RETRY_GAP = 1.0
POOL_FILE = os.path.join(ROOT_DIR, "wb_intl_tokens.json")
_SESSION = requests.Session()   # 复用 TCP/TLS 连接，避免每个账号每轮重复握手


def _post(url, body, headers):
    """单次 POST：复用连接，仅对网络异常 / 429 / 5xx 做有界指数退避重试。"""
    if not url.startswith("http"):
        url = BASE + url
    last_net_err = None
    r = None
    for attempt in range(1, POST_RETRIES + 1):
        try:
            r = _SESSION.post(url, json=body, headers=headers, timeout=TIMEOUT)
            last_net_err = None
            if r.status_code not in (429, 500, 502, 503, 504) or attempt == POST_RETRIES:
                break
        except Exception as e:
            last_net_err = "网络异常:%s" % type(e).__name__
        if attempt < POST_RETRIES:
            time.sleep(POST_RETRY_GAP * (2 ** (attempt - 1)))
    if last_net_err:
        return None, 0, last_net_err
    try:
        env = r.json()
    except Exception:
        return None, r.status_code, "HTTP %s 响应非 JSON" % r.status_code
    if not isinstance(env, dict):
        return env, r.status_code, None
    code = env.get("code")
    if code not in (None, 0, "0"):
        return None, r.status_code, "业务错误 code=%s" % str(code)[:20]
    return env.get("data"), r.status_code, None


def _headers(uid, access_token):
    h = {
        "Authorization": "Bearer " + access_token,
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "WorkBuddy/" + APP_VERSION,
        "X-Requested-With": "XMLHttpRequest",
        "X-CodeBuddy-Request": "1",
        "Accept-Language": "en-US",
        "Origin": BASE,
        "Referer": BASE + "/",
        "X-Agent-Purpose": "conversation",
        "X-IDE-Name": "WorkBuddy",
        "X-IDE-Type": "WorkBuddy",
        "X-IDE-Version": APP_VERSION,
        "X-Product": "WorkBuddy",
        "X-Domain": "workbuddy.ai",
    }
    if uid:
        h["X-User-Id"] = uid
    return h


def _refresh(refresh_token):
    h = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "CLI/2.63.2 CodeBuddy/2.63.2",
        "X-Refresh-Token": refresh_token,
        "X-Auth-Refresh-Source": "workbuddy",
    }
    data, _, err = _post(REFRESH_URL, {}, h)
    if err or not isinstance(data, dict):
        return None, None, err or "刷新响应无效"
    at = data.get("accessToken") or data.get("access_token")
    rt = data.get("refreshToken") or data.get("refresh_token") or refresh_token
    if not at:
        return None, None, "刷新响应缺少 accessToken"
    return at, rt, None


def _call(ep, uid, at, rt, body=None):
    """带一次 401 自动刷新的 POST，始终返回 5 元组。"""
    data, status, err = _post(ep, body or {}, _headers(uid, at))
    if status == 401 and rt:
        new_at, new_rt, rerr = _refresh(rt)
        if rerr:
            return None, 401, "令牌刷新失败", at, rt
        at = new_at
        data, status, err = _post(ep, body or {}, _headers(uid, at))
        return data, status, err, at, new_rt
    return data, status, err, at, rt


def _status(uid, at, rt):
    out = _call(EP_STATUS, uid, at, rt)
    if out[2] is None and isinstance(out[0], dict):
        return out
    out2 = _call(EP_STATUS_FALLBACK, uid, at, rt)
    if out2[2] is None and isinstance(out2[0], dict):
        return out2
    return out


def _as_int(val, default=0):
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return default


def _field(d, *names):
    if not isinstance(d, dict):
        return None
    for n in names:
        if n in d and d[n] is not None:
            return d[n]
    return None


def _num(val):
    try:
        n = float(val)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError):
        return None


def _fmt_amount(val):
    return ("%.2f" % float(val or 0)).rstrip("0").rstrip(".")


def _parse_dt(value):
    try:
        return datetime.datetime.strptime(
            str(value or "").strip().replace("T", " ")[:19], "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return None


def _resource(uid, at, rt):
    """一次查询余额与套餐到期；字段口径与国内版 get-user-resource 对齐。"""
    empty = {"balance": None, "expiry": [], "has_data": False}
    body = {
        "PageNumber": 1,
        "PageSize": 100,
        "ProductCode": "p_tcaca",
        "Status": [0, 3],
        "PackageEndTimeRangeBegin": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "PackageEndTimeRangeEnd": "2126-12-31 23:59:59",
    }
    data, _, err, _, _ = _call(EP_RESOURCE, uid, at, rt, body)
    if err or not isinstance(data, dict):
        return empty
    resp = data.get("Response") if isinstance(data.get("Response"), dict) else data
    inner = resp.get("Data") if isinstance(resp, dict) and isinstance(resp.get("Data"), dict) else resp
    accounts = inner.get("Accounts") if isinstance(inner, dict) else None
    if not isinstance(accounts, list):
        return empty
    balance, expiry, has_data = 0.0, [], False
    for acc in accounts:
        if not isinstance(acc, dict):
            continue
        has_data = True
        cycle_end = _parse_dt(acc.get("CycleEndTime"))
        deduction_end = _parse_dt(acc.get("DeductionEndTime"))
        ctype = _num(acc.get("CapacityType"))
        monthly = (int(ctype) == 4 if ctype is not None
                   else bool(cycle_end and deduction_end
                             and deduction_end - cycle_end > datetime.timedelta(days=2)))
        remain = None
        if ("CycleCapacityRemain" in acc or "CycleCapacityRemainPrecise" in acc):
            for k in ("CycleCapacityRemainPrecise", "CycleCapacityRemain"):
                v = _num(acc.get(k))
                if v is not None:
                    remain = v
                    break
        if remain is None:
            keys = ("RemainCredit", "remain_credit", "TotalRemainCredit", "Balance") if monthly else (
                "CapacityRemainPrecise", "CapacityRemain", "RemainCredit",
                "remain_credit", "TotalRemainCredit", "Balance")
            for k in keys:
                v = _num(acc.get(k))
                if v is not None:
                    remain = v
                    break
        if remain is None or remain <= 0:
            continue
        balance += remain
        end = ((cycle_end or deduction_end) if monthly
               else (_parse_dt(acc.get("ExpiredTime")) or cycle_end))
        if end:
            expiry.append((end, remain, monthly))
    expiry.sort(key=lambda x: x[0])
    return {"balance": round(balance, 2) if balance > 0 else 0.0,
            "expiry": expiry, "has_data": has_data}


def _expiry_line(res, now=None):
    """只报最近一批到期：积分 MM-DD 到期 · N 分（X 天后）。"""
    now = now or datetime.datetime.now()
    res = res or {}
    exp = res.get("expiry") or []
    if not exp:
        return "积分无到期记录" if res.get("has_data") else "积分到期信息未提供"
    end, remain, monthly = exp[0]
    left = max(0, (end.date() - now.date()).days)
    when = "今天" if left <= 0 else "%d 天后" % left
    kind, action = ("月包", "清零") if monthly else ("积分", "到期")
    return "%s %s %s · %s 分（%s）" % (
        kind, end.strftime("%m-%d"), action, _fmt_amount(remain), when)


def _parse_obj(d):
    """从 JSON 对象提取 (uid, at, rt, provider)；字段缺失返回 None。"""
    if not isinstance(d, dict):
        return None
    uid = str(d.get("uid") or d.get("userId") or d.get("user_id") or "")
    at = str(d.get("access_token") or d.get("accessToken") or "")
    rt = str(d.get("refresh_token") or d.get("refreshToken") or "")
    prov = str(d.get("provider") or "")
    at = at.strip()
    if at.lower().startswith("bearer "):
        at = at[7:].strip()
    return (uid.strip(), at, rt.strip(), prov.strip()) if at and rt else None


def _parse_tokens(raw):
    """解析 uid:AT:RT 或 JSON；兼容 Secret 名前缀、全角冒号、多行 JSON。"""
    rows = []
    text = (raw or "").strip()
    if not text:
        return rows
    # 整段 JSON（含格式化多行）
    if text.startswith(("{", "[")):
        try:
            obj = json.loads(text)
            items = obj if isinstance(obj, list) else [obj]
            for d in items:
                row = _parse_obj(d)
                if row:
                    rows.append(row)
            return rows
        except Exception:
            pass
    for line in text.splitlines():
        s = line.strip().strip('"').strip("'").strip()
        if not s:
            continue
        # 兼容把 Secret 名一起复制进值的情况，如 WORKBUDDY_GLOBAL_TOKEN=uid:AT:RT
        s = re.sub(r"^[A-Za-z_][A-Za-z0-9_]*\s*=\s*", "", s).strip()
        s = s.replace("：", ":")
        if s.startswith("{"):
            try:
                row = _parse_obj(json.loads(s))
                if row:
                    rows.append(row)
                continue
            except Exception:
                continue
        parts = s.split(":")
        parts = [p.strip() for p in parts]
        if len(parts) >= 3 and parts[1] and parts[2]:
            at = parts[1]
            if at.lower().startswith("bearer "):
                at = at[7:].strip()
            rows.append((parts[0], at, ":".join(parts[2:]), ""))
        elif len(parts) == 2 and len(parts[0]) > 20 and len(parts[1]) > 20:
            # 兼容漏填 uid 的 AT:RT 两段写法（uid 在接口中可选）
            at = parts[0]
            if at.lower().startswith("bearer "):
                at = at[7:].strip()
            rows.append(("", at, parts[1], ""))
    return rows


def _secret_names():
    return ["WORKBUDDY_GLOBAL_TOKEN_%d" % i for i in range(1, 11)] + [
        "WORKBUDDY_GLOBAL_TOKEN"]


def _account_key(uid, at, rt=""):
    """账号唯一键：优先 uid；缺 uid 时用完整 AT+RT 哈希。
    注意 JWT 前 24 位通常是公共 header，不能用 at[:24] 区分账号。"""
    if uid:
        return "u:" + str(uid)
    return "t:" + hashlib.sha256(("%s|%s" % (at, rt)).encode("utf-8")).hexdigest()[:16]


def _acc_key(a):
    return _account_key(a.get("uid") or "", a.get("access_token") or "",
                        a.get("refresh_token") or "")


def _collect_env_tokens():
    """按 Secret 编号收集国际版账号并去重；兼容单 Secret 多行旧格式。"""
    rows = []
    slot = 0
    for name in _secret_names():
        parsed = _parse_tokens(os.environ.get(name, ""))
        if parsed:
            slot += 1
        for uid, at, rt, prov in parsed:
            rows.append((uid, at, rt, prov or ("google" if slot == 1 else "github")))
    seen, out = set(), []
    for uid, at, rt, prov in rows:
        key = _account_key(uid, at, rt)
        if key in seen:
            continue
        seen.add(key)
        out.append({"uid": uid, "access_token": at, "refresh_token": rt,
                    "provider": prov})
    return out


def _diagnose_secrets():
    """逐 Secret 输出识别结果；仅报告行数/分段数/各段长度，绝不输出凭据字符。"""
    for name in _secret_names():
        v = os.environ.get(name, "").strip()
        if not v:
            continue
        rows = _parse_tokens(v)
        if rows:
            for uid, at, rt, _ in rows:
                fp = hashlib.sha256(_account_key(uid, at, rt).encode("utf-8")).hexdigest()[:6]
                print("🔎 %s 已识别（账号指纹 %s）" % (name, fp), flush=True)
            continue
        s = re.sub(r"^[A-Za-z_][A-Za-z0-9_]*\s*=\s*", "", v).replace("：", ":")
        parts = s.split(":")
        lens = ",".join(str(len(p.strip())) for p in parts)
        print("::warning::%s 已配置但未识别账号（行数=%d，冒号分段=%d，各段长度=%s）；"
              "请确认格式为 uid:AT:RT 或单行 JSON" % (
                  name, len(v.splitlines()), len(parts), lens), flush=True)


def _load_pool():
    """读取国际版令牌池明文（由工作流用 STORE_KEY 解密）；异常返回空列表。"""
    try:
        with open(POOL_FILE, encoding="utf-8") as f:
            d = json.load(f)
        rows = d.get("accounts") if isinstance(d, dict) else None
        return [x for x in (rows or []) if isinstance(x, dict)
                and x.get("access_token") and x.get("refresh_token")]
    except Exception:
        return []


def _save_pool(accounts):
    """原子写入明文池（0600，已被 .gitignore 忽略）；不打印任何凭据。"""
    tmp = POOL_FILE + ".tmp-%d" % os.getpid()
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"accounts": accounts}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, POOL_FILE)
        os.chmod(POOL_FILE, 0o600)
        return True
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
        return False


def _merge_accounts(env_rows, pool_rows):
    """Secret 显式更新优先；令牌池补充 Secret 未覆盖的账号并作为 401 回退。"""
    pool_by_key = {_acc_key(a): a for a in pool_rows}
    merged = []
    for a in env_rows:
        item = dict(a)
        fb = pool_by_key.get(_acc_key(a))
        if fb and (fb.get("access_token") != item.get("access_token")
                   or fb.get("refresh_token") != item.get("refresh_token")):
            item["fallback"] = (fb.get("uid", ""), fb.get("access_token"),
                                fb.get("refresh_token"))
        merged.append(item)
    env_keys = {_acc_key(x) for x in env_rows}
    for k, a in pool_by_key.items():
        if k and k not in env_keys:
            merged.append(a)
    return merged


def run_account(idx, uid, at, rt, audit_only=False, fallback=None):
    tag = "国际版账号%d" % idx
    st, status, err, at, rt = _status(uid, at, rt)
    if err and fallback:
        fb_uid, fb_at, fb_rt = fallback
        st, status, err, at, rt = _status(fb_uid or uid, fb_at, fb_rt)
        uid = fb_uid or uid
    if err:
        msg = "%s：签到状态查询失败（%s）" % (tag, redact(err))
        return {"tag": tag, "ok": False, "lines": [msg], "text": msg}
    already = bool(_field(st, "today_checked_in", "todayCheckedIn"))
    streak = _as_int(_field(st, "streak_days", "streakDays"))
    checked_in = already
    # 积分增量与国内版一致：只看「本次运行」签到前后的余额差；今日已签到时不再显示 (+N)
    claimed_now = False
    before_balance = None
    if not already and not audit_only:
        before_balance = _resource(uid, at, rt).get("balance")
        res, status, err, at, rt = _call(EP_CHECKIN, uid, at, rt)
        if err:
            msg = "%s：签到失败（%s）" % (tag, redact(err))
            return {"tag": tag, "ok": False, "lines": [msg], "text": msg}
        if isinstance(res, dict) and res.get("success") is False:
            msg = "%s：签到未执行（%s）" % (
                tag, redact(res.get("message") or "已签到"))[:120]
            return {"tag": tag, "ok": False, "lines": [msg], "text": msg}
        claimed_now = True
        checked_in = True
        st2, _, _, _, _ = _status(uid, at, rt)
        if isinstance(st2, dict):
            streak = _as_int(_field(st2, "streak_days", "streakDays")) or streak
    resource = _resource(uid, at, rt)
    balance = resource.get("balance")
    btext = _fmt_amount(balance) if balance is not None else "—"
    gain = 0.0
    if claimed_now and isinstance(before_balance, (int, float)) and isinstance(balance, (int, float)):
        gain = max(0.0, round(float(balance) - float(before_balance), 2))
    credit_part = " (+%s)" % _fmt_amount(gain) if gain > 0 else ""
    if not checked_in and audit_only:
        line1 = "未签到（体检模式）· 连签 %d 天" % streak
        if balance is not None:
            line1 += " · 积分 %s%s" % (btext, credit_part)
    else:
        line1 = "%s · 连签 %d 天 · 积分 %s%s" % (
            "已签到" if checked_in else "签到失败", streak, btext, credit_part)
    lines = [line1, _expiry_line(resource)]
    return {"tag": tag, "ok": True, "lines": lines, "text": "\n".join(lines),
            "balance": balance, "checked_in": checked_in,
            "updated": {"uid": uid, "access_token": at, "refresh_token": rt,
                        "provider": ""}}




def build_notification(results, audit_only=False):
    """国际版 Bark 通知：固定标题，一个账号一块，块间虚线分隔。"""
    blocks = []
    for i, r in enumerate(results, 1):
        lines = ["账号 %d：" % i] + list(r.get("lines") or [r["text"]])
        blocks.append("\n".join(lines))
    return "🌍 WorkBuddy 国际版", "", ("\n" + DIVIDER + "\n").join(blocks)


def main():
    _diagnose_secrets()
    accounts = _merge_accounts(_collect_env_tokens(), _load_pool())
    if not accounts:
        print("ℹ️ 未配置 WORKBUDDY_GLOBAL_TOKEN，跳过国际版签到。")
        return 0
    audit_only = os.environ.get("WORKBUDDY_GLOBAL_AUDIT_ONLY", "").strip().lower() in (
        "1", "true", "yes")
    results, updated = [], []
    for idx, acc in enumerate(accounts, 1):
        try:
            r = run_account(idx, acc.get("uid", ""), acc.get("access_token", ""),
                            acc.get("refresh_token", ""), audit_only=audit_only,
                            fallback=acc.get("fallback"))
        except Exception as e:
            msg = "国际版账号%d：异常（%s）" % (idx, type(e).__name__)
            r = {"tag": "国际版账号%d" % idx, "ok": False, "lines": [msg], "text": msg}
        results.append(r)
        if r["ok"]:
            print("🌍 " + r["text"], flush=True)
            if r.get("updated"):
                u = dict(r["updated"])
                u["provider"] = acc.get("provider", "")
                u["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                updated.append(u)
        else:
            print("⚠️ " + r["text"], flush=True)
            print("::warning::" + r["text"], flush=True)
    if updated:
        pool = {_acc_key(a): a for a in _load_pool()}
        for u in updated:
            pool[_acc_key(u)] = u
        if _save_pool(list(pool.values())):
            print("🔒 国际版令牌池已更新（将由工作流加密回写）", flush=True)
    title, subtitle, body = build_notification(results, audit_only=audit_only)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("## " + title + "\n\n" + body + "\n")
    if bark_notify(title, body, subtitle=subtitle):
        print("📢 国际版推送成功", flush=True)
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
