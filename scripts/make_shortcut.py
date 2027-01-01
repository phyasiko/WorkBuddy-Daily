#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成二合一 iOS 快捷指令（未签名 binary plist）：WorkBuddy 菜单。

运行后「从菜单中选取」：
  - 查看积分：POST 触发独立只读余额工作流 → 弹窗提示并附最新积分清单直达链接。
  - 请求签到：POST 触发主签到工作流（国内 → 国际）→ 弹窗提示已触发。

2027-01-01 收尾决策：移除手机端 If 轮询 / 动态 URL 拼接 / 多层点号路径取值，
只保留与旧版签到快捷指令同构的 gettext + choosefrommenu + POST + showresult。
以下为历史真机实证记录（供排查参考，当前主文件已不再使用这些控制流）：
  - WFCondition 必须是整数码：4=is、5=is not；字符串名会导入后运行时退化。
  - If 的 WFInput 是 {"Type":"Variable","Variable":{"Value":<attachment>,
    "WFSerializationType":"WFTextTokenAttachment"}}；缺 Variable.Value 层会在真机显示「未知变量」。
  - WFConditionalActionString 不能传变量附件；真机实证变量字典会报「请为此操作中的每个参数选取值」，
    纯字符串 "A" 可显示而纯字符串 "completed" 导入后为空，故长文本比较值用无附件 WFTextTokenString。
    轮询判定为 status is "completed"，彻底避免两个变量互相比较。
  - Repeat.count: mode 0 带 WFRepeatCount，mode 2 结束；所有块共享 GroupingIdentifier。
  - getvalueforkey 的 WFInput 是 WFVariablePickerParameter，用裸 attachment。
  - 点号路径中的数组索引是 1-based（真机实证：第 0 项报错「第一项位于索引 1」），故用 .1. 取首项。

  --test 可生成一份纯本地控制流自检版（3 秒结束，不联网），用于真机验证上述编码。

生成后需签名才能导入 iOS 15+（文件头必须是 AEA1）：
    curl --fail --form 'file=@xxx.shortcut' --output out.shortcut \\
         https://sign.shortcuty.app/api/v1/sign
