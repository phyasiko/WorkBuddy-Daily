import atexit
import base64
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

_TEST_STATE = tempfile.mkdtemp(prefix="workbuddy-test-state-")
atexit.register(shutil.rmtree, _TEST_STATE, True)
os.environ["WORKBUDDY_STATE_DIR"] = _TEST_STATE
os.environ["WORKBUDDY_DESKTOP_VERSION_AUTO"] = "0"
_FAKE_CLAIMS = {"typ": "Bearer", "sub": "test-user", "preferred_username": "test"}
_FAKE_PAYLOAD = base64.urlsafe_b64encode(
    json.dumps(_FAKE_CLAIMS).encode("utf-8")
).decode("ascii").rstrip("=")
os.environ["WORKBUDDY_REFRESH_TOKEN"] = "test." + _FAKE_PAYLOAD + ".test"

import workbuddy_daily as wb


def _row(code, status, current, target=1, **extra):
    row = {
        "task_code": code,
        "title": wb.TASK_NAME_CN.get(code, code),
        "accept_status": status,
        "progress": {"current": current, "target": target},
        "locked": False,
    }
    row.update(extra)
    return row


class TaskStateTests(unittest.TestCase):
    def test_completed_and_claimed_states_are_normalized(self):
        self.assertEqual(wb._task_state_of(_row("x", " CLAIMED ", 1)), "已领奖")
        self.assertEqual(wb._task_state_of(_row("x", "accepted", 1, claimed=True)), "已领奖")
        self.assertEqual(wb._task_state_of(_row("x", "completed", 1)), "已达标待领")
        self.assertEqual(wb._task_state_of(_row("x", "accepted", "1", "1")), "已达标待领")
        self.assertEqual(wb._task_state_of(_row("x", "accepted", 0)), "进行中")
        self.assertEqual(wb._task_state_of(_row("x", "accepted", 1, locked=True)), "未解锁")

    def test_merge_prefers_more_complete_source(self):
        desktop = _row("wb_finder_follow", "accepted", 0)
        mp = _row("wb_finder_follow", "claimed", 1)
        merged = wb._merge_growth_task_rows([desktop, mp])
        self.assertEqual(len(merged), 1)
        self.assertEqual(wb._task_state_of(merged[0]), "已领奖")


