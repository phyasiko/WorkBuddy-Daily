#!/usr/bin/env python3
"""WorkBuddy 国际版（workbuddy.ai）本地登录工具。

通过官方 CLI OAuth 设备流获取 AT/RT：用户本人在浏览器用 Google 账号授权，
本脚本只轮询授权结果，不接触邮箱密码，也不把令牌写入任何文件。
成功后在终端打印 WORKBUDDY_GLOBAL_TOKEN 的值，由本人填入 GitHub Actions Secrets。
"""

import argparse
import json
import sys
import time

import requests

BASE = "https://www.workbuddy.ai"
UA = "CLI/2.63.2 CodeBuddy/2.63.2"
TIMEOUT = 20


def _get(path, params=None):
    try:
        r = requests.get(BASE + path, params=params, headers={
            "Accept": "application/json", "User-Agent": UA,
        }, timeout=TIMEOUT)
        return r.status_code, r.json() if r.content else {}
    except Exception as e:
        return 0, {"error": type(e).__name__}


def _post(path, body=None):
    try:
        r = requests.post(BASE + path, json=body or {}, headers={
            "Accept": "application/json", "Content-Type": "application/json", "User-Agent": UA,
        }, timeout=TIMEOUT)
        return r.status_code, r.json() if r.content else {}
    except Exception as e:
        return 0, {"error": type(e).__name__}


def _field(d, *names):
    if not isinstance(d, dict):
        return None
    for n in names:
        if d.get(n) not in (None, ""):
            return d[n]
    return None


def main():
    ap = argparse.ArgumentParser(description="WorkBuddy 国际版本地登录（Google OAuth）")
    ap.add_argument("--timeout", type=int, default=180, help="等待授权秒数，默认 180")
    ap.add_argument("--verify", action="store_true", help="拿到令牌后只读查询签到状态")
    args = ap.parse_args()

    status, env = _post("/v2/plugin/auth/state?platform=CLI")
    if status != 200 or env.get("code") not in (0, "0"):
        print("❌ 获取授权状态失败：HTTP %s" % status)
        return 1
    data = env.get("data") or {}
    state = _field(data, "state", "State")
    url = _field(data, "authUrl", "auth_url", "AuthURL") or (
        BASE + "/login?state=%s&platform=CLI" % state)
    if not state:
        print("❌ 授权响应缺少 state")
        return 1

    print("请在浏览器打开下面链接，用你的 Google 账号完成登录：")
    print(url)
    print("\n等待授权中（最长 %d 秒）..." % args.timeout, flush=True)

    deadline = time.time() + args.timeout
    token_data = None
    while time.time() < deadline:
        st, e = _get("/v2/plugin/auth/token", {"state": state})
        if st == 200 and e.get("code") in (0, "0"):
            d = e.get("data") or {}
            at = _field(d, "access_token", "accessToken")
            rt = _field(d, "refresh_token", "refreshToken")
            if at and rt:
                token_data = d
                break
        time.sleep(3)

    if not token_data:
        print("❌ 等待授权超时，未获取到令牌，请重新运行。")
        return 1

    at = _field(token_data, "access_token", "accessToken")
    rt = _field(token_data, "refresh_token", "refreshToken")
    uid = ""
    _, acc = _get("/v2/plugin/login/account", {"state": state})
    ad = acc.get("data") if isinstance(acc.get("data"), dict) else acc
    uid = str(_field(ad, "uid", "userId", "user_id", "id") or "")

    if args.verify:
        h = {"Authorization": "Bearer " + at, "Accept": "application/json",
             "User-Agent": UA, "X-Domain": "workbuddy.ai"}
        if uid:
            h["X-User-Id"] = uid
        try:
            r = requests.post(BASE + "/v2/billing/meter/checkin-activity-status",
                              json={}, headers=h, timeout=TIMEOUT)
            print("只读签到状态校验：HTTP %d" % r.status_code)
        except Exception as e:
            print("只读签到状态校验失败：%s" % type(e).__name__)

    print("\n✅ 登录成功。请把下面这一行的值填入 GitHub Secrets：")
    print("WORKBUDDY_GLOBAL_TOKEN=%s:%s:%s" % (uid, at, rt))
    print("\n注意：该行含明文凭据，仅在本机终端显示，不要发到聊天或保存到文件。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
