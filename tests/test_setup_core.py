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
        cfg = C.load_config(); self.assertEqual((cfg["upstream_mode"], cfg["enforce_network"], cfg["released"]), ("auto", False, False))
        self.assertTrue(cfg["observe_only"])                                           # chế độ thử = chỉ quan sát, không khóa máy

    def test_full_install_leaves_network_work_to_the_service_and_never_blocks(self):
        """Bộ cài KHÔNG tự chạy lệnh DNS/tường lửa (trước đây gây treo ở 8/8): chỉ đặt enforce_network và theo dõi tiến độ."""
        from ogk_agent import netenforce as N
        msgs = []
        with mock.patch.object(SC, "wait_network", return_value={"ok": True, "error": ""}) as w, \
             mock.patch.object(N, "set_dns_to_loopback") as a, mock.patch.object(N, "install_dns_firewall") as b, mock.patch.object(N, "set_browser_doh_policies") as c:
            res = SC.install("http://x", "", "ABCDEFGH", runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll, progress=msgs.append)
        for m in (a, b, c): m.assert_not_called()
        w.assert_called_once(); self.assertEqual(res["network"], {"ok": True, "error": ""})
        cfg = C.load_config(); self.assertTrue(cfg["enforce_network"]); self.assertFalse(cfg["observe_only"])      # cưỡng chế thật; dịch vụ sẽ bật DNS/tường lửa

    def test_install_succeeds_even_if_network_not_ready(self):
        with mock.patch.object(SC, "wait_network", return_value={"ok": False, "error": "cổng 53 bị chiếm"}):
            res = SC.install("http://x", "", "ABCDEFGH", runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        self.assertFalse(res["network"]["ok"])                                                                    # không ném lỗi, GUI báo cảnh báo

    def test_wait_network_reports_progress_and_returns_ok(self):
        seq = iter([None, {"dns_proxy": {"listening": False, "error": "cổng 53 bị chiếm"}}, {"dns_proxy": {"listening": True}, "network": {"phase": "working", "dns": True, "firewall": False}},
                    {"dns_proxy": {"listening": True}, "network": {"phase": "ok", "dns": True, "firewall": True}}])
        msgs = []; t = {"now": 0.0}
        res = SC.wait_network(msgs.append, timeout=60, status_fn=lambda: next(seq), sleep=lambda s: t.update(now=t["now"] + s), clock=lambda: t["now"])
        self.assertTrue(res["ok"]); text = "\n".join(msgs)
        for frag in ("chờ dịch vụ", "cổng 53 bị chiếm", "tường lửa", "Lọc web đã bật"): self.assertIn(frag, text)

    def test_wait_network_times_out_without_raising(self):
        t = {"now": 0.0}
        res = SC.wait_network(lambda m: None, timeout=10, poll=2, status_fn=lambda: {"dns_proxy": {"listening": True}, "network": {"phase": "error", "error": "Không đặt được DNS"}},
                              sleep=lambda s: t.update(now=t["now"] + s), clock=lambda: t["now"])
        self.assertFalse(res["ok"]); self.assertIn("Không đặt được DNS", res["error"]); self.assertLessEqual(t["now"], 12)

    def test_diagnose_reports_each_layer(self):
        cfg = C.load_config(); cfg["enforce_firewall"] = True; C.save_config(cfg)
        st = {"state": "exempt", "dns_proxy": {"listening": True, "error": "", "port": 53}, "network": {"phase": "ok", "dns": True, "firewall": False, "browser": True, "error": "x"}}
        with mock.patch.object(SC, "local_status", return_value=st), mock.patch.object(SC, "_probe", side_effect=lambda n, p: f"{n} -> BỊ CHẶN (NXDOMAIN)"):
            items = SC.diagnose(FakeRunner())
        by = {i["name"]: i for i in items}
        self.assertTrue(by["DNS proxy lắng nghe 127.0.0.1:53"]["ok"]); self.assertFalse(by["Tường lửa chặn DNS ngoài (4 luật, tùy chọn nâng cao)"]["ok"])
        out = SC.format_diag(items); self.assertIn("[LOI] Tường lửa", out); self.assertIn("facebook.com -> BỊ CHẶN", out)
        cfg["enforce_firewall"] = False; C.save_config(cfg)
        with mock.patch.object(SC, "local_status", return_value=st), mock.patch.object(SC, "_probe", return_value="x -> CHO PHÉP (có trả lời)"):
            off = {i["name"]: i for i in SC.diagnose(FakeRunner())}["Tường lửa chặn DNS ngoài (tùy chọn nâng cao)"]
        self.assertTrue(off["ok"]); self.assertIn("ĐANG TẮT", off["detail"])                    # tắt là bình thường, không báo LỖI
        with mock.patch.object(SC, "local_status", return_value=None):
            self.assertFalse({i["name"]: i for i in SC.diagnose(FakeRunner())}["Agent phản hồi (API cục bộ)"]["ok"])

    def test_observe_only_and_web_filter_are_independent_options(self):
        """Tổ hợp để thử lọc web ban đêm: KHÔNG khóa máy nhưng VẪN bật lọc web."""
        with mock.patch.object(SC, "wait_network", return_value={"ok": True, "error": ""}):
            SC.install("http://x", "", "ABCDEFGH", observe_only=True, runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        cfg = C.load_config(); self.assertTrue(cfg["observe_only"]); self.assertTrue(cfg["enforce_network"])
        SC.install("http://x", "", "ABCDEFGH", skip_network=True, observe_only=False, runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        cfg = C.load_config(); self.assertFalse(cfg["observe_only"]); self.assertFalse(cfg["enforce_network"])              # lọc web tắt nhưng vẫn khóa/chặn ứng dụng
        SC.install("http://x", "", "ABCDEFGH", skip_network=True, runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        self.assertTrue(C.load_config()["observe_only"])                                                                     # mặc định cũ: tương thích

    def test_headless_cli_passes_observe_only(self):
        with mock.patch.object(SC, "read_server_json", return_value={"server_url": "https://s", "pin": ""}), mock.patch.object(SC, "install") as m:
            launcher.main(["install", "--code", "ABCDEFGH", "--observe-only"])
        self.assertIs(m.call_args.kwargs["observe_only"], True); self.assertFalse(m.call_args.kwargs["skip_network"])

    def test_firewall_is_opt_in_and_registers_windows_uninstall_entry(self):
        r = FakeRunner()
        with mock.patch.object(SC, "wait_network", return_value={"ok": True, "error": ""}):
            SC.install("http://x", "", "ABCDEFGH", runner=r, src_dir=self.src, enroll=self.fake_enroll)
        self.assertFalse(C.load_config()["enforce_firewall"])                                  # mặc định TẮT
        keys = {c[c.index("/v") + 1]: c[c.index("/d") + 1] for c in r.cmds if c[:2] == ["reg.exe", "add"] and "Uninstall" in " ".join(c)}
        self.assertEqual(keys["DisplayName"], "OpenGuard Kids"); self.assertTrue(keys["UninstallString"].endswith('OGKSetup.exe"')); self.assertEqual(keys["NoModify"], "1")
        with mock.patch.object(SC, "wait_network", return_value={"ok": True, "error": ""}):
            SC.install("http://x", "", "ABCDEFGH", firewall=True, runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        self.assertTrue(C.load_config()["enforce_firewall"])
        SC.install("http://x", "", "ABCDEFGH", firewall=True, skip_network=True, runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        self.assertFalse(C.load_config()["enforce_firewall"])                                  # không lọc web thì không có tường lửa

    def test_install_removes_stale_stop_file(self):
        (Path(self.home)).mkdir(parents=True, exist_ok=True); (Path(self.home) / "STOP").write_text("x")
        SC.install("http://x", "", "ABCDEFGH", skip_network=True, runner=FakeRunner(), src_dir=self.src, enroll=self.fake_enroll)
        self.assertFalse((Path(self.home) / "STOP").exists())                          # nếu không, agent mới sẽ nhả ngay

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

    def test_cleanup_machine_needs_no_server_and_removes_everything(self):
        """Máy chủ đã tắt: gỡ bằng quyền quản trị Windows vẫn dọn sạch (trước đây phải kết thúc tiến trình và xóa tay)."""
        cfg = C.load_config(); cfg.update(device_id=7, enforce_network=True); C.save_config(cfg)
        (Path(self.home) / "app").mkdir(); (Path(self.home) / "app" / "OGKSetup.exe").write_bytes(b"MZ")
        r = FakeRunner(); from ogk_agent import netenforce as N
        with mock.patch.object(N, "restore_dns") as a, mock.patch.object(N, "remove_dns_firewall") as b, mock.patch.object(N, "restore_browser_doh_policies") as c:
            SC.cleanup_machine(r)
        for m in (a, b, c): m.assert_called_once()
        for needle in (("sc.exe", "delete"), ("reg.exe", "delete", "OpenGuardKidsTray"), ("reg.exe", "delete", "Uninstall"), ("taskkill",), ("netsh", "OGK-Block-DNS")):
            self.assertTrue(r.find(*needle), needle)
        self.assertFalse(Path(self.home).exists())                                              # đã xóa thư mục dữ liệu

    def test_unreachable_server_raises_distinct_error_so_gui_can_offer_admin_removal(self):
        from ogk_agent.sync import ApiClient
        cfg = C.load_config(); cfg.update(server_url="http://x", device_id=7); C.save_config(cfg); C.save_secrets({"access_token": "a", "refresh_token": "r", "policy_key": "k"})
        with mock.patch.object(ApiClient, "uninstall_auth", side_effect=ConnectionRefusedError("refused")):
            with self.assertRaises(SC.ServerUnreachable): SC.uninstall("a@b.vn", "x", runner=FakeRunner())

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
