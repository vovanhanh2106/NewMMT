"""Bộ canh mạng trong DỊCH VỤ (thay cho việc bộ cài tự chạy lệnh DNS/tường lửa): chỉ đổi DNS của máy khi DNS proxy đã chạy và trả lời,
kiểm lại từng bước, tự gỡ luật tường lửa nếu nó làm hỏng DNS proxy, lỗi được ghi vào trạng thái thay vì im lặng."""
import _path  # noqa
import base64, os, tempfile, unittest
from unittest import mock

from ogk_agent import config as C
from ogk_agent import netenforce as N
from ogk_agent.runtime import AgentRuntime


class TestNetGuard(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(); os.environ["OGK_HOME"] = self.home
        C.save_secrets({"policy_key": base64.b64encode(os.urandom(32)).decode()})
        cfg = C.load_config(); cfg.update(device_id=7, enforce_network=True, upstream_mode="doh"); C.save_config(cfg)
        self.rt = AgentRuntime(); self.rt.dns.listening = True
        self.calls = []
        self.state = {"dns": False, "fw": False}
        self.patches = [
            mock.patch.object(N, "set_browser_doh_policies", lambda: self.calls.append("browser")),
            mock.patch.object(N, "dns_is_loopback", lambda: self.state["dns"]),
            mock.patch.object(N, "set_dns_to_loopback", self._set_dns),
            mock.patch.object(N, "firewall_installed", lambda: self.state["fw"]),
            mock.patch.object(N, "install_dns_firewall", self._install_fw),
            mock.patch.object(N, "remove_dns_firewall", self._remove_fw),
        ]
        for p in self.patches: p.start()
        self.proxy_ok = True; self.rt._dns_selfcheck = lambda timeout=4.0: self.proxy_ok

    def _set_dns(self): self.calls.append("dns"); self.state["dns"] = True
    def _install_fw(self, up, mode): self.calls.append(("fw", mode)); self.state["fw"] = True; return "4 luật"
    def _remove_fw(self): self.calls.append("fw_removed"); self.state["fw"] = False

    def tearDown(self):
        for p in self.patches: p.stop()
        os.environ.pop("OGK_HOME", None)

    def test_happy_path_applies_everything_in_order_and_is_idempotent(self):
        self.rt._net_guard_step()
        self.assertEqual(self.calls, ["browser", "dns", ("fw", "doh")]); st = self.rt.net_state
        self.assertEqual((st["phase"], st["dns"], st["firewall"], st["error"]), ("ok", True, True, ""))
        self.rt._net_guard_step(); self.assertEqual(len(self.calls), 3)                      # đã xong: không làm lại

    def test_dns_untouched_when_proxy_not_listening_and_error_is_visible(self):
        self.rt.dns.listening = False; self.rt.dns.error = "Không mở được 127.0.0.1:53/UDP. Có thể cổng đang bị chương trình khác chiếm"
        self.rt._net_guard_step()
        self.assertEqual(self.calls, []); st = self.rt.net_state                               # tuyệt đối không đổi DNS khi proxy chưa chạy
        self.assertEqual(st["phase"], "error"); self.assertIn("chiếm", st["error"])

    def test_dns_untouched_when_proxy_cannot_resolve(self):
        self.proxy_ok = False; self.rt._net_guard_step()
        self.assertEqual(self.calls, []); self.assertIn("CHƯA đổi DNS", self.rt.net_state["error"])

    def test_firewall_that_breaks_the_proxy_is_rolled_back(self):
        results = iter([True, False])                                                         # lần 1 (trước khi đổi DNS) ổn, lần 2 (sau khi tạo luật) hỏng
        self.rt._dns_selfcheck = lambda timeout=4.0: next(results)
        self.rt._net_guard_step()
        self.assertIn("fw_removed", self.calls); self.assertFalse(self.rt.net_state["firewall"]); self.assertEqual(self.rt.net_state["phase"], "error")
        self.assertTrue(self.rt.net_state["dns"])                                              # DNS lọc vẫn hoạt động, chỉ thiếu tường lửa

    def test_powershell_failure_is_recorded_not_raised(self):
        with mock.patch.object(N, "install_dns_firewall", side_effect=N.NetEnforceError("Invalid address")):
            self.rt._net_guard_step()
        self.assertEqual(self.rt.net_state["phase"], "error"); self.assertIn("Invalid address", self.rt.net_state["error"])
        self.state["fw"] = True; self.rt._net_guard_step(); self.assertEqual(self.rt.net_state["phase"], "ok")     # vòng sau tự khỏi

    def test_dns_changed_by_dhcp_is_reset_and_reported(self):
        self.rt._net_guard_step(); events = []
        self.rt.enforcer.emit = lambda t, s, *a, **k: events.append((t, s))
        self.state["dns"] = False; self.rt._net_guard_step()
        self.assertEqual(self.state["dns"], True); self.assertIn(("quota_warning", "dns_changed"), events)

    def test_disabled_when_released_or_not_enforcing(self):
        cfg = C.load_config(); cfg["enforce_network"] = False; C.save_config(cfg)
        self.rt._net_guard_step(); self.assertEqual(self.calls, []); self.assertEqual(self.rt.net_state["phase"], "off")
        cfg["enforce_network"] = True; C.save_config(cfg); self.rt.released = True
        self.rt._net_guard_step(); self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
