"""Bộ canh mạng trong DỊCH VỤ. Nguyên tắc: KHÔNG BAO GIỜ để máy mất Internet vì bộ lọc.
  - chỉ đổi DNS máy khi proxy phân giải được; sau khi đổi phải ra Internet được, nếu không thì CẦU DAO trả DNS về như cũ;
  - khi DNS máy đã trỏ vào proxy, mỗi vòng kiểm sức khỏe; hỏng 2 lần liên tiếp => CẦU DAO (tạm tắt lọc web, nghỉ tăng dần);
  - tường lửa chặn DNS ngoài chỉ khi bật tùy chọn nâng cao `enforce_firewall` (từng gây mất Internet thực tế)."""
import _path  # noqa
import base64, os, tempfile, unittest
from unittest import mock

from ogk_agent import config as C
from ogk_agent import netenforce as N
from ogk_agent.runtime import AgentRuntime


class Base(unittest.TestCase):
    MODE = "doh"; FIREWALL = False

    def setUp(self):
        self.home = tempfile.mkdtemp(); os.environ["OGK_HOME"] = self.home
        C.save_secrets({"policy_key": base64.b64encode(os.urandom(32)).decode()})
        cfg = C.load_config(); cfg.update(device_id=7, enforce_network=True, upstream_mode=self.MODE, enforce_firewall=self.FIREWALL); C.save_config(cfg)
        self.rt = AgentRuntime(); self.rt.dns.listening = True; self.rt.resolver_gap = 0
        self.calls, self.state = [], {"dns": False, "fw": False}
        self.healthy = True; self.resolver_ok = True; self.events = []
        self.rt.enforcer.emit = lambda t, s, *a, **k: self.events.append((t, s))
        self.rt._dns_selfcheck = lambda timeout=4.0: self.healthy
        self.rt._system_resolver_ok = lambda *a, **k: self.resolver_ok
        self.patches = [
            mock.patch.object(N, "set_browser_doh_policies", lambda: self.calls.append("browser")), mock.patch.object(N, "dns_is_loopback", lambda: self.state["dns"]),
            mock.patch.object(N, "set_dns_to_loopback", lambda: (self.calls.append("dns"), self.state.update(dns=True))), mock.patch.object(N, "restore_dns", lambda: (self.calls.append("restore_dns"), self.state.update(dns=False))),
            mock.patch.object(N, "firewall_installed", lambda: self.state["fw"]), mock.patch.object(N, "install_dns_firewall", self._fw),
            mock.patch.object(N, "remove_dns_firewall", lambda: (self.calls.append("fw_removed"), self.state.update(fw=False))),
            mock.patch.object(N, "flush_dns_cache", lambda: self.calls.append("flush")),
            mock.patch.object(N, "system_dns_servers", lambda: ["192.168.123.1"] if not self.state["dns"] else []),
        ]
        for p in self.patches: p.start()

    def _fw(self, allow, mode): self.calls.append(("fw", mode, list(allow))); self.state["fw"] = True; return "4 luật"
    def tearDown(self):
        for p in self.patches: p.stop()
        os.environ.pop("OGK_HOME", None)
    def step(self): self.rt._net_guard_step(); return self.rt.net_state


