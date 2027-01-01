#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成合并版 iOS 快捷指令（未签名 binary plist）：WorkBuddy 菜单。

运行后「从菜单中选取」：
  - 查看积分：POST 触发独立只读余额工作流 → 轮询其运行记录 → 读取对应
    check run 的 output.summary 弹窗显示；不写仓库文件、不推 Bark。
  - 请求签到：POST 触发主签到工作流（国内 → 国际）→ 弹窗提示已触发。

PAT 只保存在手机本机，仅需 Fine-grained「Actions: Read and write」。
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
RUNS_URL = API_BASE + "/actions/workflows/workbuddy-balance.yml/runs?per_page=1"
JOBS_URL = API_BASE + "/actions/runs/"
CHECK_RUN_URL = API_BASE + "/check-runs/"
USER_AGENT = "Shortcut-WorkBuddy-Daily"
POLL_INTERVAL = 3         # 每轮等待秒数
POLL_MAX = 15             # 最多轮询 15 轮（45 秒上限）
PAT_ACTION_INDEX = 1      # WFWorkflowActions 里 PAT「文本」动作的下标
PAT_VAR_NAME = "WorkBuddyPAT"       # 命名变量：全快捷指令扁平可见
OLD_RUN_VAR = "WorkBuddyOldRun"     # 触发前最新一次余额查询的 run id
RUN_ID_VAR = "WorkBuddyRunId"       # 本次余额查询的 run id
JOB_ID_VAR = "WorkBuddyJobId"       # 本次余额查询的 check run id
CHECKIN_WORKFLOW = "461994642"
BALANCE_WORKFLOW = "workbuddy-balance.yml"
MENU_ITEMS = ["查看积分", "请求签到"]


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


def att_named(name):
    """命名变量附件：作用域覆盖整个快捷指令，不受 Choose from Menu 分支边界影响。"""
    return {"Type": "Variable", "VariableName": name, "Aggrandizements": []}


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
        ("Authorization", text_with("Bearer \ufffc", att_named(PAT_VAR_NAME))),
        ("Accept", "application/vnd.github+json"),
        ("X-GitHub-Api-Version", "2022-11-28"),
        ("Cache-Control", "no-cache"),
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
    """GET JSON；url 可为静态字符串或带 U+FFFC 命名变量的 WFTextTokenString。"""
    return action("is.workflow.actions.downloadurl", {
        "WFURL": url,
        "WFHTTPMethod": "GET",
        "WFHTTPHeaders": auth_headers(),
        "UUID": u_out,
        "CustomOutputName": out_name,
    })


def kv(key_path, u_out=None, out_name=None):
    """从上游 JSON 输出按点号路径取值，如 workflow_runs.0.id。"""
    params = {"WFGetDictionaryValueType": "Value", "WFDictionaryKey": key_path}
    if u_out:
        params["UUID"] = u_out
        params["CustomOutputName"] = out_name
    return action("is.workflow.actions.getvalueforkey", params)


def set_var(name):
    return action("is.workflow.actions.setvariable", {"WFVariableName": name})


def cond_start(gid, condition, u_in, in_name, compare=None):
    params = {
        "GroupingIdentifier": gid,
        "WFControlFlowMode": 0,
        "WFCondition": condition,
        "WFInput": {"Value": att_output(u_in, in_name),
                    "WFSerializationType": "WFTextTokenAttachment"},
    }
    if compare is not None:
        params["WFConditionalActionString"] = compare
    return action("is.workflow.actions.conditional", params)


def cond_mid(gid):
    return action("is.workflow.actions.conditional", {
        "GroupingIdentifier": gid, "WFControlFlowMode": 1,
    })


def cond_end(gid):
    return action("is.workflow.actions.conditional", {
        "GroupingIdentifier": gid, "WFControlFlowMode": 2,
    })


def show_result(text):
    return action("is.workflow.actions.showresult", {"Text": text})


