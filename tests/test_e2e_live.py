"""Kịch bản tích hợp THẬT (không giả lập mạng): khởi động máy chủ FastAPI qua HTTPS (chứng chỉ tự ký, agent GHIM chứng chỉ),
ghép đôi một agent thật (tiến trình riêng, chạy được trên Linux/Codespaces vì dùng nền tảng giả cho phần khóa máy), rồi đo:
  - ghép đôi + nhịp tim; DNS proxy qua UDP thật (chặn / cho phép / SafeSearch / DoH);
  - chính sách đổi trên dashboard có hiệu lực (yêu cầu <= 60 s; đo thực tế qua WebSocket);
  - lệnh khẩn 'khóa ngay' (yêu cầu < 5 s) và 'mở khóa'; lệnh 'tạm nghỉ' dừng cả lọc DNS;
  - sự kiện về tới máy chủ, ghim chứng chỉ sai bị từ chối.
Kết quả đo in ra màn hình (dùng làm số liệu mẫu cho M4 – số liệu nộp bài phải đo trên máy Windows của nhóm)."""
import _path  # noqa
import http.client, json, os, random, re, shutil, socket, ssl, subprocess, sys, tempfile, time, unittest

import httpx

from ogk_agent import dnspacket as P
from ogk_common.policy import SLOTS_PER_DAY

ROOT = _path.ROOT
COMMON, AGENT, SERVER = (os.path.join(ROOT, d) for d in ("common", "agent", "server"))
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([COMMON, AGENT, SERVER]), "PYTHONUNBUFFERED": "1"}
ENV.pop("OGK_DEV", None)


def free_port(kind=socket.SOCK_STREAM) -> int:
    s = socket.socket(socket.AF_INET, kind); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def dns_query(name: str, port: int, qtype: int = P.A):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(3)
    try:
        s.sendto(P.build_query(random.randint(1, 65535), name, qtype), ("127.0.0.1", port))
        data, _ = s.recvfrom(4096)
        return data[3] & 0x0F, P.parse_answers(data)[1]
    finally:
        s.close()


def wait_for(fn, timeout, step=0.2):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        r = fn()
        if r:
            return time.monotonic() - t0
        time.sleep(step)
    return None


