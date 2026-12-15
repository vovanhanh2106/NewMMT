"""Kiểm thử các bản vá/bổ sung của phiên bản 1.1: chính sách hỏng, tạm nghỉ dừng lọc DNS, upstream (host:port, DoH giữ kết nối),
firewall/ACL helper, migration CSDL, TOTP, thư mục public cho Tray, agent từ chối chính sách sai định dạng."""
import _path  # noqa
import base64, http.server, json, os, socket, sqlite3, tempfile, threading, time, unittest
from unittest import mock

from ogk_agent import dnspacket as P
from ogk_agent import netenforce as N
from ogk_agent.dnsfilter import DnsFilter
from ogk_agent.upstream import DohUpstream, UdpUpstream, split_server
from ogk_common.classify import load_classification
from ogk_common.policy import default_policy, sign_envelope, validate_policy
from helpers import make_env, run


def fake_answer(raw: bytes, ip: str = "93.184.216.34") -> bytes:
    q = P.parse_question(raw)
    return P._header(q, 0, 1) + q.raw + P.rr(b"\xc0\x0c", P.A, 60, socket.inet_aton(ip))


class TestCategoryOverrides(unittest.TestCase):
    """Phụ huynh xem/chỉnh danh sách theo nhóm: chuyển tên miền sang nhóm khác hoặc thêm tên miền mới vào một nhóm (policy.category_overrides)."""
    def setUp(self):
        self.flt = DnsFilter(load_classification()); self.pol = default_policy(1)          # 6–11: social = chặn

    def test_default_facebook_is_social_and_blocked(self):
        d = self.flt.decide("m.facebook.com", self.pol); self.assertEqual((d.action, d.category), ("block", "social"))

    def test_moving_a_domain_to_another_group_changes_the_decision(self):
        self.pol["category_overrides"] = {"facebook.com": "education"}; self.pol["categories"]["education"] = "allow"
        d = self.flt.decide("m.facebook.com", self.pol); self.assertEqual((d.action, d.category), ("forward", "education"))      # tên miền con theo tên miền cha

    def test_adding_a_new_domain_to_a_group(self):
        self.assertEqual(self.flt.decide("zing.vn", self.pol).category, "unclassified")
        self.pol["category_overrides"] = {"zing.vn": "social"}
        d = self.flt.decide("news.zing.vn", self.pol); self.assertEqual((d.action, d.category), ("block", "social"))

    def test_parent_domain_rule_still_beats_group_override(self):
        self.pol["category_overrides"] = {"vietjack.com": "education"}; self.pol["domain_rules"] = [{"domain": "vietjack.com", "action": "block"}]
        self.assertEqual(self.flt.decide("vietjack.com", self.pol).action, "block")

    def test_longest_override_wins(self):
        self.pol["category_overrides"] = {"example.com": "games", "learn.example.com": "education"}
        self.assertEqual(self.flt.decide("a.learn.example.com", self.pol).category, "education")

    def test_validation(self):
        p = default_policy(1); self.assertEqual(validate_policy(p), [])
        for bad in ({"x": "social"}, {"ok.com": "khong-co"}, {"Có Dấu.com": "social"}, ["a.com"], {f"d{i}.com": "social" for i in range(501)}):
            q = dict(p); q["category_overrides"] = bad; self.assertTrue(validate_policy(q), repr(bad)[:40])
        q = dict(p); q["category_overrides"] = {"zing.vn": "games", "m.vietjack.com": "education"}; self.assertEqual(validate_policy(q), [])
        q = default_policy(1); del q["category_overrides"]; self.assertEqual(validate_policy(q), [])                                  # chính sách cũ không có khóa này vẫn hợp lệ


