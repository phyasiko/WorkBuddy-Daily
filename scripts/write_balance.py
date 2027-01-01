"""只读查询国内外各账号积分，仅把纯文本清单打印到标准输出。

不写任何仓库文件、不执行签到、不领奖、不推送、不输出凭据或手机号。
工作流把本脚本输出写入对应 check run 的 output.summary，供 iOS 快捷指令读回弹窗；
积分结果不进入 git 仓库或提交历史。令牌池由工作流解密到 runner 临时目录。
"""
import math
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "cn"))

import workbuddy_daily as cn      # noqa: E402
import intl.workbuddy_global as g  # noqa: E402


def _num(val):
    try:
        n = float(val)
        return round(n, 2) if math.isfinite(n) else "—"
    except (TypeError, ValueError):
        return "—"


def _cn_one(idx, tok):
    """国内单账号最小积分查询：只请求汇总接口，跳过到期查询，单次失败立即降级。"""
    label = "国内 %d" % idx
    if not tok:
        return {"label": label, "credits": "—"}
    try:
        s = cn.new_api(tok)
        r = cn.api_retry(s, "POST", cn.BASE + "/billing/meter/get-user-resource-summary",
                         body={}, retries=1).json()
        pkgs = r.get("data", {}).get("Packages", []) if isinstance(r, dict) else []
        total = 0.0
        for p in pkgs:
            if isinstance(p, dict):
                total += float(p.get("CycleRemainCapacity", 0) or 0)
        return {"label": label, "credits": _num(total)}
    except Exception:
        return {"label": label, "credits": "—"}


def _intl_one(idx, acc):
    """国际单账号积分查询。"""
    label = "国际 %d" % idx
    try:
        res = g._resource(acc.get("uid") or "", acc.get("access_token") or "",
                          acc.get("refresh_token") or "")
        return {"label": label, "credits": _num(res.get("balance"))}
    except Exception:
        return {"label": label, "credits": "—"}


def collect_all():
    """全部账号并发查询，按固定顺序返回国内 / 国际两组结果。"""
    cn_accounts = list(enumerate(cn.ACCOUNTS, 1))
    intl_accounts = list(enumerate(g._merge_accounts(g._collect_env_tokens(), g._load_pool()), 1))
    tasks = []
    with ThreadPoolExecutor(max_workers=max(1, len(cn_accounts) + len(intl_accounts))) as pool:
        for idx, acc in cn_accounts:
            tasks.append((pool.submit(_cn_one, idx, acc.get("access_token") or ""), "cn"))
        for idx, acc in intl_accounts:
            tasks.append((pool.submit(_intl_one, idx, acc), "intl"))
        cn_rows, intl_rows = [], []
        for future, kind in tasks:
            (cn_rows if kind == "cn" else intl_rows).append(future.result())
    return cn_rows, intl_rows


def _fmt(v):
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def format_balance(cn_rows, intl_rows, updated_at):
    """生成可直接弹窗显示的纯文本清单；积分数字左对齐到同一列。"""
    lines = ["🌏 WorkBuddy 积分"]
    # 标签「国内 N：」「国际 N：」显示宽度一致，统一补 8 个空格让数字从同一列起。
    for row in cn_rows + intl_rows:
        lines.append("%s：        %s" % (row["label"], _fmt(row["credits"])))
    lines.append("- - - - - - - - - - - - - - - - - - - - - - - - -")
    lines.append(updated_at[5:19] + " 更新")
    return "\n".join(lines)


def main():
    cn_rows, intl_rows = collect_all()
    print(format_balance(cn_rows, intl_rows, time.strftime("%Y-%m-%d %H:%M:%S")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
