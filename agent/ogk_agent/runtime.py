"""AgentRuntime: lắp ráp mọi thành phần và chạy các luồng (tick 1 s, đồng bộ 60 s, WebSocket, DNS proxy, API cục bộ)."""
from __future__ import annotations
import logging, os, socket, threading, time
from . import config as C
from .app_control import HashCache
from .dnsfilter import DnsFilter
from .dnsproxy import DnsProxy
from .enforcer import Enforcer
from .local_api import LocalApi
from .store import Store
from .sync import ApiClient, ApiError, ws_loop
from .timeguard import TimeGuard
from .upstream import AutoUpstream, DohUpstream, UdpUpstream
from .winplatform import ServicePlatform, TrayBridge, has_interactive_user, spawn_tray
from ogk_common.classify import load_classification
from ogk_common.policy import HEALTH_HOST, validate_policy, verify_envelope
from . import __version__

log = logging.getLogger("ogk.runtime")


class AgentRuntime:
    def __init__(self):
        self.cfg = C.load_config()
        self.sec = C.load_secrets()
        self.store = Store(str(C.home() / "agent.db"))
        self.tg = TimeGuard(self.store)
        self.bridge = TrayBridge()
        self.platform = ServicePlatform(self.bridge, enforce_admins=bool(self.cfg.get("enforce_admins")))
        self.enforcer = Enforcer(self.store, self.tg, self.platform, self.cfg["device_id"], self.cfg["child_id"], HashCache())
        self.client = ApiClient(self.cfg["server_url"], self.cfg["pin_sha256"], self.sec, on_secrets=C.save_secrets) if self.cfg["server_url"] else None
        host = (self.cfg["server_url"].split("//")[-1].split(":")[0]) if self.cfg["server_url"] else ""
        self.dnsfilter = DnsFilter(load_classification(), extra_allow=(host,) if host and not host.replace(".", "").isdigit() else ())
        mode = self.cfg.get("upstream_mode")
        upstream = (AutoUpstream(self.cfg["doh_url"], self.cfg.get("system_dns") or []) if mode == "auto"
                    else DohUpstream(self.cfg["doh_url"]) if mode == "doh" else UdpUpstream(self.cfg["upstream"]))
        self.upstream = upstream
        self.dns = DnsProxy(self.dnsfilter, upstream, self.enforcer.policy_for_dns,
                            lambda: self.enforcer.exhausted, self.enforcer.on_dns_decision, port=self.cfg["dns_port"])
        self.local = LocalApi(self, self.cfg["local_port"])
        self.stop = threading.Event()
        self.sync_now = threading.Event()
        self.acked: list[int] = []
        self.released = bool(self.cfg.get("released"))
        self.enforcer.released = self.released
        self.enforcer.observe_only = bool(self.cfg.get("observe_only"))
        self._releasing = False
        self.net_state = {"enabled": bool(self.cfg.get("enforce_network")) and os.name == "nt", "phase": "idle", "proxy": False, "browser": False,
                          "dns": False, "dns6": False, "firewall": False, "fw_mode": "", "fail_streak": 0, "error": "", "updated": 0.0}
        self._tray_fail = 0
        self._tray_since = time.monotonic() - 35        # lần kiểm tra Tray đầu tiên sau ~10 s (trước đây 45 s nên vừa cài xong chưa thấy biểu tượng)
        self._load_cached_policy()

    # ---------- chính sách ----------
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
        errs = validate_policy(env["policy"])
        if errs:     # chữ ký đúng nhưng nội dung hỏng: không nhận, giữ chính sách cũ (tick() sẽ không bị lỗi mỗi giây)
            log.error("Từ chối chính sách sai định dạng: %s", errs)
            self.enforcer.emit("quota_warning", "policy_rejected")
            return False
        cur = (self.enforcer.policy or {}).get("version", 0)
        if env["policy"]["version"] < cur:
            log.error("Từ chối chính sách cũ hơn (chống rollback)"); return False
        self.store.set("policy_env", env)
        self.enforcer.set_policy(env["policy"])
        if os.name == "nt" and self.net_state.get("dns"):          # luật chặn mới có hiệu lực ngay: xóa cache DNS của Windows
            from . import netenforce as N
            threading.Thread(target=N.flush_dns_cache, daemon=True, name="ogk-flush").start()
        return True

    # ---------- đồng bộ ----------
    def sync_once(self):
        if not self.client: return
        e = self.enforcer
        hb = {"status": e.state, "quota_used_sec": int(e.used_today()), "day": e._day(self.tg.now()),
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

    def handle_message(self, m: dict):
        if m.get("type") == "command":
            self.enforcer.apply_command(m["kind"], int(m.get("minutes") or 15))
            self.acked.append(m["id"])
            return {"type": "ack", "id": m["id"]}
        if m.get("type") == "policy_changed":
            self.sync_now.set()
        if m.get("type") == "released":                 # phụ huynh đã gỡ máy này trên dashboard
            self.release("parent_removed")

    def _sync_loop(self):
        while not self.stop.is_set():
            try: self.sync_once()
            except ApiError as ex:
                if ex.status == 410:                      # máy chủ báo thiết bị đã bị thu hồi / hồ sơ đã xóa
                    self.release("device_revoked"); return
                log.info("đồng bộ lỗi: %s", ex)
            except Exception as ex: log.info("đồng bộ lỗi (ngoại tuyến?): %s", ex)
            self.sync_now.wait(self.cfg["heartbeat_sec"]); self.sync_now.clear()

    # ---------- gỡ khỏi quản lý ----------
    def release(self, reason: str):
        """Phụ huynh đã gỡ máy (hoặc xóa hồ sơ): NHẢ mọi cưỡng chế một cách có kiểm soát – không để máy của trẻ bị kẹt luật vĩnh viễn.
        Hiện thông báo cho trẻ, trả DNS/tường lửa/chính sách trình duyệt, tắt tự khởi động rồi dừng."""
        if self._releasing: return                       # chỉ chạy một lần (vòng lặp kiểm tra tệp STOP gọi mỗi giây)
        self._releasing = True
        first = not self.released
        self.released = True; self.enforcer.released = True; self.enforcer.policy = None
        cfg = C.load_config(); cfg.update(released=True, enforce_network=False); C.save_config(cfg)
        if first:
            log.warning("Máy đã được gỡ khỏi quản lý (%s) – nhả toàn bộ cưỡng chế", reason)
            self.platform.notify("OpenGuard Kids đã được gỡ", "Bố/mẹ đã gỡ chương trình này khỏi máy. Máy của em trở về bình thường.", "info")
        threading.Thread(target=self._release_cleanup, args=(reason,), daemon=True, name="ogk-release").start()

    def _release_cleanup(self, reason: str = ""):
        time.sleep(6)                                    # để Tray kịp hiện thông báo
        try:
            from . import setup_core
            setup_core.release_system()                  # trả DNS TRƯỚC khi dừng DNS proxy => không mất mạng
        except Exception: log.exception("release_system")
        if reason in ("parent_removed", "device_revoked"):      # gỡ từ dashboard: xóa hẳn dịch vụ + chương trình + dữ liệu (tệp STOP khẩn cấp thì giữ lại để kiểm tra)
            try:
                from . import setup_core
                setup_core.remove_after_release()
            except Exception: log.exception("remove_after_release")
        self.stop.set()

    def _check_stop_file(self) -> bool:
        """LỐI THOÁT KHẨN CẤP: nếu có tệp %ProgramData%\\OpenGuardKids\\STOP thì agent tự nhả và dừng. Thư mục gốc chỉ SYSTEM/Administrators
        ghi được nên trẻ (tài khoản thường) không tạo được tệp này. Dùng khi bị khóa không vào được máy (xem docs/huong-dan/05_GO_KHAN_CAP.md)."""
        if not self.released and (C.home() / "STOP").exists():
            log.warning("Thấy tệp STOP – nhả toàn bộ cưỡng chế")
            self.release("stop_file"); return True
        return False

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

    # ---------- bật + giữ lọc web ở tầng mạng (chỉ khi cài đầy đủ: config enforce_network=true, chỉ Windows) ----------
    def _dns_selfcheck(self, timeout: float = 4.0) -> bool:
        """DNS proxy có trả lời một truy vấn thật không (cả phía upstream)? Chỉ khi có mới được đổi DNS của máy, để không làm trẻ mất mạng."""
        from .setup_core import wait_dns_ready
        return wait_dns_ready(self.cfg.get("dns_port", 53), timeout=timeout, attempt=max(3.0, timeout / 2))

    def _capture_system_dns(self) -> None:
        """Đọc DNS GỐC của máy (router/DHCP cấp) TRƯỚC khi đổi DNS sang 127.0.0.1 và dùng làm upstream dự phòng. Lưu vào config để dùng lại khi dịch vụ khởi động lại."""
        from . import netenforce as N
        if not isinstance(self.upstream, AutoUpstream): return
        servers = N.system_dns_servers()
        if servers:
            self.upstream.system_servers = servers
            cfg = C.load_config()
            if cfg.get("system_dns") != servers: cfg["system_dns"] = servers; C.save_config(cfg)
        elif not self.upstream.system_servers and self.cfg.get("system_dns"):
            self.upstream.system_servers = list(self.cfg["system_dns"])

    def _want_fw_mode(self) -> str:
        """'doh' = chặn MỌI cổng 53 ra ngoài (chỉ khi DoH thật sự đang chạy); 'udp' = chừa các máy chủ DNS đang dùng (agent vẫn hỏi qua UDP)."""
        mode = self.cfg.get("upstream_mode")
        if mode == "auto": return "doh" if self.upstream.active == "doh" else "udp"
        return "doh" if mode == "doh" else "udp"

    def _apply_firewall(self, mode: str) -> str:
        from . import netenforce as N
        allow = [] if mode == "doh" else (self.upstream.udp_servers() if isinstance(self.upstream, AutoUpstream) else self.cfg["upstream"])
        t0 = time.monotonic(); detail = N.install_dns_firewall(allow, mode)
        log.info("tường lửa (%s): %s (%.1fs)", mode, detail, time.monotonic() - t0)
        self.net_state["fw_mode"] = mode
        return detail

    def _system_resolver_ok(self, name: str = HEALTH_HOST, timeout: float = 6.0) -> bool:
        """Hệ điều hành (qua DNS máy = 127.0.0.1 -> proxy -> upstream) có phân giải được không? Gọi sau khi xả cache DNS để kết quả không bị cache che."""
        res: list[bool] = []
        def work():
            try: socket.getaddrinfo(name, 80, type=socket.SOCK_STREAM); res.append(True)
            except OSError: res.append(False)
        t = threading.Thread(target=work, daemon=True); t.start(); t.join(timeout)
        return bool(res and res[0])

    resolver_gap = 1.5          # giây giữa các lần thử lại kiểm tra Internet (Windows cần vài giây để dùng cấu hình DNS mới)

    def _internet_ok(self, attempts: int = 3) -> bool:
        """Sau khi đổi DNS máy: proxy trả lời VÀ hệ điều hành phân giải được. Thử tối đa `attempts` lần để tránh cầu dao ngắt nhầm vì độ trễ áp dụng cấu hình."""
        for i in range(attempts):
            if self._health_ok() and self._system_resolver_ok(): return True
            if i < attempts - 1 and self.stop.wait(self.resolver_gap): return False
        return False

    def _health_ok(self) -> bool:
        """Sức khỏe bộ lọc khi DNS máy ĐÃ trỏ vào proxy: proxy trả lời truy vấn thật qua upstream."""
        return self._dns_selfcheck(6.0)

    def _fail_open(self, reason: str) -> None:
        """CẦU DAO: bộ lọc hỏng khi DNS máy đang trỏ vào nó => máy MẤT INTERNET. Ưu tiên giữ Internet: trả DNS về như cũ, gỡ luật tường lửa, tạm dừng lọc web
        (thử lại sau một khoảng nghỉ tăng dần) và ghi sự kiện cho phụ huynh. Sự cố thật: DNS proxy hỏng nên không truy cập được web nào."""
        from . import netenforce as N
        st = self.net_state
        log.error("CẦU DAO: tạm tắt lọc web để giữ Internet – %s", reason)
        for fn in (N.remove_dns_firewall, N.restore_dns, N.flush_dns_cache):
            try: fn()
            except Exception: log.exception("fail-open %s", getattr(fn, "__name__", fn))
        wait = min(1800, st.get("_backoff", 300))
        st.update(dns=False, dns6=False, firewall=False, fw_mode="", proxy=False, phase="degraded", fail_streak=0, _backoff=min(1800, wait * 2), _retry_at=time.monotonic() + wait,
                  error=f"Bộ lọc web TẠM TẮT để không mất Internet ({reason}). Sẽ thử lại sau {int(wait // 60)} phút.", updated=time.time())
        self.enforcer.emit("quota_warning", "filter_degraded")

    def _net_guard_step(self) -> None:
        """Một vòng canh mạng. Khi DNS máy chưa đổi: proxy sẵn sàng -> (đọc DNS gốc) -> truy vấn thử -> chính sách trình duyệt -> DNS máy = 127.0.0.1 -> xả cache ->
        kiểm tra ra Internet được (nếu không: CẦU DAO). Khi DNS máy đã đổi: mỗi vòng kiểm sức khỏe; hỏng 2 lần liên tiếp => CẦU DAO.
        Tường lửa chỉ khi bật `enforce_firewall` (tùy chọn nâng cao)."""
        from . import netenforce as N
        st = self.net_state
        if self.released or not C.load_config().get("enforce_network"):
            st.update(enabled=False, phase="off"); return
        if time.monotonic() < st.get("_retry_at", 0):
            st["phase"] = "degraded"; return                                                       # đang nghỉ sau khi cầu dao ngắt
        st.update(enabled=True, phase="working")
        def fail(msg: str):
            up = self.upstream.describe() if isinstance(self.upstream, AutoUpstream) else {}
            why = "; ".join(f"{k}: {v}" for k, v in (up.get("errors") or {}).items() if v)
            st.update(phase="error", error=msg + (f" [{why}]" if why else ""), updated=time.time()); log.error("lọc web: %s", st["error"])
        try:
            if st["dns"]:
                if not self.dns.listening:
                    return self._fail_open(self.dns.error or "DNS proxy ngừng hoạt động")
                if self._health_ok():
                    st["fail_streak"] = 0
                else:
                    st["fail_streak"] = st.get("fail_streak", 0) + 1
                    if st.get("fw_mode") == "doh" and st["firewall"]:                              # DoH chết khi tường lửa chặn cổng 53: nới trước
                        log.warning("DoH không dùng được nhưng tường lửa đang chặn cổng 53 – nới sang chế độ udp để giữ kết nối Internet")
                        self._apply_firewall("udp")
                        if self._health_ok(): st["fail_streak"] = 0
                    if st["fail_streak"] >= 2:
                        return self._fail_open("DNS proxy không phân giải được tên miền nào qua upstream")
                    if st["fail_streak"]:
                        return fail("Kiểm tra sức khỏe bộ lọc thất bại, sẽ kiểm tra lại")
            else:
                if not self.dns.listening:
                    return fail(self.dns.error or "DNS proxy chưa chạy.")
                self._capture_system_dns()                                                         # chỉ khi DNS máy CHƯA bị ta đổi
                if not self._dns_selfcheck(15.0):
                    st["proxy"] = False
                    return fail("DNS proxy không phân giải được tên miền nào qua upstream nên CHƯA đổi DNS của máy (để không làm mất mạng).")
                st["proxy"] = True
            if not st["browser"]:
                try: N.set_browser_doh_policies(); st["browser"] = True
                except Exception as e: log.warning("chính sách trình duyệt: %s", e)               # không chí mạng
            want6 = bool(getattr(self.dns, "listening6", False))
            need6 = want6 and time.monotonic() >= st.get("_v6_retry_at", 0) and not N.dns6_is_loopback()
            if not N.dns_is_loopback() or need6:
                was_ok = st["dns"]
                N.set_dns_to_loopback(v6=True) if want6 else N.set_dns_to_loopback()
                if not N.dns_is_loopback():
                    st["dns"] = False
                    return fail("Không đặt được DNS của card mạng về 127.0.0.1.")
                if want6 and not N.dns6_is_loopback():          # card không nhận DNS IPv6 (IPv6 tắt…): không coi là lỗi, thử lại sau 5 phút
                    st["_v6_retry_at"] = time.monotonic() + 300
                    log.warning("Không đặt được DNS IPv6 = ::1 trên mọi card mạng (IPv6 có thể đang tắt); trình duyệt có thể lọt qua DNS IPv6 của router")
                st["dns6"] = want6 and N.dns6_is_loopback()
                st["dns"] = True
                if was_ok:
                    self.enforcer.emit("quota_warning", "dns_changed"); log.warning("DNS bị đổi khỏi 127.0.0.1 – đã đặt lại")
                N.flush_dns_cache()                                                                # xóa cache cũ: chặn có hiệu lực ngay, kiểm tra không bị cache che
                if not self._internet_ok():
                    return self._fail_open("sau khi đổi DNS máy không ra Internet được")          # KHÔNG để máy mất mạng
            st["dns"] = True
            if self.cfg.get("enforce_firewall") or C.load_config().get("enforce_firewall"):
                want = self._want_fw_mode()
                if not N.firewall_installed() or st.get("fw_mode") != want:
                    self._apply_firewall(want)
                    if not self._health_ok():                                                      # luật làm hỏng chính DNS proxy => gỡ ngay
                        N.remove_dns_firewall(); st["firewall"] = False; st["fw_mode"] = ""
                        return fail("Luật tường lửa làm DNS proxy ngừng hoạt động nên đã được gỡ (DNS vẫn lọc, nhưng ứng dụng tự đặt DNS riêng vẫn lọt).")
                st["firewall"] = True
            else:
                st["firewall"] = False
            st.update(phase="ok", error="", _backoff=300, updated=time.time())
        except Exception as e:
            fail(f"{type(e).__name__}: {e}")

    def _net_guard(self):
        interval = 3
        while not self.stop.wait(interval):
            try: self._net_guard_step()
            except Exception: log.exception("net guard")
            interval = 15 if self.net_state["phase"] == "ok" else 10                       # khi ổn vẫn kiểm sức khỏe mỗi 15 s (cầu dao)

    # ---------- chạy ----------
    def run(self):
        if self.released:                                # đã được gỡ từ trước: chỉ dọn lại cho chắc rồi thoát
            from . import setup_core
            try: setup_core.release_system()
            except Exception: log.exception("release_system")
            return
        with open(C.public_dir() / "local_token", "w") as f: f.write(self.local.token)     # Tray đọc được; secrets.bin thì không
        self.local.start(); self.dns.start()
        threading.Thread(target=self._sync_loop, daemon=True, name="ogk-sync").start()
        if self.cfg.get("enforce_network") and os.name == "nt":
            threading.Thread(target=self._net_guard, daemon=True, name="ogk-net").start()
        if self.client:
            threading.Thread(target=ws_loop, args=(self.client, self.handle_message, self.stop), daemon=True, name="ogk-ws").start()
        self.platform.notify("OpenGuard Kids đang chạy", "Chương trình giúp em dùng máy an toàn. Em bấm vào biểu tượng để xem nó ghi gì nhé.", "info")
        n = 0
        while not self.stop.is_set():
            t0 = time.monotonic()
            try:
                self._check_stop_file()
                self.enforcer.tick()
                n += 1
                if n % 5 == 0: self._tray_watchdog()
            except Exception: log.exception("tick")
            self.stop.wait(max(0.0, 1.0 - (time.monotonic() - t0)))
        self.dns.stop(); self.local.stop()