class NotificationTests(unittest.TestCase):
    def _summary(self):
        return {
            "idx": 1,
            "done": 2,
            "total": 3,
            "rest": ["wb_finder_follow"],
            "checked_in": True,
            "checkin_streak": 5,
            "credits_before": 100,
            "credits_after": 109,
            "level": 2,
            "energy": 3,
            "buddy": {"name": "雷达喵"},
            "travel_state": {"state": "idle", "daily_limit_reached": True},
            "activity_audit": {
                "growth": [
                    {"code": "wb_finder_follow", "title": "关注公众号 / 视频号",
                     "cur": 0, "target": 1, "state": "进行中", "manual": True},
                    {"code": "Buddy_APP_Click", "title": "体验发现应用",
                     "cur": 1, "target": 1, "state": "已领奖", "manual": False},
                    {"code": "first_buddy", "title": "领取一只 Buddy",
                     "cur": 1, "target": 1, "state": "已领奖", "manual": False},
                ],
                "summary": {},
                "checkin": {"today_checked_in": True, "streak_days": 5},
            },
        }

    @patch.object(wb, "AUDIT_ONLY", False)
    def test_daily_notification_hides_all_onetime_tasks(self):
        sm = self._summary()
        sm["ops_skip"] = ["抽奖: 无次数", "盲盒: 能量不足"]
        text = wb.build_bark_summary([sm])
        for hidden in ("领取 Buddy", "领取一只 Buddy", "关注公众号 / 视频号",
                       "体验发现应用", "当前无下发", "本轮跳过", "需人工"):
            self.assertNotIn(hidden, text)
        for kept in ("已签到", "连签 5 天", "积分 109 (+9)"):
            self.assertIn(kept, text)

    @patch.object(wb, "AUDIT_ONLY", True)
    def test_audit_notification_uses_same_concise_format(self):
        sm = self._summary()
        sm["credits_expiry"] = "⏰ 01-03 到期 60 分（3 天后）"
        sm["activity_audit"]["retired"] = ["星巴克协作"]
        text = wb.build_bark_summary([sm])
        for hidden in ("领取 Buddy", "关注公众号 / 视频号", "成长任务",
                       "已下线活动", "星巴克协作", "Lv.", "雷达喵", "待办"):
            self.assertNotIn(hidden, text)
        self.assertIn("账号 1：", text)
        self.assertIn("已签到", text)
        self.assertIn("积分 01-03 到期 · 60 分（3 天后）", text)

    @patch.object(wb, "AUDIT_ONLY", False)
    def test_summary_is_concise_and_filtered(self):
        sm = self._summary()
        sm["ops_skip"] = ["抽奖: 无次数"]
        sm["source_counts"] = {"desktop": 3, "mp": 3}
        sm["streak"] = "0"
        text = wb.build_summary([sm])
        for hidden in ("领取Buddy", "关注公众号", "体验发现应用",
                       "🧭 任务行", "本轮跳过", "活跃连签=0 属正常", "成长任务完成"):
            self.assertNotIn(hidden, text)
        self.assertIn("雷达喵", text)
        self.assertIn("今日已派", text)

    @patch.object(wb, "AUDIT_ONLY", False)
    def test_pending_task_not_in_bark_notification(self):
        sm = self._summary()
        sm["activity_audit"]["growth"] = [
            {"code": "future_task", "title": "新上线任务",
             "cur": 0, "target": 1, "state": "进行中", "manual": False},
        ]
        text = wb.build_bark_summary([sm])
        self.assertNotIn("新上线任务", text)
        self.assertNotIn("待办", text)

    @patch.object(wb, "AUDIT_ONLY", False)
    def test_only_onetime_tasks_produce_no_growth_block(self):
        sm = self._summary()
        sm["activity_audit"]["growth"] = [sm["activity_audit"]["growth"][-1]]
        text = wb.build_bark_summary([sm])
        self.assertNotIn("待办", text)
        self.assertNotIn("当前无下发", text)
        self.assertNotIn("领取 Buddy", text)

    @patch.object(wb, "AUDIT_ONLY", False)
    def test_multi_account_summary_uses_divider(self):
        sm1, sm2 = self._summary(), self._summary()
        sm2["idx"] = 2
        sm2["credits_after"] = 101
        text = wb.build_bark_summary([sm1, sm2])
        self.assertIn("账号 1：", text)
        self.assertIn("账号 2：", text)
        self.assertIn(wb.DIVIDER, text)
        self.assertNotIn("━━", text)

    def test_expiry_line_format(self):
        self.assertEqual(
            wb._bark_expiry_line("⏰ 01-03 到期 60 分（3 天后）"),
            "积分 01-03 到期 · 60 分（3 天后）")
        self.assertEqual(
            wb._bark_expiry_line("01-15 月包清零 224.27 分（15 天后）"),
            "月包 01-15 清零 · 224.27 分（15 天后）")

    def test_bark_title_uses_flag(self):
        self.assertEqual(wb.build_bark_title([self._summary()]),
                         "🌏 WorkBuddy 国内版")

    @patch.object(wb, "AUDIT_ONLY", False)
    def test_notify_only_uses_bark(self):
        sm = self._summary()
        with patch.dict(os.environ, {"WORKBUDDY_NOTIFY": "always"}, clear=False), \
             patch.object(wb, "_bark_notify", return_value=True) as bark:
            wb._notify_or_skip([sm])
        bark.assert_called_once_with("🌏 WorkBuddy 国内版", wb.build_bark_summary([sm]))
        for removed in ("send_notify", "send_notify_all", "_wxpusher_notify",
                        "_serverchan_notify", "_wecom_notify", "_dingtalk_notify", "_ql_notify"):
            self.assertFalse(hasattr(wb, removed), removed)


if __name__ == "__main__":
    unittest.main()
