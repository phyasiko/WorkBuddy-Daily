"""公共工具：仓库路径、加密令牌池、脱敏与 Bark 推送。

加解密直接调用系统 openssl，与 GitHub Actions 工作流中的命令完全兼容
（AES-256-CBC + PBKDF2 200000 次 + salt），密钥仅来自 WORKBUDDY_STORE_KEY。
"""

import os
import re
import subprocess
import tempfile

import requests

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
STORE_KEY_ENV = "WORKBUDDY_STORE_KEY"
OPENSSL_ITER = "200000"
DIVIDER = "- - - - - - - - - - - - - - - - - - - - - - - - -"


def _openssl(args, key):
    env = os.environ.copy()
    env["WB_STORE_KEY"] = key
    cmd = ["openssl", "enc"] + args + ["-pass", "env:WB_STORE_KEY"]
    return subprocess.run(cmd, env=env, capture_output=True, text=True)


def decrypt_store(enc_path, plain_path, key=None):
    """解密令牌池；无密文或无密钥时返回 False，不抛异常。"""
    key = key or os.environ.get(STORE_KEY_ENV, "").strip()
    if not key or not os.path.isfile(enc_path):
        return False
    fd, tmp = tempfile.mkstemp(prefix=".wb_dec_", dir=os.path.dirname(plain_path) or ".")
    os.close(fd)
    try:
        r = _openssl(["-d", "-aes-256-cbc", "-pbkdf2", "-iter", OPENSSL_ITER,
                      "-in", enc_path, "-out", tmp], key)
        if r.returncode != 0:
            return False
        import json
        with open(tmp, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return False
        os.replace(tmp, plain_path)
        os.chmod(plain_path, 0o600)
        return True
    except Exception:
        return False
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def encrypt_store(plain_path, enc_path, key=None):
    """加密令牌池；仅写密文文件，明文不落仓库。"""
    key = key or os.environ.get(STORE_KEY_ENV, "").strip()
    if not key or not os.path.isfile(plain_path):
        return False
    r = _openssl(["-aes-256-cbc", "-salt", "-pbkdf2", "-iter", OPENSSL_ITER,
                  "-in", plain_path, "-out", enc_path], key)
    if r.returncode != 0:
        return False
    os.chmod(enc_path, 0o600)
    return True


def redact(text, limit=300):
    """输出前脱敏：手机号、JWT、Bearer、URL 查询参数中的 token。"""
    s = str(text or "")
    s = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9_.-]+", r"\1***", s)
    s = re.sub(r"(?<!\d)1[3-9]\d{9}(?!\d)", "***", s)
    s = re.sub(r"eyJ[A-Za-z0-9_.-]{8,}", "***", s)
    s = re.sub(r"((?:access_token|refresh_token|token|authorization|state)=)[^&\s\"']+",
               r"\1***", s, flags=re.I)
    return s[:limit]


def bark_notify(title, body, url=None, subtitle=None, group="WorkBuddy"):
    """统一 Bark 推送；未配置 BARK_URL 时跳过，失败不抛异常。"""
    url = (url or os.environ.get("BARK_URL", "")).strip().rstrip("/")
    if not url:
        return False
    payload = {"title": title, "body": body, "level": "info", "group": group}
    if subtitle:
        payload["subtitle"] = subtitle
    try:
        r = requests.post(url, json=payload, timeout=15)
        if r.status_code != 200:
            return False
        try:
            d = r.json()
        except Exception:
            return True          # 兼容非 JSON 200 响应
        return isinstance(d, dict) and d.get("code", 200) == 200
    except Exception:
        return False
