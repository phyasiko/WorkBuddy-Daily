#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成二合一 iOS 快捷指令（未签名 binary plist）：WorkBuddy 菜单。

运行后「从菜单中选取」：
  - 查看积分：POST 触发独立只读余额工作流 → 前置 4 秒 + 2 秒间隔轮询，
    status 变为 completed 时读回 check-run output.summary 弹窗；不写仓库文件、不推 Bark。
  - 请求签到：POST 触发主签到工作流（国内 → 国际）→ 弹窗提示已触发。

控制流编码依据（真机实证 + 规范）：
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
JOBS_URL = API_BASE + "/actions/runs/"
CHECK_RUN_URL = API_BASE + "/check-runs/"
USER_AGENT = "Shortcut-WorkBuddy-Daily"
POLL_LEAD = 4              # 首次轮询前先等 4 秒（避开 10–12 秒耗时前无意义的空轮询）
POLL_INTERVAL = 2          # 每轮等待秒数
POLL_MAX = 18              # 4 + 18×2 = 40 秒上限；命中序列 6/8/10/12/14… 贴合实测
PAT_ACTION_INDEX = 1       # WFWorkflowActions 里 PAT「文本」动作的下标
CHECKIN_WORKFLOW = "461994642"
BALANCE_WORKFLOW = "476706560"   # 线上 API 确认的 balance workflow 数字 ID
RUNS_URL = API_BASE + "/actions/workflows/" + BALANCE_WORKFLOW + "/runs?per_page=1"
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
    """「查看积分」分支：status is "completed" 命中即停 + 零仓库写入。

    不做「当前 run id vs 基线变量」比较：WFConditionalActionString 只接受纯字符串，
    真机已证变量形式会报「请为此操作中的每个参数选取值」。dispatch 后先等 4 秒，
    此时新 run 必已创建（queued/in_progress），故 runs?per_page=1 首项即本次 run；
    轮询到 status 变为 completed 时直接读回该 run 的 check-run summary。
    """
    g_poll, g_done = uid(), uid()
    u_runs, u_runid, u_status = (uid() for _ in range(3))
    u_jobs, u_jobid, u_check, u_sum = (uid() for _ in range(4))

    actions.append(post_dispatch(BALANCE_WORKFLOW, {}, "余额响应"))
    actions.append(action("is.workflow.actions.delay", {"WFDelayTime": POLL_LEAD}))
    actions.append(repeat_start(g_poll, POLL_MAX))
    actions.append(action("is.workflow.actions.delay", {"WFDelayTime": POLL_INTERVAL}))
    actions.append(get_json(RUNS_URL, u_runs, "运行记录"))
    actions.append(kv("workflow_runs.1.id", u_runid, "运行ID", u_runs, "运行记录"))
    actions.append(kv("workflow_runs.1.status", u_status, "运行状态", u_runs, "运行记录"))
    # WFCondition 4 = is；比较值用标准 WFTextTokenString 文本 token（无附件）。
    # 真机实证：纯字符串 "A" 可显示，纯字符串 "completed" 导入后比较值芯片为空。
    actions.append(cond_start(g_done, u_status, "运行状态", 4, text_token("completed")))
    actions.append(get_json(
        text_with(JOBS_URL + "\ufffc", att_output(u_runid, "运行ID")), u_jobs, "作业列表"))
    actions.append(kv("jobs.1.id", u_jobid, "作业ID", u_jobs, "作业列表"))
    actions.append(get_json(
        text_with(CHECK_RUN_URL + "\ufffc", att_output(u_jobid, "作业ID")), u_check, "检查结果"))
    actions.append(kv("output.summary", u_sum, "积分清单", u_check, "检查结果"))
    actions.append(show_result(text_with("\ufffc", att_output(u_sum, "积分清单"))))
    actions.append(action("is.workflow.actions.exit", {}))
    actions.append(cond_end(g_done))
    actions.append(repeat_end(g_poll))

    # 轮询上限内未命中：明确提示排队/超时，避免静默无返回。
    actions.append(show_result(
        "⏳ 积分查询仍在排队（主签到运行时需排队，通常 10–15 秒完成），请稍后重试"))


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
