#!/usr/bin/env python3
"""WorkBuddy 国际版（workbuddy.ai）本地登录工具，支持 Google / GitHub 两种登录。

通过官方 CLI OAuth 设备流获取 AT/RT：用户本人在浏览器选择 Google 或 GitHub 授权，
本脚本只轮询授权结果，不接触邮箱密码，也不把令牌写入任何文件。
成功后按登录方式在终端打印对应的 Actions Secret 名与取值，由本人填入。
"""

import argparse
import base64
import hashlib
import json
import sys
import time

import requests

BASE = "https://www.workbuddy.ai"
UA = "CLI/2.63.2 CodeBuddy/2.63.2"
TIMEOUT = 20
GREEN = "\033[32m"
RESET = "\033[0m"
PROVIDERS = {
    "google": ("Google 账号", "WORKBUDDY_GLOBAL_TOKEN"),
    "github": ("GitHub 账号", "WORKBUDDY_GLOBAL_TOKEN_2"),
}


def _get(path, params=None):
    try:
        r = requests.get(BASE + path, params=params, headers={
            "Accept": "application/json", "User-Agent": UA,
        }, timeout=TIMEOUT)
        return r.status_code, r.json() if r.content else {}
    except Exception as e:
        return 0, {"error": type(e).__name__}


def _post(path, body=None, headers=None):
    try:
        h = {"Accept": "application/json", "Content-Type": "application/json", "User-Agent": UA}
        if headers:
            h.update(headers)
        r = requests.post(BASE + path, json=body or {}, headers=h, timeout=TIMEOUT)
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


PROVIDER_KEYS = ("provider", "loginProvider", "login_provider", "authProvider",
                 "auth_provider", "oauthProvider", "oauth_provider", "identityProvider",
                 "loginType", "login_type", "authType", "auth_type", "thirdParty",
                 "third_party", "channel")


def _jwt_sub(token):
    """从 JWT 载荷提取 sub 作为 uid；只用于本地拼接，不校验签名、不输出内容。"""
    try:
        parts = str(token or "").split(".")
        if len(parts) < 2:
            return ""
        seg = parts[1]
        seg += "=" * (-len(seg) % 4)
        payload = json.loads(base64.urlsafe_b64decode(seg).decode("utf-8"))
        return str(payload.get("sub") or "")
    except Exception:
        return ""


def _detect_provider(*objs):
    """从授权响应中识别实际登录方式，归一化为 google/github 或其他字符串。"""
    for obj in objs:
        if not isinstance(obj, dict):
            continue
        for k in PROVIDER_KEYS:
            v = obj.get(k)
            if isinstance(v, str) and v.strip():
                s = v.strip().lower()
                if "google" in s:
                    return "google"
                if "github" in s:
                    return "github"
                return s[:30]
    return ""


def _pick_provider(arg):
    if arg:
        return arg
    if not sys.stdin.isatty():
        return "google"
    print("请选择国际版登录方式：")
    print("  1) Google 账号   → WORKBUDDY_GLOBAL_TOKEN")
    print("  2) GitHub 账号   → WORKBUDDY_GLOBAL_TOKEN_2")
    choice = input("输入 1 或 2（默认 1）: ").strip()
    return "github" if choice == "2" else "google"


def main():
    ap = argparse.ArgumentParser(description="WorkBuddy 国际版本地登录（Google / GitHub）")
    ap.add_argument("--provider", choices=list(PROVIDERS), help="登录方式：google 或 github")
    ap.add_argument("--slot", type=int, help="自定义 Secret 编号（1 为 WORKBUDDY_GLOBAL_TOKEN，2 起加 _N）")
    ap.add_argument("--timeout", type=int, default=180, help="等待授权秒数，默认 180")
    ap.add_argument("--verify", action="store_true", help="拿到令牌后只读查询签到状态")
    args = ap.parse_args()

    provider = _pick_provider(args.provider)
    label, secret_name = PROVIDERS[provider]
    if args.slot is not None:
        if args.slot < 1 or args.slot > 10:
            print("❌ --slot 需在 1～10 之间")
            return 1
        secret_name = "WORKBUDDY_GLOBAL_TOKEN" if args.slot == 1 else (
            "WORKBUDDY_GLOBAL_TOKEN_%d" % args.slot)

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

    print("请在浏览器打开下面链接，务必点选「%s」图标完成登录：" % label)
    print(url)
    print("若页面自动沿用上次登录身份，请先退出再选择「%s」。" % label)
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
    _, acc = _get("/v2/plugin/login/account", {"state": state})
    ad = acc.get("data") if isinstance(acc.get("data"), dict) else acc
    uid = str(_field(ad, "uid", "userId", "user_id", "id") or "") or _jwt_sub(at)

    actual = _detect_provider(data, token_data, ad)
    if actual and actual != provider:
        print("\n❌ 检测到实际登录方式是「%s」，与本次选择的「%s」不符，已拒绝输出令牌。" % (actual, label))
        print("请先在浏览器彻底退出，再重新运行并点选「%s」授权。" % label)
        return 1

    fp = hashlib.sha256((uid or at).encode("utf-8")).hexdigest()[:8]

    if args.verify:
        h = {"Authorization": "Bearer " + at, "Accept": "application/json",
             "User-Agent": UA, "X-Domain": "workbuddy.ai"}
        if uid:
            h["X-User-Id"] = uid
        st, res = _post("/v2/billing/meter/checkin-activity-status", {}, headers=h)
        print("只读签到状态校验：HTTP %d" % st)

    value = ("%s:%s:%s" % (uid, at, rt)) if uid else ("%s:%s" % (at, rt))
    color = (GREEN, RESET) if sys.stdout.isatty() else ("", "")
    print("\n✅ %s登录成功（身份指纹 %s）" % (label, fp))
    if not actual:
        print("服务端未返回登录方式字段，请用身份指纹核对两次登录是否为不同账号。")
    print("\n填入 Actions Secret：")
    print("%s%s%s" % (color[0], secret_name, color[1]))
    print("\n请复制下面绿色整行（含最前面的账号ID，三段缺一不可）：")
    print("%s%s%s" % (color[0], value, color[1]))
    print("\n注意：绿色内容含明文凭据，仅在本机终端显示，不要发到聊天或保存到文件。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
