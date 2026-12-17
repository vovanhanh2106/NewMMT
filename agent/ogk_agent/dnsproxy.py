"""DNS proxy cục bộ 127.0.0.1:53 (UDP). Đường đi gói tin: stub resolver -> proxy -> DnsFilter -> upstream/NXDOMAIN (M1)."""
from __future__ import annotations
import logging, random, socket, threading
from concurrent.futures import ThreadPoolExecutor
from . import dnspacket as P
from .dnsfilter import DnsFilter

log = logging.getLogger("ogk.dns")


class DnsProxy:
    def __init__(self, flt: DnsFilter, upstream, get_policy, get_exhausted, on_decision=None, host="127.0.0.1", port=53):
        self.flt, self.up, self.get_policy, self.get_exhausted, self.on_decision = flt, upstream, get_policy, get_exhausted, on_decision
        self.host, self.port = host, port
        self.sock: socket.socket | None = None
        self._stop = threading.Event()
        self.pool = ThreadPoolExecutor(max_workers=16)
        self.retry_sec = 5.0            # khoảng chờ giữa các lần thử bind lại
        self.listening = False          # đã bind được cổng chưa
        self.sock6: socket.socket | None = None
        self.listening6 = False         # đã bind được ::1 (IPv6 loopback) chưa. Windows ưu tiên máy chủ DNS IPv6 do router cấp (RDNSS/DHCPv6):
        self.host6 = "::1" if host == "127.0.0.1" and port else ""   # nếu chỉ lọc IPv4 thì trình duyệt vẫn lọt qua bộ lọc bằng DNS IPv6 của router
        self.error = ""                 # lý do nếu chưa bind được (vd. cổng 53 đang bị chương trình khác chiếm)

    def handle(self, data: bytes) -> bytes | None:
        try:
            q = P.parse_question(data)
        except ValueError:
            return None
        policy = self.get_policy()
        if q.qtype not in (P.A, P.AAAA) and policy is not None:
            # loại bản ghi khác (MX, TXT, HTTPS…) vẫn phải qua bộ lọc theo tên
            pass
        dec = self.flt.decide(q.name, policy or {}, self.get_exhausted()) if policy else None
        if dec is None:
            return self._forward(data, q)
        if self.on_decision:
            try: self.on_decision(dec)
            except Exception: log.exception("on_decision")
        if dec.action == "block":
            return P.build_rcode(q, 3)                     # NXDOMAIN + hiển thị lý do qua Tray (NT4)
        if dec.action == "rewrite" and q.qtype in (P.A, P.AAAA):
            try:
                up = self.up.query(P.build_query(random.randint(0, 65535), dec.target, q.qtype))
                rcode, ans = P.parse_answers(up)
                recs = [a for a in ans if a[0] == q.qtype]
                if rcode == 0 and recs:
                    return P.build_rewrite(q, dec.target, recs)
            except Exception:
                log.exception("rewrite thất bại")
            return P.build_rcode(q, 2)
        return self._forward(data, q)

    def _forward(self, data: bytes, q) -> bytes:
        try:
            return self.up.query(data)
        except Exception:
            return P.build_rcode(q, 2)                      # SERVFAIL

    def _bind(self) -> bool:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.bind((self.host, self.port))
        except OSError as e:
            s.close()
            self.listening, self.error = False, f"Không mở được {self.host}:{self.port}/UDP ({e.strerror or e}). Có thể cổng đang bị chương trình khác chiếm (Docker, WSL, Internet Connection Sharing…)."
            return False
        s.settimeout(0.5); self.sock = s; self.listening, self.error = True, ""
        return True

    def _bind6(self) -> bool:
        """Nghe thêm ở [::1]:port. Không bắt buộc: máy tắt IPv6 thì bỏ qua (listening6 = False và agent sẽ không đặt DNS IPv6 = ::1)."""
        if not self.host6 or not socket.has_ipv6:
            return False
        s = None
        try:
            s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
            try: s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            except (OSError, AttributeError): pass
            s.bind((self.host6, self.port)); s.settimeout(0.5)
        except OSError as e:
            if s: s.close()
            log.info("không nghe được [%s]:%s (%s) – chỉ lọc DNS IPv4", self.host6, self.port, e)
            return False
        self.sock6, self.listening6 = s, True
        return True

    def _serve6(self):
        sock = self.sock6
        while not self._stop.is_set():
            try:
                data, addr = sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                break
            self.pool.submit(self._work, data, addr, sock)

    def serve_forever(self):
        while not self._stop.is_set() and not self._bind():           # trước đây lỗi bind làm luồng chết IM LẶNG => không bao giờ lọc được
            log.error(self.error)
            self._stop.wait(self.retry_sec)
        if self.sock is None: return
        if self._bind6():
            threading.Thread(target=self._serve6, daemon=True, name="ogk-dns6").start()
        while not self._stop.is_set():
            try:
                data, addr = self.sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                break
            self.pool.submit(self._work, data, addr, self.sock)

    def _work(self, data, addr, sock=None):
        sock = sock or self.sock
        resp = self.handle(data)
        if resp and sock:
            try: sock.sendto(resp, addr)
            except OSError: pass

    def start(self) -> threading.Thread:
        t = threading.Thread(target=self.serve_forever, daemon=True, name="ogk-dns")
        t.start()
        return t

    def stop(self):
        self._stop.set()
        for sk in (self.sock, self.sock6):
            if sk:
                try: sk.close()
                except OSError: pass