class LiveSystem(unittest.TestCase):
    measured: dict = {}

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ogk-e2e-")
        cls.procs, cls.logs = [], []
        cert_dir = os.path.join(cls.tmp, "srv")
        out = subprocess.run([sys.executable, os.path.join(SERVER, "gen_cert.py"), "127.0.0.1", cert_dir], capture_output=True, text=True, check=True).stdout
        cls.pin = re.search(r"[0-9a-f]{64}", out).group(0)
        cls.sport, cls.dns_port, cls.local_port, cls.up_port = free_port(), free_port(socket.SOCK_DGRAM), free_port(), free_port(socket.SOCK_DGRAM)
        cls.base = f"https://127.0.0.1:{cls.sport}"

        # máy chủ DNS "upstream" giả: trả 93.184.216.34 cho mọi tên (sandbox/CI không có Internet)
        import threading
        cls.up = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); cls.up.bind(("127.0.0.1", cls.up_port)); cls.up.settimeout(0.3)
        cls.up_stop = threading.Event()
        def serve():
            while not cls.up_stop.is_set():
                try: data, addr = cls.up.recvfrom(4096)
                except OSError: continue
                q = P.parse_question(data)
                cls.up.sendto(P._header(q, 0, 1) + q.raw + P.rr(b"\xc0\x0c", P.A, 60, bytes([93, 184, 216, 34])), addr)
        threading.Thread(target=serve, daemon=True).start()

        cls._spawn("server", [sys.executable, "-m", "uvicorn", "ogk_server.main:app", "--app-dir", SERVER, "--host", "127.0.0.1", "--port", str(cls.sport),
                              "--ssl-keyfile", os.path.join(cert_dir, "server.key"), "--ssl-certfile", os.path.join(cert_dir, "server.crt")],
                   {**ENV, "OGK_DATA_DIR": os.path.join(cls.tmp, "srvdata")})
        cls.parent = httpx.Client(base_url=cls.base, verify=False, timeout=10)
        assert wait_for(lambda: cls._up(), 25), "máy chủ không khởi động được:\n" + cls.log("server")
        cls.parent.post("/api/auth/register", json={"email": "e2e@demo.vn", "password": "MatKhauDemo2026", "display_name": "Mẹ Lan"}).raise_for_status()
        csrf = cls.parent.post("/api/auth/login", json={"email": "e2e@demo.vn", "password": "MatKhauDemo2026"}).json()["csrf"]
        cls.h = {"X-CSRF-Token": csrf}
        cls.cid = cls.parent.post("/api/children", json={"name": "Bé An", "age_band": "6-11"}, headers=cls.h).json()["id"]
        # chính sách thử: cho dùng cả ngày để kết quả không phụ thuộc giờ chạy test
        pol = cls.parent.get(f"/api/children/{cls.cid}/policy").json()
        pol["schedule"] = ["1" * SLOTS_PER_DAY] * 7; pol["daily_quota_min"] = {"weekday": 1440, "weekend": 1440}
        cls.parent.put(f"/api/children/{cls.cid}/policy", json=pol, headers=cls.h).raise_for_status()

        cls.home = os.path.join(cls.tmp, "agent_home")
        aenv = {**ENV, "OGK_HOME": cls.home}
        code = cls._pair_code()
        r = subprocess.run([sys.executable, "-m", "ogk_agent", "enroll", "--server", cls.base, "--pin", cls.pin, "--code", code], env=aenv, cwd=cls.tmp, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        for k, v in (("dns_port", cls.dns_port), ("local_port", cls.local_port), ("upstream", json.dumps([f"127.0.0.1:{cls.up_port}"]))):
            subprocess.run([sys.executable, "-m", "ogk_agent", "config", "set", k, str(v)], env=aenv, cwd=cls.tmp, check=True, capture_output=True)
        cls._spawn("agent", [sys.executable, "-m", "ogk_agent", "run"], aenv)
        cls.local_token_file = os.path.join(cls.home, "public", "local_token")
        assert wait_for(lambda: cls._agent_state(), 25), "agent không khởi động được:\n" + cls.log("agent")

    # ---- tiện ích ----
    @classmethod
    def _spawn(cls, name, cmd, env):
        f = open(os.path.join(cls.tmp, f"{name}.log"), "wb"); cls.logs.append(f)
        cls.procs.append(subprocess.Popen(cmd, env=env, cwd=cls.tmp, stdout=f, stderr=subprocess.STDOUT))

    @classmethod
    def log(cls, name):
        try: return open(os.path.join(cls.tmp, f"{name}.log"), encoding="utf-8", errors="replace").read()[-2500:]
        except OSError: return ""

    @classmethod
    def _up(cls):
        try: return cls.parent.get("/login").status_code == 200
        except httpx.HTTPError: return False

    @classmethod
    def _pair_code(cls):
        return cls.parent.post(f"/api/children/{cls.cid}/pairing-code", headers=cls.h).json()["code"]

    @classmethod
    def _agent_status(cls):
        tok = open(cls.local_token_file).read().strip()
        c = http.client.HTTPConnection("127.0.0.1", cls.local_port, timeout=2)
        c.request("GET", "/api/status", headers={"X-OGK-Token": tok}); return json.loads(c.getresponse().read())

    @classmethod
    def _agent_state(cls):
        """Gọi API cục bộ của agent bằng token ở thư mục public (đúng như Tray làm)."""
        try:
            tok = open(cls.local_token_file).read().strip()
            c = http.client.HTTPConnection("127.0.0.1", cls.local_port, timeout=2)
            c.request("GET", "/api/status", headers={"X-OGK-Token": tok}); r = c.getresponse()
            return json.loads(r.read())["state"] if r.status == 200 else None
        except (OSError, ValueError, KeyError):
            return None

    def _devices(self):
        return self.parent.get("/api/children").json()[0]["devices"]

    def _command(self, kind, minutes=15):
        return self.parent.post(f"/api/devices/{self._devices()[0]['id']}/commands", json={"kind": kind, "minutes": minutes}, headers=self.h)

    @classmethod
    def tearDownClass(cls):
        cls.up_stop.set()
        for p in reversed(cls.procs):
            p.terminate()
        for p in cls.procs:
            try: p.wait(5)
            except subprocess.TimeoutExpired: p.kill()
        for f in cls.logs: f.close()
        cls.up.close(); cls.parent.close()
        print("\n[ĐO] " + json.dumps(cls.measured, ensure_ascii=False))
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ---- kịch bản (thứ tự theo tên) ----
    def test_01_enrolled_agent_sends_heartbeat(self):
        self.assertTrue(wait_for(lambda: self._devices() and self._devices()[0]["last_seen"] > 0, 15), "chưa thấy nhịp tim\n" + self.log("agent"))
        self.assertIsNotNone(wait_for(lambda: self._agent_state() == "ok", 15), f"agent chưa nhận chính sách (state={self._agent_state()})\n" + self.log("agent"))

    def test_01b_status_exposes_dns_proxy_and_network_state(self):
        st = self._agent_status()
        self.assertTrue(st["dns_proxy"]["listening"]); self.assertEqual(st["dns_proxy"]["port"], self.dns_port)
        self.assertEqual(st["network"]["enabled"], False); self.assertEqual(st["upstream"]["mode"], "udp")                                               # Linux/chế độ thử: không bật tầng mạng

    def test_02_dns_blocks_social_with_nxdomain(self):
        rcode, ans = dns_query("m.facebook.com", self.dns_port)
        self.assertEqual((rcode, ans), (3, []))

    def test_02b_dns_query_tool_reports_blocked_and_allowed(self):
        """Công cụ tools/dns_query.py (dùng khi thử trên Windows) in BI CHAN / CHO PHEP và mã thoát tương ứng."""
        tool = os.path.join(ROOT, "tools", "dns_query.py")
        r = subprocess.run([sys.executable, tool, "facebook.com", "--port", str(self.dns_port)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 3); self.assertIn("BI CHAN", r.stdout)
        r = subprocess.run([sys.executable, tool, "hcmus.edu.vn", "--port", str(self.dns_port)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0); self.assertIn("CHO PHEP", r.stdout)

    def test_03_dns_allows_education_and_forwards_upstream(self):
        rcode, ans = dns_query("vietjack.com", self.dns_port)
        self.assertEqual(rcode, 0); self.assertEqual(ans[0][2], bytes([93, 184, 216, 34]))
        self.assertEqual(dns_query("hcmus.edu.vn", self.dns_port)[0], 0)           # NT6: trường học luôn được phép

    def test_04_safesearch_rewrites_google_to_cname(self):
        rcode, ans = dns_query("www.google.com", self.dns_port)
        self.assertEqual(rcode, 0); self.assertEqual(ans[0][0], P.CNAME)

    def test_05_doh_endpoint_blocked(self):
        self.assertEqual(dns_query("dns.google", self.dns_port)[0], 3)
        self.assertEqual(dns_query("use-application-dns.net", self.dns_port)[0], 3)

    def test_06_policy_change_takes_effect_within_60s(self):
        pol = self.parent.get(f"/api/children/{self.cid}/policy").json()
        pol["domain_rules"] = [{"domain": "vietjack.com", "action": "block"}]
        t0 = time.monotonic(); self.parent.put(f"/api/children/{self.cid}/policy", json=pol, headers=self.h).raise_for_status()
        dt = wait_for(lambda: dns_query("vietjack.com", self.dns_port)[0] == 3, 60, 0.1)
        self.assertIsNotNone(dt, "chính sách không có hiệu lực trong 60 s\n" + self.log("agent"))
        self.measured["policy_apply_sec"] = round(time.monotonic() - t0, 2)
        self.assertLess(self.measured["policy_apply_sec"], 20, "lẽ ra ~1–2 s nhờ WebSocket; chậm nghĩa là WebSocket hỏng và chỉ còn nhịp tim 60 s")

    def test_07_emergency_lock_under_5_seconds_then_unlock(self):
        t0 = time.monotonic(); self.assertEqual(self._command("lock").status_code, 200)
        self.assertIsNotNone(wait_for(lambda: self._agent_state() == "locked", 5, 0.05), "khóa ngay không có hiệu lực < 5 s\n" + self.log("agent"))
        self.measured["lock_command_sec"] = round(time.monotonic() - t0, 2)
        self._command("unlock")
        self.assertIsNotNone(wait_for(lambda: self._agent_state() == "ok", 5, 0.05))

    def test_08_events_reach_server_and_schema_is_minimal(self):
        self.parent.put(f"/api/children/{self.cid}/policy", json=self.parent.get(f"/api/children/{self.cid}/policy").json(), headers=self.h)   # kích hoạt đồng bộ ngay
        ok = wait_for(lambda: self.parent.get(f"/api/children/{self.cid}/report?days=1").json()["blocked"] >= 1, 20, 0.3)
        self.assertIsNotNone(ok, "sự kiện chặn chưa về máy chủ\n" + self.log("agent"))
        aud = self.parent.get(f"/api/children/{self.cid}/audit").json()["items"]
        self.assertIn("device_enrolled", [a["action"] for a in aud]); self.assertIn("policy_updated", [a["action"] for a in aud])

    def test_09_wrong_pin_is_refused(self):
        r = subprocess.run([sys.executable, "-m", "ogk_agent", "enroll", "--server", self.base, "--pin", "0" * 64, "--code", self._pair_code()],
                           env={**ENV, "OGK_HOME": os.path.join(self.tmp, "other")}, cwd=self.tmp, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0); self.assertIn("ghim", r.stderr)

    def test_10_parent_pause_suspends_dns_filter(self):
        pol = self.parent.get(f"/api/children/{self.cid}/policy").json(); pol["domain_rules"] = []
        self.parent.put(f"/api/children/{self.cid}/policy", json=pol, headers=self.h)
        self.assertIsNotNone(wait_for(lambda: dns_query("facebook.com", self.dns_port)[0] == 3, 15, 0.2))
        self._command("pause", 15)
        self.assertIsNotNone(wait_for(lambda: dns_query("facebook.com", self.dns_port)[0] == 0, 6, 0.2), "tạm nghỉ phải dừng cả lọc DNS")

    def test_11_removing_device_makes_agent_release_itself(self):
        """Phụ huynh gỡ máy trên dashboard => máy được báo ngay qua WebSocket, tự nhả (state=released), dừng tiến trình; khởi động lại thì thoát luôn."""
        dev_id = self._devices()[0]["id"]
        r = self.parent.delete(f"/api/devices/{dev_id}", headers=self.h); self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["agent_notified"], "máy đang trực tuyến phải được báo ngay")
        self.assertIsNotNone(wait_for(lambda: self._agent_state() == "released", 6), "agent không chuyển sang released\n" + self.log("agent"))
        agent = self.procs[-1]
        self.assertIsNotNone(wait_for(lambda: agent.poll() is not None, 20, 0.3), "agent không tự dừng sau khi nhả\n" + self.log("agent"))
        self.assertTrue(json.load(open(os.path.join(self.home, "config.json")))["released"])
        self.assertEqual(dns_probe_closed(self.dns_port), True)                                          # DNS proxy đã tắt
        again = subprocess.run([sys.executable, "-m", "ogk_agent", "run"], env={**ENV, "OGK_HOME": self.home}, cwd=self.tmp, capture_output=True, timeout=20)
        self.assertEqual(again.returncode, 0)                                                            # đã released: không cưỡng chế lại


def dns_probe_closed(port: int) -> bool:
    try: dns_query("example.com", port); return False
    except OSError: return True


if __name__ == "__main__":
    unittest.main(verbosity=2)
