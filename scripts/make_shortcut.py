#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成一个 iOS 快捷指令（未签名 binary plist）：WorkBuddy · 签到。

一次运行 = 一次 POST 到 GitHub workflow_dispatch API，立刻触发
WorkBuddy-Daily 的签到工作流（audit_only=false），结果由 Bark 推送。

用法:
    python3 scripts/make_shortcut.py /tmp/shortcut-out

生成后需签名才能导入 iOS 15+（文件头必须是 AEA1）：
    curl --fail --form 'file=@WorkBuddy·签到.shortcut' --output WorkBuddy·签到.shortcut \
         https://sign.shortcuty.app/api/v1/sign
"""
import os
import plistlib
import sys
import uuid

DISPATCH = ("https://api.github.com/repos/phyasiko/WorkBuddy-Daily"
            "/actions/workflows/461994642/dispatches")
USER_AGENT = "Shortcut-WorkBuddy-Daily"
PAT_ACTION_INDEX = 1  # WFWorkflowActions 里 PAT 那个「文本」动作的下标（0 是注释）

SPEC = {
    "file": "WorkBuddy·签到.shortcut",
    "name": "WorkBuddy · 签到",
    "done": "✅ 已触发 WorkBuddy 签到\n约 1 分钟后看 Bark 通知",
}


def uid():
    return str(uuid.uuid4()).upper()


def action(identifier, params):
    return {"WFWorkflowActionIdentifier": identifier,
            "WFWorkflowActionParameters": params}


def text_token(s, attachments=None):
    return {"Value": {"string": s, "attachmentsByRange": attachments or {}},
            "WFSerializationType": "WFTextTokenString"}


def att_output(uuid_, name):
    return {"Type": "ActionOutput", "OutputName": name, "OutputUUID": uuid_,
            "Aggrandizements": []}


def text_with(s, att):
    """s 里有一个 \\ufffc 占位符，att 是要插进去的附件（变量）"""
    pos = s.index("\ufffc")
    return text_token(s, {"{%d, 1}" % pos: att})


def _dict_items(pairs):
    """WFDictionaryFieldValueItems。pairs 的 value: str / 文本 token / list（嵌套字典）。"""
    items = []
    for k, v in pairs:
        if isinstance(v, list):
            # 嵌套字典：Shortcuts 要套两层 WFDictionaryFieldValue
            inner = {"WFDictionaryFieldValueItems": _dict_items(v)}
            v = {"WFSerializationType": "WFDictionaryFieldValue",
                 "Value": {"WFSerializationType": "WFDictionaryFieldValue",
                           "Value": inner}}
            items.append({"WFItemType": 1, "WFKey": text_token(k), "WFValue": v})
        else:
            if isinstance(v, str):
                v = text_token(v)
            items.append({"WFItemType": 0, "WFKey": text_token(k), "WFValue": v})
    return items


def dict_field(pairs):
    return {"Value": {"WFDictionaryFieldValueItems": _dict_items(pairs)},
            "WFSerializationType": "WFDictionaryFieldValue"}


def build_shortcut() -> dict:
    u_pat, u_post = uid(), uid()

    actions = [action("is.workflow.actions.comment", {
        "WFCommentActionText": "WorkBuddy · 签到：一次 POST 触发 GitHub Actions workflow_dispatch，PAT 仅保存在本机快捷指令中。",
    })]
    # 0) 注释（上面第 1 个）→ 索引 1 是 PAT 文本，导入问题时填它
    actions.append(action("is.workflow.actions.gettext", {
        "WFTextActionText": "在这里填你的 GitHub PAT",
        "UUID": u_pat,
        "CustomOutputName": "PAT",
    }))
    actions.append(action("is.workflow.actions.downloadurl", {
        "WFURL": DISPATCH,
        "WFHTTPMethod": "POST",
        "WFHTTPHeaders": dict_field([
            ("Authorization", text_with("Bearer \ufffc", att_output(u_pat, "PAT"))),
            ("Accept", "application/vnd.github+json"),
            ("Content-Type", "application/json"),
            ("User-Agent", USER_AGENT),
        ]),
        "WFHTTPBodyType": "JSON",
        "WFJSONValues": dict_field([
            ("ref", "main"),
            ("inputs", [("audit_only", "false")]),
        ]),
        "UUID": u_post,
        "CustomOutputName": "响应",
    }))
    actions.append(action("is.workflow.actions.showresult", {
        "Text": SPEC["done"],
    }))

    return {
        "WFWorkflowActions": actions,
        "WFWorkflowClientVersion": "2700.0.4",
        "WFWorkflowHasOutputFallback": False,
        "WFWorkflowIcon": {"WFWorkflowIconGlyphNumber": 59511,
                           "WFWorkflowIconStartColor": 4282601983},
        "WFWorkflowImportQuestions": [{
            "ActionIndex": PAT_ACTION_INDEX,
            "Category": "Parameter",
            "DefaultValue": "",
            "ParameterKey": "WFTextActionText",
            "Text": "填入你的 GitHub PAT（Fine-grained，本仓库 Actions: Read and write）",
        }],
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowName": SPEC["name"],
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowTypes": [],
    }


def main() -> int:
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, SPEC["file"])
    with open(path, "wb") as f:
        f.write(plistlib.dumps(build_shortcut(), fmt=plistlib.FMT_BINARY))
    print("written:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
