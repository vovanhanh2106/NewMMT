"""Bản 1.4: tên miền tự kiểm tra không bị chặn/đếm, DNS proxy nghe IPv6, gỡ máy xóa hẳn chương trình."""
import _path  # noqa
import base64, os, socket, tempfile, unittest
from unittest import mock

from helpers import make_env
from ogk_agent import dnspacket as P
from ogk_agent.dnsfilter import DnsFilter
from ogk_agent.dnsproxy import DnsProxy
from ogk_common.policy import HEALTH_HOST, default_policy


class TestHealthHost(unittest.TestCase):
    def test_health_host_never_blocked_and_never_counted(self):
        pol = default_policy(1); pol["domain_rules"] = [{"domain": "example.com", "action": "block"}, {"domain": "msftconnecttest.com", "action": "block"}]
        d = DnsFilter({}).decide(HEALTH_HOST, pol)
        self.assertEqual((d.action, d.rule), ("forward", "always_allow"))
        clk, store, plat, enf = make_env()
        enf.on_dns_decision(d)
        self.assertEqual(store.pending_events(), 0)                      # không sinh sự kiện => dashboard không đếm sai

    def test_wait_dns_ready_uses_health_host(self):
        from ogk_agent import setup_core
        seen = []
        def handle(data):
            q = P.parse_question(data); seen.append(q.name); return P.build_rcode(q, 0)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.settimeout(3)
        import threading
        def srv():
            data, addr = s.recvfrom(4096); s.sendto(handle(data), addr)
        threading.Thread(target=srv, daemon=True).start()
        self.assertTrue(setup_core.wait_dns_ready(port, timeout=5, attempt=2)); s.close()
        self.assertEqual(seen, [HEALTH_HOST])


class _Up:
    def query(self, raw): return raw


class TestIpv6Listener(unittest.TestCase):
    def test_proxy_answers_on_ipv6_loopback(self):
        try:
            t = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM); t.bind(("::1", 0)); t.close()
        except OSError:
            self.skipTest("máy thử không có IPv6 loopback")
        tmp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); tmp.bind(("127.0.0.1", 0)); port = tmp.getsockname()[1]; tmp.close()
        pol = default_policy(1)
        px = DnsProxy(DnsFilter({"facebook.com": "social"}), _Up(), lambda: pol, lambda: frozenset(), port=port)
        px.start()
        for _ in range(50):
            if px.listening6: break
            import time; time.sleep(0.1)
        self.assertTrue(px.listening6)
        c = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM); c.settimeout(3)
        c.sendto(P.build_query(5, "facebook.com", P.A), ("::1", port)); data, _ = c.recvfrom(4096)
        self.assertEqual(data[3] & 15, 3)                                 # NXDOMAIN: IPv6 cũng bị lọc
        px.stop()


class TestReleaseRemoval(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(); os.environ["OGK_HOME"] = self.home
    def tearDown(self): os.environ.pop("OGK_HOME", None)

    def _rt(self):
        from ogk_agent import config as C
        from ogk_agent.runtime import AgentRuntime
        C.save_secrets({"policy_key": base64.b64encode(os.urandom(32)).decode()}); cfg = C.load_config(); cfg["device_id"] = 7; C.save_config(cfg)
        return AgentRuntime()

    def test_parent_removal_deletes_program_but_stop_file_keeps_it(self):
        from ogk_agent import setup_core
        for reason, expect in (("parent_removed", 1), ("device_revoked", 1), ("stop_file", 0)):
            rt = self._rt()
            with mock.patch("time.sleep"), mock.patch.object(setup_core, "release_system"), mock.patch.object(setup_core, "remove_after_release") as rm:
                rt._release_cleanup(reason)
            self.assertEqual(rm.call_count, expect, reason); self.assertTrue(rt.stop.is_set())


if __name__ == "__main__":
    unittest.main()
