"""Lớp bảo vệ chống tự khóa mình (sự cố thực tế: cài OGKSetup.exe trên chính tài khoản quản trị vào buổi tối => agent ngắt phiên đăng nhập
mỗi 3 giây, không vào lại được máy): miễn trừ tài khoản quản trị, chế độ thử chỉ quan sát, tệp STOP khẩn cấp."""
import _path  # noqa
import base64, os, sys, tempfile, types, unittest
from unittest import mock

from helpers import FakePlatform, make_env, run
from ogk_agent.app_control import ProcInfo
from ogk_common.policy import default_policy, sign_envelope

# Khung giờ cả tuần KHÔNG được dùng máy => mọi giây đều "hết giờ"
LOCKED_ALWAYS = {"schedule": ["0" * 48] * 7}


class TestAdminExemption(unittest.TestCase):
    def test_exempt_session_is_never_locked_nor_counted_nor_killed(self):
        clk, store, plat, enf = make_env(dict(LOCKED_ALWAYS, app_rules=[{"name": "notepad.exe", "action": "block"}]))
        plat.session_exempt = lambda: True
        plat.procs.append(ProcInfo(10, "notepad.exe", r"C:\Windows\notepad.exe"))
        out = run(clk, enf, 30)
        self.assertEqual(out["state"], "exempt")
        self.assertEqual((plat.locks, plat.killed), (0, []))
        self.assertEqual(store.usage_get(enf._day(clk.wall()), "_total"), 0)            # không đếm giờ của tài khoản quản trị

    def test_same_policy_locks_a_standard_account(self):
        clk, store, plat, enf = make_env(LOCKED_ALWAYS)                                 # FakePlatform không có session_exempt => tài khoản thường
        out = run(clk, enf, 10)
        self.assertEqual(out["state"], "locked"); self.assertGreaterEqual(plat.locks, 1)

    def test_enforcement_resumes_when_a_standard_user_logs_in(self):
        clk, store, plat, enf = make_env(LOCKED_ALWAYS)
        admin = {"v": True}; plat.session_exempt = lambda: admin["v"]
        self.assertEqual(run(clk, enf, 5)["state"], "exempt"); self.assertEqual(plat.locks, 0)
        admin["v"] = False
        self.assertEqual(run(clk, enf, 5)["state"], "locked"); self.assertGreaterEqual(plat.locks, 1)

    def test_status_of_exempt_session_is_displayable(self):
        from ogk_agent import kidpages
        self.assertIn("exempt", kidpages.STATES); self.assertIn("observe", kidpages.STATES)


class TestObserveOnly(unittest.TestCase):
    def test_observe_only_never_locks_or_kills_but_reports_what_would_happen(self):
        clk, store, plat, enf = make_env(dict(LOCKED_ALWAYS, app_rules=[{"name": "notepad.exe", "action": "block"}]))
        enf.observe_only = True
        plat.procs.append(ProcInfo(10, "notepad.exe", r"C:\Windows\notepad.exe"))
        out = run(clk, enf, 30)
        self.assertEqual(out["state"], "observe")
        self.assertEqual((plat.locks, plat.killed), (0, []))
        self.assertEqual(enf.status()["observe_only"], True)

    def test_observe_only_ignores_offline_fail_closed_lock(self):
        clk, store, plat, enf = make_env({"fail_mode": "fail_closed", "offline_max_days": 1})
        enf.observe_only = True; enf.mark_synced()
        out = run(clk, enf, 3 * 86400, step=3600)                                       # 3 ngày không đồng bộ
        self.assertNotEqual(out["state"], "locked"); self.assertEqual(plat.locks, 0)

    def test_normal_mode_still_enforces(self):
        clk, store, plat, enf = make_env(LOCKED_ALWAYS); enf.observe_only = False
        run(clk, enf, 5); self.assertGreaterEqual(plat.locks, 1)


class TestServicePlatformExemptDetection(unittest.TestCase):
    """Giả lập module pywin32 để kiểm tra logic nhận diện quản trị (chạy được trên Linux)."""
    def _fake_modules(self, priv, user="Admin", sid=1):
        ts = types.SimpleNamespace(WTSGetActiveConsoleSessionId=lambda: sid, WTS_CURRENT_SERVER_HANDLE=0, WTSUserName=5, WTSQuerySessionInformation=lambda h, s, c: user)
        net = types.SimpleNamespace(NetUserGetInfo=lambda server, name, level: {"priv": priv})
        netcon = types.SimpleNamespace(USER_PRIV_ADMIN=2)
        return {"win32ts": ts, "win32net": net, "win32netcon": netcon}

    def _plat(self, **kw):
        from ogk_agent.winplatform import ServicePlatform, TrayBridge
        return ServicePlatform(TrayBridge(), **kw)

    def test_admin_user_is_exempt_standard_is_not(self):
        with mock.patch.dict(sys.modules, self._fake_modules(priv=2)): self.assertTrue(self._plat().session_exempt())
        with mock.patch.dict(sys.modules, self._fake_modules(priv=1)): self.assertFalse(self._plat().session_exempt())

    def test_enforce_admins_option_disables_exemption(self):
        with mock.patch.dict(sys.modules, self._fake_modules(priv=2)): self.assertFalse(self._plat(enforce_admins=True).session_exempt())

    def test_no_console_user_or_lookup_failure_means_not_exempt(self):
        with mock.patch.dict(sys.modules, self._fake_modules(priv=2, sid=0xFFFFFFFF)): self.assertFalse(self._plat().session_exempt())
        mods = self._fake_modules(priv=2); mods["win32net"].NetUserGetInfo = mock.Mock(side_effect=OSError("domain user"))
        with mock.patch.dict(sys.modules, mods): self.assertFalse(self._plat().session_exempt())

    def test_result_is_cached_for_10_seconds(self):
        mods = self._fake_modules(priv=2); calls = []
        mods["win32net"].NetUserGetInfo = lambda s, n, l: calls.append(1) or {"priv": 2}
        with mock.patch.dict(sys.modules, mods):
            p = self._plat(); [p.session_exempt() for _ in range(5)]
        self.assertEqual(len(calls), 1)

    def test_no_pywin32_on_linux_is_safe(self):
        self.assertFalse(self._plat().session_exempt())


class TestStopFile(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(); os.environ["OGK_HOME"] = self.home
    def tearDown(self): os.environ.pop("OGK_HOME", None)

    def test_stop_file_makes_agent_release_itself_once(self):
        from ogk_agent import config as C
        from ogk_agent.runtime import AgentRuntime
        key = os.urandom(32); C.save_secrets({"policy_key": base64.b64encode(key).decode()}); cfg = C.load_config(); cfg["device_id"] = 7; C.save_config(cfg)
        rt = AgentRuntime()
        with mock.patch.object(rt, "_release_cleanup"):                                # không chạy dọn dẹp thật
            self.assertFalse(rt._check_stop_file())                                     # chưa có tệp => bình thường
            (C.home() / "STOP").write_text("x")
            self.assertTrue(rt._check_stop_file()); self.assertTrue(rt.released)
            self.assertFalse(rt._check_stop_file())                                     # lần sau không lặp lại
        self.assertTrue(C.load_config()["released"]); self.assertEqual(rt.enforcer.tick()["state"], "released")


if __name__ == "__main__":
    unittest.main()
