import atexit
import base64
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch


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
    def test_daily_notification_hides_claimed_first_buddy(self):
        text = wb.build_bark_summary([self._summary()])
        self.assertNotIn("领取 Buddy", text)
        self.assertNotIn("领取一只 Buddy", text)
        self.assertIn("关注公众号 / 视频号", text)
        self.assertIn("雷达喵", text)
        self.assertIn("今日已派", text)
        self.assertIn("成长任务 1/2", text)

    @patch.object(wb, "AUDIT_ONLY", True)
    def test_audit_notification_keeps_first_buddy(self):
        text = wb.build_bark_summary([self._summary()])
        self.assertIn("领取 Buddy", text)
        self.assertIn("成长任务 2/3", text)

    @patch.object(wb, "AUDIT_ONLY", False)
    def test_summary_counts_match_visible_rows(self):
        text = wb.build_summary([self._summary()])
        self.assertNotIn("领取Buddy", text)
        self.assertIn("成长任务完成 1/2 项", text)
        self.assertIn("雷达喵", text)
        self.assertIn("今日已派", text)

    @patch.object(wb, "AUDIT_ONLY", False)
    def test_only_claimed_first_buddy_becomes_zero_visible_tasks(self):
        sm = self._summary()
        sm["activity_audit"]["growth"] = [sm["activity_audit"]["growth"][-1]]
        text = wb.build_bark_summary([sm])
        self.assertIn("成长任务：当前无下发", text)
        self.assertNotIn("领取 Buddy", text)


if __name__ == "__main__":
    unittest.main()