"""
import os
import plistlib
import sys
import uuid

API_BASE = "https://api.github.com/repos/phyasiko/WorkBuddy-Daily"
DISPATCH_BASE = API_BASE + "/actions/workflows/"
BALANCE_RUNS_PAGE = "https://github.com/phyasiko/WorkBuddy-Daily/actions/workflows/476706560"
USER_AGENT = "Shortcut-WorkBuddy-Daily"
PAT_ACTION_INDEX = 1       # WFWorkflowActions 里 PAT「文本」动作的下标
CHECKIN_WORKFLOW = "461994642"
BALANCE_WORKFLOW = "476706560"   # 线上 API 确认的 balance workflow 数字 ID
MENU_ITEMS = ["查看积分", "请求签到"]


def uid():
    return str(uuid.uuid4()).upper()


# PAT 文本动作的 UUID：请求头里必须用 ActionOutput 魔法变量引用（旧版实测可用），
# 在 WFHTTPHeaders 字典字段里用 Type=Variable 命名变量附件会导致 Authorization 为空。
PAT_UUID = uid()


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
    pos = s.index("\ufffc")
    return text_token(s, {"{%d, 1}" % pos: att})


def _dict_items(pairs):
    items = []
    for k, v in pairs:
        if isinstance(v, list):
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


def auth_headers():
    return dict_field([
        ("Authorization", text_with("Bearer \ufffc", att_output(PAT_UUID, "PAT"))),
        ("Accept", "application/vnd.github+json"),
        ("Content-Type", "application/json"),
        ("X-GitHub-Api-Version", "2022-11-28"),
        ("Cache-Control", "no-cache, no-store"),
        ("User-Agent", USER_AGENT),
    ])


def post_dispatch(workflow, inputs, out_name):
    body = [("ref", "main")]
    if inputs:
        body.append(("inputs", list(inputs.items())))
    return action("is.workflow.actions.downloadurl", {
        "WFURL": DISPATCH_BASE + workflow + "/dispatches",
        "WFHTTPMethod": "POST",
        "WFHTTPHeaders": auth_headers(),
        "WFHTTPBodyType": "JSON",
        "WFJSONValues": dict_field(body),
        "UUID": uid(),
        "CustomOutputName": out_name,
    })


def get_json(url, u_out, out_name):
    """GET JSON；url 可为静态字符串或带 U+FFFC 魔法变量的 WFTextTokenString。"""
    return action("is.workflow.actions.downloadurl", {
        "WFURL": url,
        "WFHTTPMethod": "GET",
        "WFHTTPHeaders": auth_headers(),
        "UUID": u_out,
        "CustomOutputName": out_name,
    })


def kv(key_path, u_self, out_name, u_in, in_name):
    """按 Apple 官方点号路径取 JSON 字段；WFInput 用裸 attachment 显式绑定上游。"""
    return action("is.workflow.actions.getvalueforkey", {
        "WFGetDictionaryValueType": "Value",
        "WFDictionaryKey": key_path,
        "WFInput": {"Value": att_output(u_in, in_name),
                    "WFSerializationType": "WFTextTokenAttachment"},
        "UUID": u_self,
        "CustomOutputName": out_name,
    })


def cond_start(gid, u_in, in_name, code, compare=None):
    """Apple 真机规范：整数 WFCondition + Variable.Value 包装的 WFInput。"""
    params = {
        "GroupingIdentifier": gid,
        "WFControlFlowMode": 0,
        "WFCondition": code,                 # 4=is, 5=is not
        "WFInput": {"Type": "Variable",
                    "Variable": {"Value": att_output(u_in, in_name),
                                 "WFSerializationType": "WFTextTokenAttachment"}},
    }
    if compare is not None:
        params["WFConditionalActionString"] = compare
    return action("is.workflow.actions.conditional", params)


def cond_end(gid):
    return action("is.workflow.actions.conditional", {
        "GroupingIdentifier": gid,
        "WFControlFlowMode": 2,
    })


def repeat_start(gid, count):
    return action("is.workflow.actions.repeat.count", {
        "GroupingIdentifier": gid,
        "WFControlFlowMode": 0,
        "WFRepeatCount": count,
    })


def repeat_end(gid):
    return action("is.workflow.actions.repeat.count", {
        "GroupingIdentifier": gid,
        "WFControlFlowMode": 2,
        "UUID": uid(),
    })


def show_result(text):
    return action("is.workflow.actions.showresult", {"Text": text})


def build_balance_branch(actions):
    """「查看积分」分支：只触发只读余额 workflow + 弹窗直达链接。

    与旧版签到快捷指令同构（POST dispatch + showresult），不含 If / Repeat /
    动态 URL / JSON 点号路径取值，避免生成式 plist 在真机上的编码不确定性。
    积分清单由 balance workflow 写入 check-run 摘要，约 10–15 秒更新。
    """
    actions.append(post_dispatch(BALANCE_WORKFLOW, {}, "余额响应"))
    actions.append(show_result(
        "✅ 已触发积分查询\n约 10–15 秒后点此链接查看最新清单：\n" + BALANCE_RUNS_PAGE))


def build_shortcut():
    g_menu = uid()
    actions = [
        action("is.workflow.actions.comment", {
            "WFCommentActionText":
                "WorkBuddy 菜单：查看积分（只读，命中即停，不写仓库、不发 Bark）/ 请求签到（触发主工作流）"
        }),
        action("is.workflow.actions.gettext", {
            "WFTextActionText": "在这里填你的 GitHub PAT",
            "UUID": PAT_UUID,
            "CustomOutputName": "PAT",
        }),
        action("is.workflow.actions.choosefrommenu", {
            "GroupingIdentifier": g_menu,
            "WFControlFlowMode": 0,
            "WFMenuPrompt": "WorkBuddy · 选择操作",
            "WFMenuItems": MENU_ITEMS,
        }),
    ]

    # 分支 1：查看积分（只读，不签到、不推 Bark）
    actions.append(action("is.workflow.actions.choosefrommenu", {
        "GroupingIdentifier": g_menu,
        "WFControlFlowMode": 1,
        "WFMenuItemTitle": MENU_ITEMS[0],
    }))
    build_balance_branch(actions)

    # 分支 2：请求签到
    actions.append(action("is.workflow.actions.choosefrommenu", {
        "GroupingIdentifier": g_menu,
        "WFControlFlowMode": 1,
        "WFMenuItemTitle": MENU_ITEMS[1],
    }))
    actions.append(post_dispatch(CHECKIN_WORKFLOW, {"audit_only": "false"}, "签到响应"))
    actions.append(show_result("✅ 已触发 WorkBuddy 签到\n约 1 分钟后看 Bark 通知"))

    actions.append(action("is.workflow.actions.choosefrommenu", {
        "GroupingIdentifier": g_menu,
        "WFControlFlowMode": 2,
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
            "Text": "填入 GitHub PAT（仅存本机；Fine-grained，本仓库 Actions: Read and write）",
        }],
        "WFQuickActionSurfaces": [],
        "WFWorkflowHasShortcutInputVariables": False,
        "WFWorkflowInputContentItemClasses": [],
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowName": "WorkBuddy",
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowTypes": [],
    }


def build_control_flow_test():
    """纯本地控制流自检版：复用正式版同款 If(整数码+Variable.Value+纯字符串比较)/Repeat，约 3 秒结束。"""
    g_rep, g_if = uid(), uid()
    u_val = uid()
    actions = [
        action("is.workflow.actions.comment", {
            "WFCommentActionText": "WorkBuddy 控制流自检：验证 If(整数码+Variable.Value+纯字符串比较)/Repeat 是否生效"
        }),
        repeat_start(g_rep, 3),
        action("is.workflow.actions.delay", {"WFDelayTime": 1}),
        action("is.workflow.actions.gettext", {
            "WFTextActionText": "A",
            "UUID": u_val,
            "CustomOutputName": "当前值",
        }),
        cond_start(g_if, u_val, "当前值", 4, "A"),
        show_result("✅ 控制流正常：If / Repeat 均生效（约 3 秒结束）"),
        action("is.workflow.actions.exit", {}),
        cond_end(g_if),
        repeat_end(g_rep),
        show_result("❌ 控制流异常：If 条件未正确求值"),
    ]
    return {
        "WFWorkflowActions": actions,
        "WFWorkflowClientVersion": "2700.0.4",
        "WFWorkflowHasOutputFallback": False,
        "WFWorkflowIcon": {"WFWorkflowIconGlyphNumber": 59511,
                           "WFWorkflowIconStartColor": 4282601983},
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFQuickActionSurfaces": [],
        "WFWorkflowHasShortcutInputVariables": False,
        "WFWorkflowImportQuestions": [],
        "WFWorkflowInputContentItemClasses": [],
        "WFWorkflowName": "WorkBuddy 控制流自检",
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowTypes": [],
    }


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    test = "--test" in sys.argv
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir,
                        "WorkBuddy-ControlFlow-Test.shortcut" if test else "WorkBuddy.shortcut")
    with open(path, "wb") as f:
        f.write(plistlib.dumps(build_control_flow_test() if test else build_shortcut(),
                               fmt=plistlib.FMT_BINARY))
    print("written:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