class TestPolicyValidation(unittest.TestCase):
    def test_bad_numeric_fields_rejected(self):
        p = default_policy(1)
        self.assertEqual(validate_policy(p), [])
        for key, bad in (("warn_minutes", ["a"]), ("grace_sec", "60"), ("idle_timeout_sec", 5), ("offline_max_days", 0), ("paused_until", -1)):
            q = dict(p); q[key] = bad
            self.assertTrue(validate_policy(q), f"{key}={bad!r} phải bị từ chối")
        q = dict(p); q["groups"] = {"games": {"limit_min": "45"}}
        self.assertTrue(validate_policy(q))
        q = dict(p); q["groups"] = {"games": {"limit_min": None}}        # None = không giới hạn: hợp lệ
        self.assertEqual(validate_policy(q), [])


class TestParentPause(unittest.TestCase):
    def test_pause_command_also_suspends_dns_filter(self):
        clk, store, plat, enf = make_env()
        flt = DnsFilter(load_classification())
        self.assertEqual(flt.decide("facebook.com", enf.policy_for_dns()).action, "block")
        enf.apply_command("pause", 15)
        self.assertEqual(flt.decide("facebook.com", enf.policy_for_dns()).action, "forward")   # đang tạm nghỉ
        run(clk, enf, 16 * 60, step=5)
        self.assertEqual(flt.decide("facebook.com", enf.policy_for_dns()).action, "block")     # hết 15 phút: lọc lại


class TestHedgedUdp(unittest.TestCase):
    """Sự cố thật: hỏi UDP TUẦN TỰ, mỗi DNS chờ 2 s => một DNS chậm/chết làm mọi tra cứu quá hạn và máy mất Internet."""
    def _server(self, answer=True):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("127.0.0.1", 0)); s.settimeout(3)
        def serve():
            try: data, addr = s.recvfrom(4096)
            except OSError: return
            if answer: s.sendto(fake_answer(data), addr)
        threading.Thread(target=serve, daemon=True).start(); self.addCleanup(s.close)
        return f"127.0.0.1:{s.getsockname()[1]}"

    def test_silent_first_server_does_not_delay_the_answer_by_its_timeout(self):
        dead, alive = self._server(answer=False), self._server()
        u = UdpUpstream([dead, alive], timeout=2.5, hedge=0.3)
        t0 = time.monotonic(); rcode, ans = P.parse_answers(u.query(P.build_query(9, "example.com", P.A)))
        self.assertEqual(rcode, 0); self.assertLess(time.monotonic() - t0, 1.0)             # tuần tự cũ: >= 2.0 s
        self.assertEqual(u.last_ok, ("127.0.0.1", int(alive.split(":")[1])))

    def test_responder_is_preferred_next_time(self):
        a, b = self._server(), self._server(); u = UdpUpstream([a, b], hedge=0.3); u.last_ok = ("127.0.0.1", int(b.split(":")[1]))
        order = []
        real = socket.socket.sendto
        with mock.patch.object(socket.socket, "sendto", lambda self, data, addr: (order.append(addr[1]), real(self, data, addr))[1]):
            u.query(P.build_query(9, "example.com", P.A))
        self.assertEqual(order[0], int(b.split(":")[1]))

    def test_all_silent_raises_timeout_quickly(self):
        u = UdpUpstream([self._server(False), self._server(False)], timeout=0.8, hedge=0.2)
        t0 = time.monotonic()
        with self.assertRaises(TimeoutError): u.query(P.build_query(9, "example.com", P.A))
        self.assertLess(time.monotonic() - t0, 1.5)