class TestNetGuard(Base):
    def test_happy_path_switches_dns_flushes_cache_and_skips_firewall_by_default(self):
        st = self.step()
        self.assertEqual(self.calls, ["browser", "dns", "flush"])                            # KHÔNG có tường lửa (mặc định tắt)
        self.assertEqual((st["phase"], st["dns"], st["firewall"], st["error"]), ("ok", True, False, ""))
        self.step(); self.assertEqual(self.calls, ["browser", "dns", "flush"])               # idempotent

    def test_dns_untouched_when_proxy_not_listening_and_error_is_visible(self):
        self.rt.dns.listening = False; self.rt.dns.error = "Không mở được 127.0.0.1:53/UDP. Có thể cổng đang bị chương trình khác chiếm"
        st = self.step(); self.assertEqual(self.calls, []); self.assertIn("chiếm", st["error"]); self.assertEqual(st["phase"], "error")

    def test_dns_untouched_when_proxy_cannot_resolve(self):
        self.healthy = False; st = self.step()
        self.assertEqual(self.calls, []); self.assertIn("CHƯA đổi DNS", st["error"])

    def test_after_switching_dns_if_internet_is_unreachable_circuit_breaker_restores_dns(self):
        """Sự cố thật: đổi DNS xong thì không truy cập được web nào."""
        self.resolver_ok = False; st = self.step()
        self.assertIn("restore_dns", self.calls); self.assertFalse(self.state["dns"])           # DNS trả về như cũ ngay lập tức
        self.assertEqual(st["phase"], "degraded"); self.assertIn("TẠM TẮT", st["error"]); self.assertIn(("quota_warning", "filter_degraded"), self.events)

    def test_transient_resolver_delay_after_switch_does_not_trip_the_breaker(self):
        """Windows áp dụng DNS mới chậm vài giây: lần kiểm đầu hỏng, lần sau ổn => KHÔNG ngắt cầu dao."""
        seq = iter([False, False, True]); self.rt._system_resolver_ok = lambda *a, **k: next(seq)
        st = self.step(); self.assertEqual((st["phase"], self.state["dns"]), ("ok", True)); self.assertNotIn("restore_dns", self.calls)

    def test_runtime_health_failure_twice_trips_the_breaker_once_is_tolerated(self):
        self.step(); self.assertTrue(self.state["dns"])
        self.healthy = False
        st = self.step(); self.assertTrue(self.state["dns"]); self.assertEqual(st["fail_streak"], 1)    # 1 lần: chịu được
        st = self.step(); self.assertFalse(self.state["dns"]); self.assertEqual(st["phase"], "degraded")  # 2 lần: cầu dao
        self.assertIn("restore_dns", self.calls)

    def test_a_single_blip_resets_the_streak(self):
        self.step(); self.healthy = False; self.step(); self.healthy = True; st = self.step()
        self.assertEqual((st["fail_streak"], st["phase"]), (0, "ok")); self.assertTrue(self.state["dns"])

    def test_proxy_thread_dying_trips_the_breaker_immediately(self):
        self.step(); self.rt.dns.listening = False; self.rt.dns.error = "luồng DNS chết"
        st = self.step(); self.assertFalse(self.state["dns"]); self.assertEqual(st["phase"], "degraded")

    def test_breaker_backs_off_then_retries_and_recovers(self):
        self.resolver_ok = False; self.step(); first = self.rt.net_state["_retry_at"]
        self.calls.clear(); st = self.step()                                                     # đang nghỉ: không đụng gì
        self.assertEqual((self.calls, st["phase"]), ([], "degraded"))
        self.rt.net_state["_retry_at"] = 0; self.resolver_ok = True; st = self.step()          # hết nghỉ + mạng ổn => bật lại
        self.assertEqual((st["phase"], self.state["dns"]), ("ok", True))
        self.assertGreater(first, 0)

    def test_dns_changed_by_dhcp_is_reset_and_reported(self):
        self.step(); self.state["dns"] = False; self.step()
        self.assertTrue(self.state["dns"]); self.assertIn(("quota_warning", "dns_changed"), self.events)

    def test_powershell_failure_is_recorded_not_raised(self):
        with mock.patch.object(N, "set_dns_to_loopback", side_effect=N.NetEnforceError("Access denied")):
            st = self.step()
        self.assertEqual(st["phase"], "error"); self.assertIn("Access denied", st["error"]); self.assertEqual(self.step()["phase"], "ok")     # vòng sau tự khỏi

    def test_disabled_when_released_or_not_enforcing(self):
        cfg = C.load_config(); cfg["enforce_network"] = False; C.save_config(cfg)
        self.assertEqual(self.step()["phase"], "off"); self.assertEqual(self.calls, [])
        cfg["enforce_network"] = True; C.save_config(cfg); self.rt.released = True
        self.step(); self.assertEqual(self.calls, [])


class TestOptionalFirewall(Base):
    FIREWALL = True

    def test_firewall_installed_only_when_opted_in_and_checked_afterwards(self):
        st = self.step(); self.assertIn(("fw", "doh", []), self.calls); self.assertTrue(st["firewall"])

    def test_firewall_that_breaks_the_proxy_is_rolled_back_but_dns_filter_stays(self):
        results = iter([True, True, False])                                                   # trước đổi DNS ổn; sau đổi DNS ổn; sau tường lửa hỏng
        self.rt._dns_selfcheck = lambda timeout=4.0: next(results)
        st = self.step()
        self.assertIn("fw_removed", self.calls); self.assertFalse(st["firewall"]); self.assertTrue(self.state["dns"]); self.assertEqual(st["phase"], "error")


class TestNetGuardAutoUpstream(Base):
    MODE = "auto"; FIREWALL = True

    def test_runtime_builds_auto_upstream_with_saved_system_dns(self):
        from ogk_agent.upstream import AutoUpstream
        self.assertIsInstance(self.rt.upstream, AutoUpstream)
        cfg = C.load_config(); cfg["system_dns"] = ["10.1.1.1"]; C.save_config(cfg)
        self.assertEqual(AgentRuntime().upstream.system_servers, ["10.1.1.1"])

    def test_system_dns_is_captured_and_saved_before_dns_switch(self):
        self.rt.upstream.active = "udp"; self.step()
        self.assertEqual(self.rt.upstream.system_servers, ["192.168.123.1"]); self.assertEqual(C.load_config()["system_dns"], ["192.168.123.1"])

    def test_firewall_mode_follows_the_working_upstream_path(self):
        self.rt.upstream.active = "doh"; self.step(); self.assertEqual(self.calls[-1][:2], ("fw", "doh") if self.calls[-1][0] == "fw" else None)
        self.assertEqual(self.rt.net_state["fw_mode"], "doh")

    def test_udp_mode_firewall_allows_every_udp_server(self):
        self.rt.upstream.active = "udp"; self.step()
        fw = [c for c in self.calls if isinstance(c, tuple)][0]; self.assertEqual(fw[1], "udp"); self.assertEqual(fw[2][0], "192.168.123.1"); self.assertIn("8.8.8.8", fw[2])

    def test_strict_firewall_relaxed_when_doh_dies(self):
        self.rt.upstream.active = "doh"; self.step(); self.assertEqual(self.rt.net_state["fw_mode"], "doh")
        results = iter([False, True]); self.rt._dns_selfcheck = lambda timeout=4.0: next(results); self.rt.upstream.active = "udp"
        st = self.step(); self.assertEqual(st["fw_mode"], "udp"); self.assertEqual(st["phase"], "ok"); self.assertTrue(self.state["dns"])

    def test_failure_message_includes_upstream_reasons(self):
        self.healthy = False; self.rt.upstream.errors.update(doh="SSLCertVerificationError: unable to get local issuer certificate", udp="TimeoutError: no answer")
        st = self.step(); self.assertIn("local issuer certificate", st["error"]); self.assertIn("no answer", st["error"]); self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
