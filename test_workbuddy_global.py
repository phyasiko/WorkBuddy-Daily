"""国际版签到脚本的行为回归测试（全部 mock，不访问网络）。"""

import io
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import workbuddy_global as g


class TestGlobalCheckin(unittest.TestCase):
    def test_parse_tokens_json_and_colon(self):
        rows = g._parse_tokens(
            'uid1:AT1:RT1\n{"uid":"uid2","accessToken":"AT2","refreshToken":"RT2"}\n'
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], ("uid1", "AT1", "RT1"))
        self.assertEqual(rows[1], ("uid2", "AT2", "RT2"))

    @patch.object(g, "_credits", return_value=320.5)
    @patch.object(g, "_call")
    def test_already_checked_in_skips_claim(self, call, credits):
        call.return_value = ({"today_checked_in": True, "today_credit": 25,
                              "streak_days": 4}, 200, None, "AT1", "RT1")
        r = g.run_account(1, "uid1", "AT1", "RT1")
        self.assertTrue(r["ok"])
        self.assertIn("今日已签到", r["text"])
        self.assertIn("+25 积分", r["text"])
        self.assertIn("余额 320.50", r["text"])
        self.assertEqual(call.call_count, 1)
        self.assertEqual(call.call_args[0][0], g.EP_STATUS)

    @patch.object(g, "_credits", return_value=None)
    @patch.object(g, "_call")
    def test_audit_only_does_not_claim(self, call, credits):
        call.return_value = ({"today_checked_in": False, "streak_days": 3},
                             200, None, "AT1", "RT1")
        r = g.run_account(1, "uid1", "AT1", "RT1", audit_only=True)
        self.assertTrue(r["ok"])
        self.assertIn("体检模式，不执行", r["text"])
        self.assertEqual(call.call_count, 1)
        self.assertEqual(call.call_args[0][0], g.EP_STATUS)

    @patch.object(g, "_credits", return_value=None)
    @patch.object(g, "_call")
    def test_checkin_claims_and_reads_back(self, call, credits):
        call.side_effect = [
            ({"today_checked_in": False}, 200, None, "AT1", "RT1"),
            ({"success": True}, 200, None, "AT1", "RT1"),
            ({"today_checked_in": True, "today_credit": 50, "streak_days": 7},
             200, None, "AT1", "RT1"),
        ]
        r = g.run_account(1, "uid1", "AT1", "RT1")
        self.assertTrue(r["ok"])
        self.assertIn("签到成功", r["text"])
        self.assertIn("连签 7 天", r["text"])
        self.assertEqual([c[0][0] for c in call.call_args_list],
                         [g.EP_STATUS, g.EP_CHECKIN, g.EP_STATUS])

    @patch.object(g, "_post")
    def test_401_refreshes_once_and_retries(self, post):
        post.side_effect = [
            (None, 401, "业务错误 code=401"),
            ({"accessToken": "AT_NEW", "refreshToken": "RT_NEW"}, 200, None),
            ({"today_checked_in": True, "today_credit": 25, "streak_days": 2},
             200, None),
        ]
        data, status, err, at, rt = g._call(g.EP_STATUS, "uid1", "AT_OLD", "RT_OLD")
        self.assertIsNone(err)
        self.assertEqual(at, "AT_NEW")
        self.assertEqual(rt, "RT_NEW")
        self.assertTrue(data["today_checked_in"])
        self.assertEqual(post.call_count, 3)

    @patch.object(g, "_bark", return_value=True)
    @patch.object(g, "run_account")
    def test_main_no_credentials_skips_cleanly(self, run_account, bark):
        with patch.dict(os.environ, {"WORKBUDDY_GLOBAL_TOKEN": ""}, clear=False):
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(g.main(), 0)
        self.assertIn("跳过国际版签到", buf.getvalue())
        run_account.assert_not_called()
        bark.assert_not_called()

    def test_collect_env_tokens_separate_secrets_and_dedup(self):
        names = ["WORKBUDDY_GLOBAL_TOKEN"] + [
            "WORKBUDDY_GLOBAL_TOKEN_%d" % i for i in range(1, 11)]
        env = {k: "" for k in names}
        env.update({
            "WORKBUDDY_GLOBAL_TOKEN": "uid1:AT1:RT1\nuid2:AT2_OLD:RT2_OLD",
            "WORKBUDDY_GLOBAL_TOKEN_2": "uid2:AT2_NEW:RT2_NEW",
            "WORKBUDDY_GLOBAL_TOKEN_3": "uid3:AT3:RT3",
        })
        with patch.dict(os.environ, env, clear=False):
            rows = g._collect_env_tokens()
        self.assertEqual([uid for uid, _, _ in rows], ["uid2", "uid3", "uid1"])
        self.assertEqual(rows[0][1], "AT2_NEW")

    @patch.object(g, "_bark", return_value=True)
    @patch.object(g, "run_account")
    def test_main_multiple_accounts_audit_only(self, run_account, bark):
        run_account.side_effect = [
            {"tag": "国际版账号1", "ok": True, "text": "国际版账号1：今日未签到（体检模式，不执行）"},
            {"tag": "国际版账号2", "ok": True, "text": "国际版账号2：今日已签到 · +25 积分"},
        ]
        raw = "uid1:AT_GOOGLE:RT_GOOGLE\nuid2:AT_GITHUB:RT_GITHUB"
        with patch.dict(os.environ, {"WORKBUDDY_GLOBAL_TOKEN": raw,
                                     "WORKBUDDY_GLOBAL_AUDIT_ONLY": "true"}, clear=False):
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(g.main(), 0)
        out = buf.getvalue()
        self.assertNotIn("AT_GOOGLE", out)
        self.assertNotIn("AT_GITHUB", out)
        self.assertIn("国际版账号1", out)
        self.assertIn("国际版账号2", out)
        self.assertTrue(all(c.kwargs.get("audit_only") is True
                            for c in run_account.call_args_list))
        bark.assert_called_once()

    @patch.object(g, "_bark", return_value=True)
    @patch.object(g, "run_account")
    def test_main_prints_no_secret(self, run_account, bark):
        run_account.return_value = {"tag": "国际版账号1", "ok": True,
                                    "text": "国际版账号1：签到成功 · +25 积分"}
        secret = "uid1:AT_SECRET_VALUE:RT_SECRET_VALUE"
        with patch.dict(os.environ, {"WORKBUDDY_GLOBAL_TOKEN": secret}, clear=False):
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(g.main(), 0)
        out = buf.getvalue()
        self.assertNotIn("AT_SECRET_VALUE", out)
        self.assertNotIn("RT_SECRET_VALUE", out)
        self.assertIn("签到成功", out)


if __name__ == "__main__":
    unittest.main()
