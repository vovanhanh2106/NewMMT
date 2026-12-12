"""Lõi cài đặt/gỡ cài đặt của OGKSetup.exe. Chạy trên Linux bằng FakeRunner (ghi lại lệnh thay vì chạy);
việc chạy thật trên Windows được kiểm tra bằng docs/huong-dan/04_KIEM_THU_WINDOWS.md và workflow GitHub Actions build-installer."""
import _path  # noqa
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

from ogk_agent import config as C
from ogk_agent import launcher
from ogk_agent import setup_core as SC


class FakeRunner(SC.Runner):
    def __init__(self): self.cmds: list[list[str]] = []
    def run(self, args, check=True):
        self.cmds.append(list(args)); return subprocess.CompletedProcess(args, 0, "", "")
    def find(self, *needles):
        return [c for c in self.cmds if all(any(n in a for a in c) for n in needles)]


class Base(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(); os.environ["OGK_HOME"] = self.home
        self.src = Path(tempfile.mkdtemp()); (self.src / "OGKSetup.exe").write_bytes(b"MZ"); (self.src / "_internal").mkdir()
        (self.src / "_internal" / "base.zip").write_bytes(b"x"); (self.src / "ogk-server.json").write_text('{"server_url": "http://x"}')
        self.enrolled = []
        def fake_enroll(server, pin, code):
            self.enrolled.append((server, pin, code)); cfg = C.load_config(); cfg.update(server_url=server, pin_sha256=pin, device_id=7, child_id=3); C.save_config(cfg); return {}
        self.fake_enroll = fake_enroll
    def tearDown(self): os.environ.pop("OGK_HOME", None)


class TestInstall(Base):
    def test_install_steps_acl_service_and_files(self):
        r = FakeRunner(); steps = []
        SC.install("https://abc-8000.app.github.dev", "", "abcd-2345", skip_network=True, runner=r, progress=steps.append, src_dir=self.src, enroll=self.fake_enroll)
        self.assertEqual(self.enrolled, [("https://abc-8000.app.github.dev", "", "ABCD2345")])        # mã được chuẩn hóa
        # ACL: gốc chỉ SYSTEM/Admin ghi; Users:RX KHÔNG kèm (OI)(CI) ở gốc (không lan xuống secrets.bin)
        root = r.find("icacls", self.home)[0]
        self.assertIn("*S-1-5-32-545:RX", root); self.assertNotIn("*S-1-5-32-545:(OI)(CI)RX", root); self.assertIn("/inheritance:r", root)
        self.assertTrue(any("public" in c[1] and "*S-1-5-32-545:(OI)(CI)RX" in c for c in r.find("icacls", "public")))
        # chương trình được chép vào app\, trừ ogk-server.json
        self.assertTrue((Path(self.home) / "app" / "OGKSetup.exe").exists()); self.assertTrue((Path(self.home) / "app" / "_internal" / "base.zip").exists())
        self.assertFalse((Path(self.home) / "app" / "ogk-server.json").exists())
        # dịch vụ: tự khởi động, chạy 'service-run', tự dựng lại khi bị tắt
        create = r.find("sc.exe", "create")[0]; self.assertEqual(create[create.index("binPath=") + 1], f'"{Path(self.home) / "app" / "OGKSetup.exe"}" service-run')
        self.assertEqual(create[create.index("start=") + 1], "auto"); self.assertTrue(r.find("sc.exe", "failure", "restart/5000"))
        self.assertTrue(r.find("sc.exe", "start")); self.assertTrue(r.find("reg.exe", "OpenGuardKidsTray", "tray"))
        self.assertTrue(r.find("powershell", "WScript.Shell", "Hôm nay em đã dùng gì"))             # lối tắt cho con
        self.assertTrue(any("Chế độ thử" in s for s in steps))
        cfg = C.load_config(); self.assertEqual((cfg["upstream_mode"], cfg["enforce_network"], cfg["released"]), ("doh", False, False))
        self.assertTrue(cfg["observe_only"])                                           # chế độ thử = chỉ quan sát, không khóa máy

    def test_network_enforced_only_after_dns_proxy_answers(self):
        from ogk_agent import netenforce as N
        calls = []
        with mock.patch.object(SC, "wait_dns_ready", return_value=True), \
             mock.patch.object(N, "set_browser_doh_policies", lambda: calls.append("browser")), mock.patch.object(N, "set_dns_to_loopback", lambda: calls.append("dns")), \
             mock.patch.object(N, "install_dns_firewall", lambda up, mode: calls.append(("fw", mode))):
            SC.install("http://x", "", "ABCDEFGH", runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        self.assertEqual(calls, ["browser", "dns", ("fw", "doh")]); self.assertTrue(C.load_config()["enforce_network"])
        self.assertFalse(C.load_config()["observe_only"])                              # cài đầy đủ: cưỡng chế thật

    def test_install_removes_stale_stop_file(self):
        (Path(self.home)).mkdir(parents=True, exist_ok=True); (Path(self.home) / "STOP").write_text("x")
        SC.install("http://x", "", "ABCDEFGH", skip_network=True, runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        self.assertFalse((Path(self.home) / "STOP").exists())                          # nếu không, agent mới sẽ nhả ngay

    def test_dns_not_touched_when_proxy_not_ready(self):
        from ogk_agent import netenforce as N
        with mock.patch.object(SC, "wait_dns_ready", return_value=False), mock.patch.object(N, "set_dns_to_loopback") as m:
            with self.assertRaises(SC.SetupError) as cm:
                SC.install("http://x", "", "ABCDEFGH", runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        m.assert_not_called(); self.assertIn("CHƯA đổi DNS", str(cm.exception))                     # tránh làm trẻ mất mạng

    def test_validation_errors_are_vietnamese(self):
        for code in ("", "123", "ABCDEFG!", "ABCDEFGHI", "0OIL1234"):
            with self.assertRaises(SC.SetupError): SC.normalize_code(code)
        with self.assertRaises(SC.SetupError): SC.install("", "", "ABCDEFGH", runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        empty = Path(tempfile.mkdtemp())
        with self.assertRaises(SC.SetupError) as cm: SC.install("http://x", "", "ABCDEFGH", runner=FakeRunner(), src_dir=empty, enroll=self.fake_enroll)
        self.assertIn("OGKSetup.exe", str(cm.exception))

    def test_read_server_json(self):
        self.assertEqual(SC.read_server_json(self.src)["server_url"], "http://x"); self.assertEqual(SC.read_server_json(Path(tempfile.mkdtemp())), {})


class TestUninstallAndRelease(Base):
    def test_force_uninstall_restores_system_and_marks_released(self):
        cfg = C.load_config(); cfg.update(device_id=7, enforce_network=True); C.save_config(cfg)
        r = FakeRunner(); from ogk_agent import netenforce as N
        with mock.patch.object(N, "restore_dns") as a, mock.patch.object(N, "remove_dns_firewall") as b, mock.patch.object(N, "restore_browser_doh_policies") as c:
            SC.uninstall("", "", force=True, runner=r)
        for m in (a, b, c): m.assert_called_once()
        self.assertTrue(r.find("sc.exe", "config", "disabled")); self.assertTrue(r.find("sc.exe", "delete")); self.assertTrue(r.find("reg.exe", "delete", "OpenGuardKidsTray"))
        cfg = C.load_config(); self.assertEqual((cfg["released"], cfg["enforce_network"], cfg["device_id"]), (True, False, 0))
        self.assertIn("gỡ cài đặt cưỡng bức", (Path(self.home) / "agent.log").read_text(encoding="utf-8"))

    def test_uninstall_wrong_parent_password_is_refused(self):
        from ogk_agent.sync import ApiClient, ApiError
        cfg = C.load_config(); cfg.update(server_url="http://x", device_id=7); C.save_config(cfg); C.save_secrets({"access_token": "a", "refresh_token": "r", "policy_key": "k"})
        r = FakeRunner()
        with mock.patch.object(ApiClient, "uninstall_auth", side_effect=ApiError(401, "sai")):
            with self.assertRaises(SC.SetupError) as cm: SC.uninstall("a@b.vn", "sai", runner=r)
        self.assertIn("không đúng", str(cm.exception)); self.assertEqual(r.cmds, [])                 # chưa đụng gì tới máy

    def test_release_system_is_noop_on_linux(self):
        SC.release_system()                                                                           # không ném lỗi, không chạy lệnh Windows


class TestLauncher(Base):
    def test_headless_install_reports_error_in_log_and_exit_code(self):
        with mock.patch.object(SC, "install", side_effect=SC.SetupError("Mã sai")):
            self.assertEqual(launcher.main(["install", "--code", "ABCDEFGH", "--server", "http://x"]), 2)
        self.assertIn("LỖI: Mã sai", (Path(tempfile.gettempdir()) / "ogk-install.log").read_text(encoding="utf-8"))

    def test_headless_install_uses_server_json_defaults(self):
        with mock.patch.object(SC, "read_server_json", return_value={"server_url": "https://s", "pin": "ab" * 32}), mock.patch.object(SC, "install") as m:
            self.assertEqual(launcher.main(["install", "--code", "ABCDEFGH", "--skip-network"]), 0)
        self.assertEqual(m.call_args.args[:3], ("https://s", "ab" * 32, "ABCDEFGH")); self.assertTrue(m.call_args.kwargs["skip_network"])

    def test_tray_command_differs_between_script_and_exe(self):
        self.assertIn("-m ogk_agent tray", C.tray_command())
        with mock.patch.object(sys, "frozen", True, create=True), mock.patch.object(sys, "executable", r"C:\ProgramData\OpenGuardKids\app\OGKSetup.exe"):
            self.assertEqual(C.tray_command(), r'"C:\ProgramData\OpenGuardKids\app\OGKSetup.exe" tray')


if __name__ == "__main__":
    unittest.main()