def build_balance_branch(actions):
    """「查看积分」分支：零仓库写入，经 check run output.summary 读回。"""
    g_poll, g_done, g_new, g_any = uid(), uid(), uid(), uid()
    u_base, u_runs, u_runid, u_status = uid(), uid(), uid(), uid()
    u_jobs, u_jobid, u_check, u_sum = uid(), uid(), uid(), uid()

    # 1. 记录触发前最新一次余额查询的 run id，作为「新 run 已产生」的基线。
    actions.append(get_json(RUNS_URL, u_base, "基线运行"))
    actions.append(kv("workflow_runs.0.id"))
    actions.append(set_var(OLD_RUN_VAR))

    # 2. 触发独立只读余额工作流。
    actions.append(post_dispatch(BALANCE_WORKFLOW, {}, "余额响应"))

    # 3. 每 3 秒轮询，直到出现新 run 且状态为 completed。
    actions.append(action("is.workflow.actions.repeat.count", {
        "GroupingIdentifier": g_poll,
        "WFControlFlowMode": 0,
        "WFRepeatCount": POLL_MAX,
    }))
    actions.append(action("is.workflow.actions.delay", {"WFDelayTime": POLL_INTERVAL}))
    actions.append(get_json(RUNS_URL, u_runs, "运行记录"))
    actions.append(kv("workflow_runs.0.id", u_runid, "运行ID"))
    actions.append(set_var(RUN_ID_VAR))
    actions.append(kv("workflow_runs.0.status", u_status, "运行状态"))
    actions.append(cond_start(g_done, "Equals", u_status, "运行状态", "completed"))
    actions.append(cond_start(g_new, "Does Not Equal", u_runid, "运行ID",
                              text_with("\ufffc", att_named(OLD_RUN_VAR))))
    actions.append(action("is.workflow.actions.exit", {}))
    actions.append(cond_end(g_new))
    actions.append(cond_end(g_done))
    actions.append(action("is.workflow.actions.repeat.count", {
        "GroupingIdentifier": g_poll, "WFControlFlowMode": 2,
    }))

    # 4. 由本次 run id 找 check run，读回 output.summary 并弹窗。
    actions.append(get_json(
        text_with(JOBS_URL + "\ufffc", att_named(RUN_ID_VAR)), u_jobs, "作业列表"))
    actions.append(kv("jobs.0.id", u_jobid, "作业ID"))
    actions.append(set_var(JOB_ID_VAR))
    actions.append(get_json(
        text_with(CHECK_RUN_URL + "\ufffc", att_named(JOB_ID_VAR)), u_check, "检查结果"))
    actions.append(kv("output.summary", u_sum, "积分清单"))
    actions.append(cond_start(g_any, "Has Any Value", u_sum, "积分清单"))
    actions.append(show_result(text_with("\ufffc", att_output(u_sum, "积分清单"))))
    actions.append(cond_mid(g_any))
    actions.append(show_result("⏳ WorkBuddy 签到任务运行中或查询超时，请稍后重试"))
    actions.append(cond_end(g_any))


def build_shortcut():
    g_menu = uid()
    actions = [
        action("is.workflow.actions.comment", {
            "WFCommentActionText":
                "WorkBuddy 菜单：查看积分（只读，不写仓库、不发 Bark）/ 请求签到（触发主工作流）"
        }),
        action("is.workflow.actions.gettext", {
            "WFTextActionText": "在这里填你的 GitHub PAT",
            "UUID": uid(),
            "CustomOutputName": "PAT",
        }),
        # 命名变量在整个快捷指令内扁平可见，避免菜单分支内跨块引用 Magic Variable。
        set_var(PAT_VAR_NAME),
        action("is.workflow.actions.choosefrommenu", {
            "GroupingIdentifier": g_menu,
            "WFControlFlowMode": 0,
            "WFMenuPrompt": "WorkBuddy",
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
            "Text": "填入你的 GitHub PAT（Fine-grained，本仓库 Actions: Read and write）",
        }],
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowName": "WorkBuddy",
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowTypes": [],
    }


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "WorkBuddy.shortcut")
    with open(path, "wb") as f:
        f.write(plistlib.dumps(build_shortcut(), fmt=plistlib.FMT_BINARY))
    print("written:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
