#!/usr/bin/env python3
"""WorkBuddy 国际版每日签到（独立脚本，仅签到与积分查询）。

凭据来源：Actions Secret WORKBUDDY_GLOBAL_TOKEN（账号1）与
WORKBUDDY_GLOBAL_TOKEN_2 ～ _10（各放一个账号，互不干扰）。
格式：uid:access_token:refresh_token（也支持单行 JSON；旧版单 Secret 多行仍兼容）。
所有请求 30 秒超时；最多一次 401 自动刷新；日志与推送不输出任何凭据。
"""

import json
import os
import sys
import time

import requests

BASE = "https://www.workbuddy.ai"
REFRESH_URL = BASE + "/v2/plugin/auth/token/refresh"
EP_STATUS = "/v2/billing/meter/checkin-activity-status"
EP_STATUS_FALLBACK = "/v2/billing/meter/checkin-status"
EP_CHECKIN = "/v2/billing/meter/daily-checkin"
EP_RESOURCE = "/v2/billing/meter/get-user-resource"
APP_VERSION = "5.12.5"
TIMEOUT = 30


def _post(url, body, headers):
    if not url.startswith("http"):
        url = BASE + url
    try:
        r = requests.post(url, json=body, headers=headers, timeout=TIMEOUT)
    except Exception as e:
        return None, 0, "网络异常:%s" % type(e).__name__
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
    """带一次 401 自动刷新的 POST。"""
    data, status, err = _post(ep, body or {}, _headers(uid, at))
    if status == 401 and rt:
        new_at, new_rt, rerr = _refresh(rt)
        if rerr:
            return None, 401, "令牌刷新失败"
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


def _credits(uid, at, rt):
    body = {
        "PageNumber": 1,
        "PageSize": 100,
        "ProductCode": "p_tcaca",
        "Status": [0, 3],
        "PackageEndTimeRangeBegin": time.strftime("%Y-%m-%d %H:%M:%S"),
        "PackageEndTimeRangeEnd": "2126-12-31 23:59:59",
    }
    data, _, err, _, _ = _call(EP_RESOURCE, uid, at, rt, body)
    if err or not isinstance(data, dict):
        return None
    resp = data.get("Response") if isinstance(data.get("Response"), dict) else data
    inner = resp.get("Data") if isinstance(resp, dict) and isinstance(resp.get("Data"), dict) else resp
    accounts = inner.get("Accounts") if isinstance(inner, dict) else None
    if not isinstance(accounts, list):
        return None
    total = 0.0
    for acc in accounts:
        if not isinstance(acc, dict):
            continue
        for k in ("RemainCredit", "remain_credit", "TotalRemainCredit", "Balance"):
            if acc.get(k) not in (None, ""):
                try:
                    total += float(acc[k])
                except (TypeError, ValueError):
                    pass
                break
    return round(total, 2) if total else None


def _parse_tokens(raw):
    rows = []
    for line in (raw or "").splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("{"):
            try:
                d = json.loads(s)
                uid = str(d.get("uid") or d.get("userId") or d.get("user_id") or "")
                at = str(d.get("access_token") or d.get("accessToken") or "")
                rt = str(d.get("refresh_token") or d.get("refreshToken") or "")
                if at and rt:
                    rows.append((uid, at, rt))
                continue
            except Exception:
                continue
        parts = s.split(":")
        if len(parts) >= 3 and parts[1] and parts[2]:
            rows.append((parts[0], parts[1], ":".join(parts[2:])))
    return rows


def _collect_env_tokens():
    """按 Secret 编号收集国际版账号并去重；兼容单 Secret 多行旧格式。"""
    names = ["WORKBUDDY_GLOBAL_TOKEN_1"] + [
        "WORKBUDDY_GLOBAL_TOKEN_%d" % i for i in range(2, 11)]
    rows = []
    for name in names:
        rows.extend(_parse_tokens(os.environ.get(name, "")))
    # 兼容旧版单 Secret 多行；编号 Secret 优先，同 uid 不重复执行
    rows.extend(_parse_tokens(os.environ.get("WORKBUDDY_GLOBAL_TOKEN", "")))
    seen, out = set(), []
    for uid, at, rt in rows:
        key = uid or at[:24]
        if key in seen:
            continue
        seen.add(key)
        out.append((uid, at, rt))
    return out


def _bark(text):
    url = os.environ.get("BARK_URL", "").strip().rstrip("/")
    if not url:
        return False
    try:
        r = requests.post(url, json={
            "title": "🌍 WorkBuddy 国际版",
            "body": text,
            "level": "info",
        }, timeout=15)
        return r.status_code == 200
    except Exception:
        return False


def run_account(idx, uid, at, rt, audit_only=False):
    tag = "国际版账号%d" % idx
    st, status, err, at, rt = _status(uid, at, rt)
    if err:
        return {"tag": tag, "ok": False, "text": "%s：签到状态查询失败（%s）" % (tag, err)}
    already = bool(_field(st, "today_checked_in", "todayCheckedIn"))
    credit = _field(st, "today_credit", "todayCredit", "daily_credit", "dailyCredit")
    streak = _as_int(_field(st, "streak_days", "streakDays"))
    if already:
        credit = _as_int(credit) if credit is not None else 0
        text = "%s：今日已签到 · 连签 %d 天 · +%d 积分" % (tag, streak, credit)
    elif audit_only:
        text = "%s：今日未签到（体检模式，不执行）· 连签 %d 天" % (tag, streak)
    else:
        res, status, err, at, rt = _call(EP_CHECKIN, uid, at, rt)
        if err:
            return {"tag": tag, "ok": False, "text": "%s：签到失败（%s）" % (tag, err)}
        if isinstance(res, dict) and res.get("success") is False:
            return {"tag": tag, "ok": False,
                    "text": "%s：签到未执行（%s）" % (tag, str(res.get("message") or "已签到"))[:120]}
        st2, _, _, _, _ = _status(uid, at, rt)
        if isinstance(st2, dict):
            streak = _as_int(_field(st2, "streak_days", "streakDays")) or streak
            credit = _field(st2, "today_credit", "todayCredit", "daily_credit", "dailyCredit") or credit
        credit = _as_int(credit) if credit is not None else 0
        text = "%s：签到成功 · 连签 %d 天 · +%d 积分" % (tag, streak, credit)
    balance = _credits(uid, at, rt)
    if balance is not None:
        text += " · 余额 %.2f" % balance
    return {"tag": tag, "ok": True, "text": text}


def main():
    rows = _collect_env_tokens()
    if not rows:
        print("ℹ️ 未配置 WORKBUDDY_GLOBAL_TOKEN，跳过国际版签到。")
        return 0
    audit_only = os.environ.get("WORKBUDDY_GLOBAL_AUDIT_ONLY", "").strip().lower() in (
        "1", "true", "yes")
    results = []
    for idx, (uid, at, rt) in enumerate(rows, 1):
        try:
            r = run_account(idx, uid, at, rt, audit_only=audit_only)
        except Exception as e:
            r = {"tag": "国际版账号%d" % idx, "ok": False,
                 "text": "国际版账号%d：异常（%s）" % (idx, type(e).__name__)}
        results.append(r)
        if r["ok"]:
            print("🌍 " + r["text"], flush=True)
        else:
            print("⚠️ " + r["text"], flush=True)
            print("::warning::" + r["text"], flush=True)
    summary = "\n".join(r["text"] for r in results)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("## 🌍 WorkBuddy 国际版\n\n" + summary + "\n")
    if _bark(summary):
        print("📢 国际版推送成功", flush=True)
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