class TestCaContext(unittest.TestCase):
    def test_ca_context_includes_certifi_and_tls12(self):
        import ssl
        from ogk_agent.upstream import ca_context
        c = ca_context(); self.assertGreaterEqual(c.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertTrue(c.verify_mode == ssl.CERT_REQUIRED and c.check_hostname)
        self.assertGreater(c.cert_store_stats()["x509_ca"], 50)                              # có bộ chứng chỉ gốc (certifi) kể cả khi kho hệ thống trống


class TestDnsProxyBind(unittest.TestCase):
    def _proxy(self, port):
        from ogk_agent.dnsproxy import DnsProxy
        p = DnsProxy(DnsFilter(load_classification()), UdpUpstream([]), lambda: None, lambda: False, port=port); p.retry_sec = 0.2
        return p

    def test_bind_failure_is_reported_and_retried_until_port_is_free(self):
        blocker = socket.socket(socket.AF_INET, socket.SOCK_UDP if hasattr(socket, "SOCK_UDP") else socket.SOCK_DGRAM); blocker.bind(("127.0.0.1", 0)); port = blocker.getsockname()[1]
        p = self._proxy(port); p.start(); time.sleep(0.6)
        self.assertFalse(p.listening); self.assertIn(str(port), p.error); self.assertIn("chiếm", p.error)          # lỗi RÕ RÀNG thay vì luồng chết im lặng
        blocker.close(); deadline = time.time() + 5
        while not p.listening and time.time() < deadline: time.sleep(0.1)
        self.assertTrue(p.listening); self.assertEqual(p.error, ""); p.stop()

    def test_normal_bind(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
        p = self._proxy(port); p.start(); time.sleep(0.4); self.assertTrue(p.listening); p.stop()


class TestUpstream(unittest.TestCase):
    def test_split_server(self):
        self.assertEqual(split_server("1.1.1.1"), ("1.1.1.1", 53))
        self.assertEqual(split_server("127.0.0.1:5300"), ("127.0.0.1", 5300))

    def test_udp_upstream_custom_port(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); srv.bind(("127.0.0.1", 0)); srv.settimeout(3)
        port = srv.getsockname()[1]
        def serve():
            data, addr = srv.recvfrom(4096); srv.sendto(fake_answer(data), addr)
        threading.Thread(target=serve, daemon=True).start()
        raw = P.build_query(1234, "example.com", P.A)
        rcode, ans = P.parse_answers(UdpUpstream([f"127.0.0.1:{port}"]).query(raw))
        self.assertEqual((rcode, ans[0][0]), (0, P.A)); srv.close()

    def test_doh_upstream_reuses_connection(self):
        conns = []
        class H(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"          # keep-alive
            def log_message(self, *a): pass
            def setup(self): super().setup(); conns.append(1)
            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"])); out = fake_answer(body)
                self.send_response(200); self.send_header("Content-Type", "application/dns-message"); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=httpd.serve_forever, daemon=True).start()
        up = DohUpstream(f"http://127.0.0.1:{httpd.server_address[1]}/dns-query")
        for i in range(5):
            rcode, ans = P.parse_answers(up.query(P.build_query(i + 1, f"a{i}.example.com", P.A)))
            self.assertEqual(rcode, 0); self.assertEqual(len(ans), 1)
        self.assertEqual(len(conns), 1, "5 truy vấn phải dùng chung 1 kết nối (tránh bắt tay TLS mỗi lần)")
        httpd.shutdown()


def _in(ranges, ip):
    """ip có nằm trong danh sách dải 'đầu-cuối' (hoặc địa chỉ đơn) không?"""
    import ipaddress
    a = ipaddress.ip_address(ip)
    for r in ranges:
        lo, _, hi = r.partition("-"); lo = ipaddress.ip_address(lo); hi = ipaddress.ip_address(hi or str(lo))
        if lo.version == a.version and lo <= a <= hi: return True
    return False


class TestAutoUpstream(unittest.TestCase):
    """Sự cố thật: DoH tới 1.1.1.1 thất bại trên mạng của người dùng và không có đường lùi => mọi truy vấn SERVFAIL, lọc web không bật được."""
    class FakeDoh:
        def __init__(self, fail): self.fail, self.calls = fail, 0
        def query(self, raw):
            self.calls += 1
            if self.fail: raise OSError("timed out")
            return b"DOH-ANSWER"

    def _auto(self, doh_fail, udp_answers=True, now=None):
        from ogk_agent import upstream as U
        t = now or {"t": 0.0}
        a = U.AutoUpstream("https://1.1.1.1/dns-query", ["192.168.1.1"], doh_retry_sec=60, doh=self.FakeDoh(doh_fail), clock=lambda: t["t"])
        calls = []
        class FakeUdp:
            last_ok = None
            def __init__(self, servers, prefer=None): self.servers = servers
            def query(self_, raw):
                calls.append(list(self_.servers))
                if not udp_answers: raise TimeoutError("no answer")
                return b"UDP-ANSWER"
        patcher = mock.patch.object(U, "UdpUpstream", FakeUdp); patcher.start(); self.addCleanup(patcher.stop)
        return a, t, calls

    def test_doh_preferred_when_it_works(self):
        a, t, calls = self._auto(doh_fail=False)
        self.assertEqual(a.query(b"q"), b"DOH-ANSWER"); self.assertEqual((a.active, calls), ("doh", []))

    def test_falls_back_to_system_dns_then_public_when_doh_fails(self):
        a, t, calls = self._auto(doh_fail=True)
        self.assertEqual(a.query(b"q"), b"UDP-ANSWER"); self.assertEqual(a.active, "udp")
        self.assertEqual(calls[0], ["192.168.1.1", "1.1.1.1", "8.8.8.8"])          # DNS gốc của máy trước, rồi DNS công cộng
        self.assertIn("timed out", a.errors["doh"])                                # lý do được giữ lại để chẩn đoán

    def test_circuit_breaker_skips_doh_for_60s_then_retries(self):
        a, t, calls = self._auto(doh_fail=True)
        a.query(b"q"); a.query(b"q"); self.assertEqual(a.doh.calls, 1)              # không mỗi truy vấn đều chờ timeout DoH
        t["t"] = 61; a.doh.fail = False
        self.assertEqual(a.query(b"q"), b"DOH-ANSWER"); self.assertEqual(a.active, "doh")

    def test_all_paths_failing_raises_and_reports(self):
        a, t, calls = self._auto(doh_fail=True, udp_answers=False)
        with self.assertRaises(TimeoutError): a.query(b"q")
        self.assertIsNone(a.active); self.assertTrue(a.describe()["errors"]["udp"])

    def test_udp_servers_deduplicated_system_first(self):
        from ogk_agent.upstream import AutoUpstream
        a = AutoUpstream("https://x/dns-query", ["8.8.8.8", "10.0.0.1"])
        self.assertEqual(a.udp_servers(), ["8.8.8.8", "10.0.0.1", "1.1.1.1"])


class TestNetEnforceHelpers(unittest.TestCase):
    def test_system_dns_servers_parses_and_filters(self):
        import subprocess
        out = subprocess.CompletedProcess([], 0, "192.168.123.1\r\n8.8.8.8\r\nrác\r\n", "")
        with mock.patch.object(N, "ps", return_value=out): self.assertEqual(N.system_dns_servers(), ["192.168.123.1", "8.8.8.8"])
        with mock.patch.object(N, "ps", return_value=subprocess.CompletedProcess([], 1, "", "err")): self.assertEqual(N.system_dns_servers(), [])

    def test_doh_mode_blocks_everything_but_loopback_with_few_entries(self):
        rng = N.firewall_ranges(["8.8.8.8"], "doh")
        self.assertLessEqual(len(rng), 6, "luật firewall phải ngắn: 136 dải CIDR x 4 luật làm cmdlet chạy hàng phút và cửa sổ cài đặt treo")
        for ip in ("8.8.8.8", "1.1.1.1", "192.168.1.1", "0.0.0.0", "255.255.255.255", "2001:4860:4860::8888", "::"):
            self.assertTrue(_in(rng, ip), f"{ip} phải bị chặn cổng 53 ở chế độ DoH")
        for ip in ("127.0.0.1", "127.255.255.255", "::1"):
            self.assertFalse(_in(rng, ip), f"{ip} (loopback) phải được chừa cho DNS proxy")

    def test_udp_mode_keeps_upstream_reachable(self):
        rng = N.firewall_ranges(["8.8.8.8"], "udp")
        self.assertFalse(_in(rng, "8.8.8.8")); self.assertTrue(_in(rng, "9.9.9.9")); self.assertTrue(_in(rng, "8.8.8.7")); self.assertTrue(_in(rng, "8.8.8.9"))

    def test_range_format_is_what_powershell_accepts(self):
        for r in N.firewall_ranges([], "doh"):
            self.assertRegex(r, r"^[0-9a-f:.]+(-[0-9a-f:.]+)?$")

    def test_failed_powershell_command_raises_instead_of_being_ignored(self):
        import subprocess
        bad = subprocess.CompletedProcess([], 1, "", "New-NetFirewallRule : Invalid address")
        with mock.patch.object(N, "ps", return_value=bad):
            with self.assertRaises(N.NetEnforceError) as cm: N.ps_ok("x")
        self.assertIn("Invalid address", str(cm.exception))

    def test_install_firewall_verifies_rule_count(self):
        import subprocess
        ok = subprocess.CompletedProcess([], 0, "", "")
        with mock.patch.object(N, "ps_ok", return_value=ok), mock.patch.object(N, "remove_dns_firewall"), mock.patch.object(N, "firewall_rule_count", return_value=2):
            with self.assertRaises(N.NetEnforceError): N.install_dns_firewall([], "doh")
        with mock.patch.object(N, "ps_ok", return_value=ok), mock.patch.object(N, "remove_dns_firewall"), mock.patch.object(N, "firewall_rule_count", return_value=4):
            self.assertIn("4 luật", N.install_dns_firewall([], "doh"))

    def test_firefox_policy_merge_keeps_existing_policies(self):
        d = tempfile.mkdtemp(); f = os.path.join(d, "distribution", "policies.json"); os.makedirs(os.path.dirname(f))
        json.dump({"policies": {"DisableTelemetry": True}}, open(f, "w"))
        self.assertTrue(N.firefox_policy_merge(f, True))
        self.assertEqual(json.load(open(f))["policies"]["DNSOverHTTPS"], {"Enabled": False, "Locked": True})
        N.firefox_policy_merge(f, False)
        self.assertEqual(json.load(open(f)), {"policies": {"DisableTelemetry": True}})


class TestAgentConfigAndPolicyAcceptance(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(); os.environ["OGK_HOME"] = self.home
    def tearDown(self):
        os.environ.pop("OGK_HOME", None)

    def test_config_with_utf8_bom_still_loads(self):
        """PowerShell 5.1 `Set-Content -Encoding UTF8` thêm BOM: agent không được hỏng khi người dùng sửa config.json bằng tay."""
        from ogk_agent import config as C
        (C.home() / "config.json").write_bytes(b"\xef\xbb\xbf" + json.dumps({"upstream_mode": "udp", "upstream": ["192.168.1.1"]}).encode())
        cfg = C.load_config(); self.assertEqual((cfg["upstream_mode"], cfg["upstream"]), ("udp", ["192.168.1.1"]))

    def test_tray_files_live_in_public_dir(self):
        from ogk_agent import config as C
        cfg = C.load_config(); cfg["local_port"] = 47611; C.save_config(cfg)
        self.assertEqual(C.tray_port(), 47611)
        self.assertTrue((C.public_dir() / "tray.json").exists())
        self.assertNotIn("server_url", (C.public_dir() / "tray.json").read_text())      # Tray không thấy địa chỉ máy chủ/mã ghim

    def test_agent_rejects_signed_but_malformed_policy(self):
        from ogk_agent import config as C
        from ogk_agent.runtime import AgentRuntime
        key = os.urandom(32)
        C.save_secrets({"policy_key": base64.b64encode(key).decode()}); cfg = C.load_config(); cfg["device_id"] = 7; C.save_config(cfg)
        rt = AgentRuntime()
        good = default_policy(1); good["version"] = 2
        self.assertTrue(rt._accept_policy(sign_envelope(7, good, key)))
        bad = default_policy(1); bad["version"] = 3; bad["warn_minutes"] = ["x"]
        self.assertFalse(rt._accept_policy(sign_envelope(7, bad, key)))            # chữ ký đúng nhưng nội dung hỏng
        self.assertEqual(rt.enforcer.policy["version"], 2)                        # giữ chính sách cũ
        rt.enforcer.tick()                                                         # vẫn chạy bình thường, không ném ngoại lệ
        rt.local.stop() if rt.local.httpd else None


class TestMigrations(unittest.TestCase):
    def test_legacy_v1_database_is_upgraded_and_rerun_is_noop(self):
        from sqlalchemy import inspect
        from ogk_server.db import Base, make_engine
        from ogk_server.migrations import MIGRATIONS, current_version, migrate
        d = tempfile.mkdtemp(); eng = make_engine(f"sqlite:///{d}/legacy.db")
        Base.metadata.create_all(eng)                                  # giống CSDL do bản 1.0 tạo (chưa có schema_migrations)
        self.assertEqual(current_version(eng), 0)
        self.assertEqual(migrate(eng), MIGRATIONS[-1][0])
        self.assertEqual(migrate(eng), MIGRATIONS[-1][0])             # chạy lại: không lỗi
        names = {i["name"] for i in inspect(eng).get_indexes("events")}
        self.assertIn("ix_events_child_ts_type", names)
        con = sqlite3.connect(f"{d}/legacy.db")
        self.assertEqual(con.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], len(MIGRATIONS))


class TestTotpFlow(unittest.TestCase):
    def test_totp_enable_login_and_cannot_be_reset_without_code(self):
        from fastapi.testclient import TestClient
        from ogk_server import security as S
        from ogk_server.app import Settings, create_app
        d = tempfile.mkdtemp()
        c = TestClient(create_app(Settings(data_dir=d, dev=True, dashboard_dir=os.path.join(_path.ROOT, "dashboard"))))
        c.post("/api/auth/register", json={"email": "t@x.vn", "password": "MatKhauDemo2026", "display_name": "T"})
        csrf = c.post("/api/auth/login", json={"email": "t@x.vn", "password": "MatKhauDemo2026"}).json()["csrf"]; h = {"X-CSRF-Token": csrf}
        sec = c.post("/api/auth/totp/setup", json={}, headers=h).json()["secret"]
        self.assertEqual(c.post("/api/auth/totp/enable", json={"code": "000000"}, headers=h).status_code, 400)
        self.assertEqual(c.post("/api/auth/totp/enable", json={"code": S.totp_code(sec)}, headers=h).status_code, 200)
        # kẻ chiếm phiên không thể đặt lại khóa (vô hiệu 2FA) nếu thiếu mã hiện tại
        self.assertEqual(c.post("/api/auth/totp/setup", json={}, headers=h).status_code, 403)
        self.assertEqual(c.post("/api/auth/totp/setup", json={"code": "000000"}, headers=h).status_code, 403)
        # đăng nhập từ nơi khác: thiếu/sai mã => 401, đúng mã => 200
        c2 = TestClient(c.app)
        body = {"email": "t@x.vn", "password": "MatKhauDemo2026"}
        self.assertEqual(c2.post("/api/auth/login", json=body).status_code, 401)
        self.assertEqual(c2.post("/api/auth/login", json={**body, "totp": "000000"}).status_code, 401)
        self.assertEqual(c2.post("/api/auth/login", json={**body, "totp": S.totp_code(sec)}).status_code, 200)


if __name__ == "__main__":
    unittest.main()
