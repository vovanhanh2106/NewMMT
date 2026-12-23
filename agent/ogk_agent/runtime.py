"""AgentRuntime: lắp ráp mọi thành phần và chạy các luồng (tick 1 s, đồng bộ 60 s, WebSocket, DNS proxy, API cục bộ)."""
from __future__ import annotations
import logging, os, threading, time
from . import config as C
from .app_control import HashCache
from .dnsfilter import DnsFilter
from .dnsproxy import DnsProxy
from .enforcer import Enforcer
from .local_api import LocalApi
from .store import Store
from .sync import ApiClient, ApiError, ws_loop
from .timeguard import TimeGuard
from .release import release_machine
from .upstream import UdpUpstream, DohUpstream
from .winplatform import ServicePlatform, TrayBridge, has_interactive_user, spawn_tray
from ogk_common.classify import load_classification
from ogk_common.policy import verify_envelope
from . import __version__

log = logging.getLogger("ogk.runtime")


class AgentRuntime:
    def __init__(self):
        self.cfg = C.load_config()
        self.sec = C.load_secrets()
        self.store = Store(str(C.home() / "agent.db"))
        self.tg = TimeGuard(self.store)
        self.bridge = TrayBridge()
        self.platform = ServicePlatform(self.bridge)
        self.enforcer = Enforcer(self.store, self.tg, self.platform, self.cfg["device_id"], self.cfg["child_id"], HashCache())
        self.client = ApiClient(self.cfg["server_url"], self.cfg["pin_sha256"], self.sec, on_secrets=C.save_secrets) if self.cfg["server_url"] else None
        host = (self.cfg["server_url"].split("//")[-1].split(":")[0]) if self.cfg["server_url"] else ""
        self.dnsfilter = DnsFilter(load_classification(), extra_allow=(host,) if host and not host.replace(".", "").isdigit() else ())
        self.dns = DnsProxy(self.dnsfilter, DohUpstream(), lambda: self.enforcer.policy,
                            lambda: self.enforcer.exhausted, self.enforcer.on_dns_decision, port=self.cfg["dns_port"])
        self.local = LocalApi(self, self.cfg["local_port"])
        self.stop = threading.Event()
        self.sync_now = threading.Event()
        self.acked: list[int] = []
        self._tray_fail = 0
        self._released = False
        self._tray_since = time.monotonic()
        self._load_cached_policy()

    # ---------- chính sách ----------
    def _dns_watchdog_loop(self):
        if os.name != "nt":
            return
        from . import netenforce as N
        if not self._released:
            try:
                N.install_dns_firewall([])
            except Exception:
                log.exception("install_dns_firewall")
        while not self.stop.wait(10) and not self._released:
            try:
                if not N.dns_is_loopback() and not self._released:
                    log.warning("Phát hiện DNS bị đổi khỏi 127.0.0.1 – tự khôi phục")
                    N.set_dns_to_loopback()
                    self.enforcer.emit("quota_warning", "dns_changed")
            except Exception:
                log.exception("dns_watchdog")
    def _load_cached_policy(self):
        env = self.store.get("policy_env")
        if env and self.sec:
            try:
                if verify_envelope(env, C.policy_key(self.sec), self.cfg["device_id"]):
                    self.enforcer.set_policy(env["policy"], synced=False)
                    self.enforcer.last_sync_ts = self.store.get("last_sync") or self.tg.now()
            except Exception:
                log.exception("chính sách cache hỏng")

    def _accept_policy(self, env: dict) -> bool:
        key = C.policy_key(self.sec)
        if not verify_envelope(env, key, self.cfg["device_id"]):
            log.error("Từ chối chính sách: chữ ký không hợp lệ")
            self.enforcer.emit("quota_warning", "policy_rejected")
            return False
        cur = (self.enforcer.policy or {}).get("version", 0)
        if env["policy"]["version"] < cur:
            log.error("Từ chối chính sách cũ hơn (chống rollback)"); return False
        self.store.set("policy_env", env)
        self.enforcer.set_policy(env["policy"])
        return True

    # ---------- đồng bộ ----------
    def sync_once(self):
        if not self.client: return
        e = self.enforcer
        day = e._day(self.tg.now())
        hb = {"status": e.state, "quota_used_sec": int(e.used_today()), "day": e._day(self.tg.now()),"bonus_sec": int(self.store.usage_get(day, "_bonus")),
              "policy_version": (e.policy or {}).get("version", 0), "acked": self.acked, "agent_version": __version__}
        res = self.client.heartbeat(hb)
        self.acked = []
        self.tg.sync_server(res["server_time"])
        if res.get("policy_version", 0) != hb["policy_version"]:
            self._accept_policy(self.client.get_policy())
        for cmd in res.get("commands", []):
            self.handle_message({"type": "command", **cmd})
        self.flush_events()
        e.mark_synced(); self.store.set("last_sync", e.last_sync_ts)

    def flush_events(self):
        bid, rows = self.store.freeze_batch()
        if bid:
            self.client.post_events(bid, rows)
            self.store.ack_batch(bid)

    def release(self, reason: str) -> None:
        """Hồ sơ của máy này đã bị phụ huynh xóa: ngừng áp dụng luật, tự tháo khỏi máy, báo cho con rồi dừng."""
        if self._released: return
        self._released = True
        log.warning("Hồ sơ đã bị xóa trên máy chủ (%s) – tháo agent khỏi máy", reason)
        self.platform.notify("Hồ sơ của em đã được xóa", "Bố/Mẹ đã xóa hồ sơ của em khỏi hệ thống. Chương trình sẽ ngừng áp dụng luật và tự gỡ khỏi máy này.", "info")
        self.enforcer.released = True; self.enforcer.policy = None; self.enforcer.state = "released"; self.client = None
        problems = release_machine(self.store)
        if problems: log.warning("Một số bước tháo máy chưa làm được: %s", problems)
        t = threading.Timer(10.0, self.stop.set); t.daemon = True; t.start()     # chờ vài giây để Tray kịp báo cho con
        
    def handle_message(self, m: dict):
        if m.get("type") == "command" and m.get("kind") == "release":
            self.release("lệnh từ máy chủ"); return {"type": "ack", "id": m.get("id", 0)}
        if m.get("type") == "command":
            self.enforcer.apply_command(m["kind"], int(m.get("minutes") or 15))
            self.acked.append(m["id"])
            self.sync_now.set()
            return {"type": "ack", "id": m["id"]}
        if m.get("type") == "policy_changed":
            self.sync_now.set()

    def _sync_loop(self):
        while not self.stop.is_set():
            try: self.sync_once()
            except ApiError as ex:
                if ex.status == 410: self.release("máy chủ báo hồ sơ đã bị xóa"); return
                log.info("đồng bộ lỗi: %s", ex)
            except Exception as ex: log.info("đồng bộ lỗi (ngoại tuyến?): %s", ex)
            self.sync_now.wait(self.cfg["heartbeat_sec"]); self.sync_now.clear()

    # ---------- phục vụ trang cho trẻ ----------
    def local_requests(self):
        try: return self.client.get_requests()["items"] if self.client else []
        except Exception: return []

    def summary(self):
        try: return self.client.get_summary(1)
        except Exception: return {"total_sec": self.enforcer.used_today(), "blocked": 0, "top_apps": [], "top_domains": []}

    def audit(self):
        try: return self.client.get_audit()["items"]
        except Exception: return []

    def child_request(self, kind: str, subject: str, note: str) -> bool:
        if kind not in ("more_time", "unblock") or not self.client: return False
        if kind == "more_time": subject = subject if subject.isdigit() and 1 <= int(subject) <= 240 else "15"
        self.enforcer.emit("unlock_request", "more_time" if kind == "more_time" else (subject if "." in subject else "unblock"))
        try: self.client.post_request(kind, subject, note); return True
        except Exception: return False

    # ---------- chống lạm dụng (stalkerware): tray phải hiện, nếu không agent tự dừng ----------
    def _tray_watchdog(self):
        if not has_interactive_user() or self.bridge.alive(15):
            self._tray_fail, self._tray_since = 0, time.monotonic(); return
        if time.monotonic() - self._tray_since < 45: return
        self._tray_fail += 1; self._tray_since = time.monotonic()
        self.enforcer.emit("quota_warning", "tray_missing")
        if self._tray_fail >= 3 or not spawn_tray():
            if self._tray_fail >= 3:
                self.enforcer.emit("quota_warning", "agent_stopped")
                try: self.flush_events()
                except Exception: pass
                log.error("Không hiển thị được biểu tượng khay – agent tự dừng (NT1)")
                self.stop.set()

    def run(self, on_ready=None):
        token_file = C.home() / "local_token"
        token_file.write_text(self.local.token, encoding="utf-8")
        if os.name == "nt":
            import subprocess
            subprocess.run(["icacls", str(token_file), "/grant", "*S-1-5-32-545:R"], capture_output=True)
        try:
            import psutil; boot = psutil.boot_time()
        except Exception:
            boot = None
        self.enforcer.check_previous_run(boot)
        try:
            self.local.start()
            self.dns.start()
            threading.Thread(target=self._dns_watchdog_loop, daemon=True, name="ogk-dns-watch").start()
        except Exception:
            try: self.dns.stop()
            except Exception: pass
            try: self.local.stop()
            except Exception: pass
            raise
        if on_ready is not None:
            on_ready()
        threading.Thread(target=self._sync_loop, daemon=True, name="ogk-sync").start()
        if self.client:
            threading.Thread(target=ws_loop, args=(self.client, self.handle_message, self.stop), daemon=True, name="ogk-ws").start()
        self.platform.notify("OpenGuard Kids đang chạy", "Chương trình giúp em dùng máy an toàn. Em bấm vào biểu tượng để xem nó ghi gì nhé.", "info")
        n = 0
        try:
            while not self.stop.is_set():
                if os.name == "nt" and not self._released and n % 30 == 0:
                    from . import netenforce as N
                    if not N.dns_is_loopback():
                        log.warning("DNS bi lech khoi loopback - tu dong ep lai 127.0.0.1")
                        N.set_dns_to_loopback()
                t0 = time.monotonic()
                try:
                    self.enforcer.tick()
                    n += 1
                    if n % 5 == 0: self._tray_watchdog()
                except Exception: log.exception("tick")
                self.stop.wait(max(0.0, 1.0 - (time.monotonic() - t0)))
        finally:
            if hasattr(self.enforcer, "touch_alive"):
                self.enforcer.touch_alive()
            self.dns.stop()
            self.local.stop()

