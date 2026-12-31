"""国际版签到脚本的行为回归测试（全部 mock，不访问网络、不写仓库文件）。"""

import base64
import datetime
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import workbuddy_global as g
import workbuddy_global_login as gl
import wb_common

empty_resource = {"balance": None, "expiry": [], "has_data": False}


class TestGlobalCheckin(unittest.TestCase):
    def test_parse_tokens_json_and_colon(self):
        rows = g._parse_tokens(
            'uid1:AT1:RT1\n{"uid":"uid2","accessToken":"AT2","refreshToken":"RT2","provider":"github"}\n'
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], ("uid1", "AT1", "RT1", ""))
        self.assertEqual(rows[1], ("uid2", "AT2", "RT2", "github"))

    @patch.object(g, "bark_notify", return_value=True)
    @patch.object(g, "_save_pool", return_value=True)
    @patch.object(g, "_load_pool", return_value=[])
    @patch.object(g, "_resource", return_value={"balance": 320.5, "expiry": [], "has_data": True})
    @patch.object(g, "_call")
    def test_already_checked_in_skips_claim(self, call, resource, pool, save, bark):
        call.return_value = ({"today_checked_in": True, "today_credit": 25,
                              "streak_days": 4}, 200, None, "AT1", "RT1")
        r = g.run_account(1, "uid1", "AT1", "RT1")
        self.assertTrue(r["ok"])
        self.assertIn("已签到 · 连签 4 天 · 积分 320.5", r["text"])
        self.assertNotIn("(+", r["text"])
        self.assertIn("积分无到期记录", r["text"])
        self.assertEqual(call.call_count, 1)
        self.assertEqual(call.call_args[0][0], g.EP_STATUS)

    @patch.object(g, "_resource", return_value=empty_resource)
    @patch.object(g, "_call")
    def test_audit_only_does_not_claim(self, call, resource):
        call.return_value = ({"today_checked_in": False, "streak_days": 3},
                             200, None, "AT1", "RT1")
        r = g.run_account(1, "uid1", "AT1", "RT1", audit_only=True)
        self.assertTrue(r["ok"])
        self.assertIn("未签到（体检模式）", r["text"])
        self.assertEqual(call.call_count, 1)
        self.assertEqual(call.call_args[0][0], g.EP_STATUS)

    @patch.object(g, "_resource")
    @patch.object(g, "_call")
    def test_checkin_claims_and_reads_back(self, call, resource):
        call.side_effect = [
            ({"today_checked_in": False}, 200, None, "AT1", "RT1"),
            ({"success": True}, 200, None, "AT1", "RT1"),
            ({"today_checked_in": True, "today_credit": 25, "streak_days": 7},
             200, None, "AT1", "RT1"),
        ]
        resource.side_effect = [
            {"balance": 300, "expiry": [], "has_data": True},
            {"balance": 350, "expiry": [], "has_data": True},
        ]
        r = g.run_account(1, "uid1", "AT1", "RT1")
        self.assertTrue(r["ok"])
        self.assertIn("已签到 · 连签 7 天 · 积分 350 (+50)", r["text"])
        self.assertIn("连签 7 天", r["text"])
        self.assertEqual([c[0][0] for c in call.call_args_list],
                         [g.EP_STATUS, g.EP_CHECKIN, g.EP_STATUS])

    @patch.object(g, "_resource")
    @patch.object(g, "_call")
    def test_repeat_run_after_checkin_shows_no_gain(self, call, resource):
        """首次签到显示本次入账，重复运行即使 today_credit 仍为 25 也不再显示 (+N)。"""
        call.side_effect = [
            ({"today_checked_in": False}, 200, None, "AT1", "RT1"),
            ({"success": True}, 200, None, "AT1", "RT1"),
            ({"today_checked_in": True, "today_credit": 25, "streak_days": 2},
             200, None, "AT1", "RT1"),
            ({"today_checked_in": True, "today_credit": 25, "streak_days": 2},
             200, None, "AT1", "RT1"),
        ]
        resource.side_effect = [
            {"balance": 375, "expiry": [], "has_data": True},
            {"balance": 400, "expiry": [], "has_data": True},
            {"balance": 400, "expiry": [], "has_data": True},
        ]
        first = g.run_account(1, "uid1", "AT1", "RT1")
        call.reset_mock()
        second = g.run_account(1, "uid1", "AT1", "RT1")
        self.assertIn("积分 400 (+25)", first["text"])
        self.assertIn("已签到 · 连签 2 天 · 积分 400", second["text"])
        self.assertNotIn("(+", second["text"])
        # 已签到时只查状态，不调用签到接口
        self.assertEqual([c[0][0] for c in call.call_args_list], [g.EP_STATUS])

    @patch.object(g, "_resource")
    @patch.object(g, "_call")
    def test_checkin_no_gain_when_balance_unchanged(self, call, resource):
        """只按余额差显示增量：即使 today_credit 为 25，余额未涨也不显示 (+N)。"""
        call.side_effect = [
            ({"today_checked_in": False}, 200, None, "AT1", "RT1"),
            ({"success": True}, 200, None, "AT1", "RT1"),
            ({"today_checked_in": True, "today_credit": 25, "streak_days": 1},
             200, None, "AT1", "RT1"),
        ]
        resource.side_effect = [
            {"balance": 375, "expiry": [], "has_data": True},
            {"balance": 375, "expiry": [], "has_data": True},
        ]
        r = g.run_account(1, "uid1", "AT1", "RT1")
        self.assertIn("已签到 · 连签 1 天 · 积分 375", r["text"])
        self.assertNotIn("(+", r["text"])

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

    @patch.object(g, "bark_notify", return_value=True)
    @patch.object(g, "run_account")
    def test_main_no_credentials_skips_cleanly(self, run_account, bark):
        with patch.dict(os.environ, {"WORKBUDDY_GLOBAL_TOKEN": ""}, clear=False), \
             patch.object(g, "_load_pool", return_value=[]):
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
        self.assertEqual([x["uid"] for x in rows], ["uid2", "uid3", "uid1"])
        self.assertEqual(rows[0]["access_token"], "AT2_NEW")

    def test_merge_accounts_keeps_pool_fallback(self):
        env = [{"uid": "u1", "access_token": "AT_NEW", "refresh_token": "RT_NEW"}]
        pool = [{"uid": "u1", "access_token": "AT_OLD", "refresh_token": "RT_OLD"},
                {"uid": "u2", "access_token": "AT2", "refresh_token": "RT2"}]
        merged = g._merge_accounts(env, pool)
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0]["fallback"], ("u1", "AT_OLD", "RT_OLD"))
        self.assertEqual(merged[1]["uid"], "u2")

    @patch.object(g, "_resource", return_value=empty_resource)
    @patch.object(g, "_call")
    def test_401_falls_back_to_pool_entry(self, call, resource):
        call.side_effect = [
            (None, 401, "令牌刷新失败", "AT_BAD", "RT_BAD"),
            ({"today_checked_in": True, "today_credit": 25, "streak_days": 1},
             200, None, "AT_POOL", "RT_POOL"),
        ]
        r = g.run_account(1, "u1", "AT_BAD", "RT_BAD",
                          fallback=("u1", "AT_POOL", "RT_POOL"))
        self.assertTrue(r["ok"])
        self.assertEqual(r["updated"]["access_token"], "AT_POOL")

    @patch.object(g, "bark_notify", return_value=True)
    @patch.object(g, "_save_pool", return_value=True)
    @patch.object(g, "_load_pool", return_value=[])
    @patch.object(g, "run_account")
    def test_main_multiple_accounts_audit_only(self, run_account, pool, save, bark):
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

    @patch.object(g, "bark_notify", return_value=True)
    @patch.object(g, "_save_pool", return_value=True)
    @patch.object(g, "_load_pool", return_value=[])
    @patch.object(g, "run_account")
    def test_main_prints_no_secret(self, run_account, pool, save, bark):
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

    def test_parse_tokens_tolerant_formats(self):
        raw = (
            'WORKBUDDY_GLOBAL_TOKEN=u1:AT1:RT1\n'
            'u2：Bearer AT2：RT2\n'
            '{"uid":"u3","accessToken":"AT3","refreshToken":"RT3"}\n'
        )
        rows = g._parse_tokens(raw)
        self.assertEqual([r[0] for r in rows], ["u1", "u2", "u3"])
        self.assertEqual([r[1] for r in rows], ["AT1", "AT2", "AT3"])
        self.assertEqual([r[2] for r in rows], ["RT1", "RT2", "RT3"])
        multi = '{\n  "uid": "u4",\n  "accessToken": "AT4",\n  "refreshToken": "RT4"\n}'
        self.assertEqual(g._parse_tokens(multi), [("u4", "AT4", "RT4", "")])
        at = "A" * 40
        rt = "R" * 40
        self.assertEqual(g._parse_tokens(at + ":" + rt), [("", at, rt, "")])

    def test_diagnose_secrets_shows_no_value(self):
        with patch.dict(os.environ, {"WORKBUDDY_GLOBAL_TOKEN_2": "u1:BADVALUE123456789"}, clear=False):
            buf = io.StringIO()
            with redirect_stdout(buf):
                g._diagnose_secrets()
        out = buf.getvalue()
        self.assertIn("WORKBUDDY_GLOBAL_TOKEN_2", out)
        self.assertIn("冒号分段=2", out)
        self.assertNotIn("BADVALUE123456789", out)
        self.assertNotIn("u1:BADVALUE", out)

    def test_two_accounts_same_jwt_header_are_not_deduped(self):
        """两段 AT:RT 且 JWT 公共头相同时，仍须识别为两个账号。"""
        header = "eyJhbGciOiJSUzI1NiIsImtpZCI6Im15Zk"
        at1, rt1 = header + "_USER_ONE", "RT_ONE_LONG_ENOUGH_123456"
        at2, rt2 = header + "_USER_TWO", "RT_TWO_LONG_ENOUGH_123456"
        env = {"WORKBUDDY_GLOBAL_TOKEN": at1 + ":" + rt1,
               "WORKBUDDY_GLOBAL_TOKEN_2": at2 + ":" + rt2}
        with patch.dict(os.environ, env, clear=False):
            rows = g._collect_env_tokens()
        self.assertEqual(len(rows), 2)
        self.assertNotEqual(g._acc_key(rows[0]), g._acc_key(rows[1]))

    def test_login_provider_detection(self):
        self.assertEqual(gl._detect_provider({"provider": "google"}), "google")
        self.assertEqual(gl._detect_provider({}, {"authProvider": "GITHUB"}), "github")
        self.assertEqual(gl._detect_provider({}, {}, {"loginType": "oauth_google"}), "google")
        self.assertEqual(gl._detect_provider({}, {}, {}), "")

    def test_login_rejects_mismatched_provider(self):
        with patch.object(gl, "_post", side_effect=[
                (200, {"code": 0, "data": {"state": "S", "authUrl": "https://example.invalid/login"}}),
                (200, {"code": 0})]), \
             patch.object(gl, "_get", side_effect=[
                (200, {"code": 0, "data": {"access_token": "AT_FAKE", "refresh_token": "RT_FAKE"}}),
                (200, {"code": 0, "data": {"uid": "u_fake", "provider": "github"}})]), \
             patch.object(sys, "argv", ["x", "--provider", "google"]):
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(gl.main(), 1)
        out = buf.getvalue()
        self.assertIn("与本次选择的「Google 账号」不符", out)
        self.assertNotIn("AT_FAKE", out)

    def test_parse_tokens_handles_empty_uid_prefix(self):
        at, rt = "AT_" + "A" * 40, "RT_" + "R" * 40
        rows = g._parse_tokens(":" + at + ":" + rt)
        self.assertEqual(rows, [("", at, rt, "")])

    def test_jwt_sub_extracts_uid(self):
        seg = base64.urlsafe_b64encode(
            json.dumps({"sub": "u_from_jwt"}).encode("utf-8")).decode("ascii").rstrip("=")
        self.assertEqual(gl._jwt_sub("hdr." + seg + ".sig"), "u_from_jwt")
        self.assertEqual(gl._jwt_sub("not-a-jwt"), "")

    def test_login_output_greens_secret_and_uses_jwt_uid(self):
        class TTYStringIO(io.StringIO):
            def isatty(self):
                return True

        seg = base64.urlsafe_b64encode(
            json.dumps({"sub": "u_from_jwt"}).encode("utf-8")).decode("ascii").rstrip("=")
        fake_at = "hdr." + seg + ".sig"
        buf = TTYStringIO()
        with patch.object(gl, "_post", side_effect=[
                (200, {"code": 0, "data": {"state": "S", "authUrl": "https://example.invalid/login"}}),
                (200, {"code": 0})]), \
             patch.object(gl, "_get", side_effect=[
                (200, {"code": 0, "data": {"access_token": fake_at, "refresh_token": "RT_FAKE"}}),
                (200, {"code": 0, "data": {}})]), \
             patch.object(sys, "argv", ["x", "--provider", "github"]), \
             patch("sys.stdout", buf):
            self.assertEqual(gl.main(), 0)
        out = buf.getvalue()
        self.assertIn("\033[32mWORKBUDDY_GLOBAL_TOKEN_2\033[0m", out)
        self.assertIn("\033[32mu_from_jwt:" + fake_at + ":RT_FAKE\033[0m", out)
        self.assertNotIn("\033[32m:", out)

    def test_pool_save_load_and_encryption_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            plain = os.path.join(d, "wb_intl_tokens.json")
            enc = os.path.join(d, "wb_intl_tokens.json.enc")
            accounts = [{"uid": "u1", "access_token": "AT_X", "refresh_token": "RT_X",
                         "provider": "github"}]
            with patch.object(g, "POOL_FILE", plain):
                self.assertTrue(g._save_pool(accounts))
                self.assertEqual(g._load_pool(), accounts)
                self.assertEqual(os.stat(plain).st_mode & 0o777, 0o600)
            self.assertTrue(wb_common.encrypt_store(plain, enc, "test-key-123"))
            with open(enc, "rb") as f:
                self.assertNotIn("AT_X", f.read().decode("latin-1"))
            os.remove(plain)
            self.assertTrue(wb_common.decrypt_store(enc, plain, "test-key-123"))
            with patch.object(g, "POOL_FILE", plain):
                self.assertEqual(g._load_pool(), accounts)


    @patch.object(g, "_call")
    def test_resource_parses_balance_and_expiry(self, call):
        payload = {"Response": {"Data": {"Accounts": [
            {"CapacityType": 4, "CycleCapacityRemainPrecise": 284.27,
             "CycleEndTime": "2027-01-15 23:59:59", "DeductionEndTime": "2027-02-15 23:59:59"},
            {"CapacityType": 1, "CapacityRemainPrecise": 100,
             "ExpiredTime": "2027-01-05 12:00:00"},
            {"CapacityType": 1, "CapacityRemain": 0, "ExpiredTime": "2027-01-01 00:00:00"},
        ]}}}
        call.return_value = (payload, 200, None, "AT1", "RT1")
        res = g._resource("u1", "AT1", "RT1")
        self.assertEqual(res["balance"], 384.27)
        self.assertEqual(len(res["expiry"]), 2)
        self.assertEqual(res["expiry"][0][0].strftime("%Y-%m-%d"), "2027-01-05")
        self.assertFalse(res["expiry"][0][2])
        self.assertTrue(res["expiry"][1][2])

    def test_expiry_line_format(self):
        now = datetime.datetime(2026, 12, 31, 8, 0, 0)
        soon = {"balance": 100,
                "expiry": [(datetime.datetime(2027, 1, 3, 0, 0, 0), 100, False)],
                "has_data": True}
        self.assertEqual(g._expiry_line(soon, now), "积分 01-03 到期 · 100 分（3 天后）")
        later = {"balance": 100,
                 "expiry": [(datetime.datetime(2027, 3, 1, 0, 0, 0), 100, False)],
                 "has_data": True}
        self.assertEqual(g._expiry_line(later, now), "积分 03-01 到期 · 100 分（60 天后）")
        monthly = {"balance": 200,
                   "expiry": [(datetime.datetime(2027, 1, 3, 0, 0, 0), 200, True)],
                   "has_data": True}
        self.assertEqual(g._expiry_line(monthly, now), "月包 01-03 清零 · 200 分（3 天后）")
        self.assertEqual(g._expiry_line({}, now), "积分到期信息未提供")
        self.assertEqual(g._expiry_line({"has_data": True, "expiry": []}, now),
                         "积分无到期记录")

    def test_build_notification_multiple_accounts(self):
        results = [
            {"ok": True, "balance": 284.27, "checked_in": True,
             "lines": ["已签到 · 连签 2 天 · 积分 284.27 (+25)",
                       "积分 03-01 到期 · 100 分（60 天后）"]},
            {"ok": True, "balance": 101.79, "checked_in": True,
             "lines": ["已签到 · 连签 2 天 · 积分 101.79 (+25)",
                       "积分 01-03 到期 · 60 分（3 天后）"]},
        ]
        title, subtitle, body = g.build_notification(results)
        self.assertEqual(title, "🌍 WorkBuddy 国际版")
        self.assertEqual(subtitle, "")
        self.assertEqual(body, "\n".join([
            "账号 1：", "已签到 · 连签 2 天 · 积分 284.27 (+25)",
            "积分 03-01 到期 · 100 分（60 天后）",
            "- - - - - - - - - - - - - - - - - - - - - - - - -",
            "账号 2：", "已签到 · 连签 2 天 · 积分 101.79 (+25)",
            "积分 01-03 到期 · 60 分（3 天后）"]))
        self.assertEqual(g.build_notification(results, audit_only=True)[0],
                         "🌍 WorkBuddy 国际版")

    @patch.object(g.time, "sleep")
    @patch.object(g._SESSION, "post")
    def test_post_retries_5xx_but_not_4xx(self, post, sleep):
        ok = type("R", (), {"status_code": 200, "json": lambda self: {"code": 0, "data": {"x": 1}}})
        bad = type("R", (), {"status_code": 400, "json": lambda self: {"code": 0, "data": {}}})
        srv = type("R", (), {"status_code": 503, "json": lambda self: {}})
        post.side_effect = [srv(), ok()]
        data, status, err = g._post(g.EP_STATUS, {}, {})
        self.assertIsNone(err)
        self.assertEqual(status, 200)
        self.assertEqual(data, {"x": 1})
        self.assertEqual(post.call_count, 2)
        self.assertEqual(sleep.call_count, 1)

        post.reset_mock()
        sleep.reset_mock()
        post.side_effect = None
        post.return_value = bad()
        _, status, err = g._post(g.EP_STATUS, {}, {})
        self.assertEqual(status, 400)
        self.assertIsNone(err)
        self.assertEqual(post.call_count, 1)
        self.assertEqual(sleep.call_count, 0)

    @patch.object(wb_common.requests, "post")
    def test_bark_notify_checks_business_code(self, post):
        ok = type("R", (), {"status_code": 200, "json": lambda self: {"code": 200}})
        biz_fail = type("R", (), {"status_code": 200, "json": lambda self: {"code": 500}})
        plain = type("R", (), {"status_code": 200, "json": lambda self: (_ for _ in ()).throw(ValueError())})
        with patch.dict(os.environ, {"BARK_URL": "https://api.day.app/DEMOKEY"}):
            post.return_value = ok()
            self.assertTrue(wb_common.bark_notify("t", "b"))
            post.return_value = biz_fail()
            self.assertFalse(wb_common.bark_notify("t", "b"))
            post.return_value = plain()
            self.assertTrue(wb_common.bark_notify("t", "b"))


if __name__ == "__main__":
    unittest.main()
