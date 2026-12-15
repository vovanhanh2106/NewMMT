"""Truy vấn DNS phía trên: UDP (có fallback TCP) hoặc DoH do chính agent thực hiện.
DoH cho phép firewall chặn MỌI cổng 53 ra ngoài (kể cả khi trẻ/ứng dụng tự đặt 8.8.8.8) mà bộ lọc của agent vẫn phân giải được."""
from __future__ import annotations
import http.client, select, socket, ssl, struct, threading, time
from urllib.parse import urlparse


def ca_context() -> ssl.SSLContext:
    """TLS xác thực bằng kho chứng chỉ của Windows CỘNG bộ chứng chỉ `certifi` đóng gói kèm chương trình.
    Sự cố thật: dịch vụ (SYSTEM) trên máy thiếu chứng chỉ gốc báo 'unable to get local issuer certificate' nên DoH và mọi kết nối TLS tới CA không có trong kho đều hỏng."""
    ctx = ssl.create_default_context(); ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        import certifi
        ctx.load_verify_locations(cafile=certifi.where())
    except Exception:
        pass
    return ctx


def split_server(s: str) -> tuple[str, int]:
    """'1.1.1.1' -> ('1.1.1.1', 53); '127.0.0.1:5300' -> ('127.0.0.1', 5300) (cổng tùy chọn để thử nghiệm)."""
    host, sep, port = s.rpartition(":")
    return (host, int(port)) if sep and host and port.isdigit() and s.count(":") == 1 else (s, 53)


class UdpUpstream:
    """DNS UDP (fallback TCP khi bị cắt). Hỏi nhiều máy chủ KIỂU 'HEDGED': gửi cho máy chủ đầu, nếu sau `hedge` giây chưa có đáp thì gửi thêm máy chủ kế tiếp
    (vẫn giữ các ổ cắm trước), lấy đáp ÁN ĐẾN TRƯỚC. Bản cũ hỏi tuần tự, mỗi máy chủ chờ 2 s: một DNS chậm/chết làm MỌI tra cứu quá hạn (mất Internet).
    Máy chủ trả lời gần nhất được ưu tiên ở lần sau (`last_ok`)."""
    def __init__(self, servers: list[str], timeout: float = 2.5, hedge: float = 0.4, prefer: tuple[str, int] | None = None):
        self.servers, self.timeout, self.hedge = servers, timeout, hedge
        self.last_ok: tuple[str, int] | None = prefer

    def query(self, raw: bytes) -> bytes:
        targets = [split_server(s) for s in self.servers]
        if self.last_ok in targets:
            targets.remove(self.last_ok); targets.insert(0, self.last_ok)
        socks: dict[socket.socket, tuple[str, int]] = {}
        t0 = time.monotonic(); deadline = t0 + self.timeout; idx = 0; next_send = t0; last_err = None
        try:
            while True:
                now = time.monotonic()
                if now >= deadline: break
                if idx < len(targets) and now >= next_send:
                    host, port = targets[idx]; idx += 1; next_send = now + self.hedge
                    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setblocking(False)
                    try:
                        s.sendto(raw, (host, port)); socks[s] = (host, port)
                    except OSError as e:
                        s.close(); last_err = e; next_send = now                 # không gửi được: thử máy chủ kế tiếp ngay
                    continue
                wake = deadline if idx >= len(targets) else min(deadline, next_send)
                if not socks:
                    time.sleep(max(0.0, min(wake - now, 0.05))); continue
                ready, _, _ = select.select(list(socks), [], [], max(0.0, wake - now))
                for s in ready:
                    try: data, _ = s.recvfrom(4096)
                    except OSError as e: last_err = e; continue
                    if data[:2] != raw[:2]: continue
                    if data[2] & 0x02:                                           # TC => thử TCP
                        return self._tcp(*socks[s], raw)
                    self.last_ok = socks[s]
                    return data
        finally:
            for s in socks: s.close()
        raise TimeoutError(f"upstream không phản hồi ({', '.join(h for h, _ in targets)}): {last_err or 'hết thời gian chờ'}")

    def _tcp(self, host: str, port: int, raw: bytes) -> bytes:
        with socket.create_connection((host, port), timeout=self.timeout) as s:
            s.sendall(struct.pack("!H", len(raw)) + raw)
            n = struct.unpack("!H", self._recv(s, 2))[0]
            return self._recv(s, n)

    @staticmethod
    def _recv(s: socket.socket, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            chunk = s.recv(n - len(buf))
            if not chunk:
                raise OSError("kết nối TCP bị đóng sớm")
            buf += chunk
        return buf


class DohUpstream:
    """RFC 8484 (POST application/dns-message). Giữ kết nối HTTPS cho từng luồng để tránh bắt tay TLS ở mỗi truy vấn
    (đo ở M4: bắt tay mỗi lần làm p50 tăng rõ rệt). URL dùng địa chỉ IP (https://1.1.1.1/dns-query) nên không cần DNS để bắt đầu."""
    def __init__(self, url: str = "https://1.1.1.1/dns-query", timeout: float = 3.0):
        u = urlparse(url)
        self.scheme, self.host = u.scheme, u.hostname
        self.port = u.port or (443 if u.scheme == "https" else 80)
        self.path = (u.path or "/") + (("?" + u.query) if u.query else "")
        self.timeout = timeout
        self._local = threading.local()

    def _conn(self, fresh: bool = False):
        c = getattr(self._local, "c", None)
        if c is None or fresh:
            if c is not None:
                try: c.close()
                except Exception: pass
            if self.scheme == "https":
                c = http.client.HTTPSConnection(self.host, self.port, timeout=self.timeout, context=ca_context())
            else:   # chỉ để thử nghiệm cục bộ
                c = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout)
            self._local.c = c
        return c

    def query(self, raw: bytes) -> bytes:
        headers = {"Content-Type": "application/dns-message", "Accept": "application/dns-message"}
        for attempt in (0, 1):   # lần 2: kết nối cũ có thể đã bị máy chủ đóng
            c = self._conn(fresh=bool(attempt))
            try:
                c.request("POST", self.path, body=raw, headers=headers)
                r = c.getresponse(); data = r.read()
                if r.status != 200:
                    raise OSError(f"DoH HTTP {r.status}")
                return data
            except (OSError, http.client.HTTPException):
                if attempt:
                    raise
        raise OSError("DoH thất bại")


class AutoUpstream:
    """Chế độ 'auto' (mặc định khi cài đặt): thử DoH trước; nếu DoH không dùng được (mạng/ISP chặn 1.1.1.1:443, TLS bị can thiệp…) thì tự LÙI về
    DNS UDP: trước hết các máy chủ DNS GỐC của máy (do router/DHCP cấp, đọc trước khi đổi DNS), rồi DNS công cộng.
    Sau một lần DoH thất bại, bỏ qua DoH `doh_retry_sec` giây để không mỗi truy vấn đều chờ timeout (cầu dao ngắt mạch).
    `active` cho biết đường đang chạy ('doh' | 'udp' | None) – dùng để chọn luật tường lửa; `errors` giữ lý do gần nhất (hiện ở công cụ chẩn đoán)."""
    PUBLIC = ("1.1.1.1", "8.8.8.8")

    def __init__(self, doh_url: str, system_servers: list[str] | None = None, doh_retry_sec: float = 60.0, doh=None, clock=time.monotonic):
        self.doh = doh or DohUpstream(doh_url, timeout=2.5)
        self.doh_url, self.system_servers = doh_url, list(system_servers or [])
        self.doh_retry_sec, self._clock, self._doh_down_until = doh_retry_sec, clock, 0.0
        self.active: str | None = None
        self.errors = {"doh": "", "udp": ""}
        self._prefer: tuple[str, int] | None = None

    def udp_servers(self) -> list[str]:
        seen, out = set(), []
        for s in [*self.system_servers, *self.PUBLIC]:
            if s not in seen: seen.add(s); out.append(s)
        return out

    def query(self, raw: bytes) -> bytes:
        now = self._clock()
        if now >= self._doh_down_until:
            try:
                data = self.doh.query(raw); self.active = "doh"; self.errors["doh"] = ""
                return data
            except Exception as e:
                self.errors["doh"] = f"{type(e).__name__}: {e}"; self._doh_down_until = now + self.doh_retry_sec
        try:
            u = UdpUpstream(self.udp_servers(), prefer=self._prefer)
            data = u.query(raw); self._prefer = getattr(u, "last_ok", None); self.active = "udp"; self.errors["udp"] = ""
            return data
        except Exception as e:
            self.errors["udp"] = f"{type(e).__name__}: {e}"; self.active = None
            raise

    def describe(self) -> dict:
        return {"mode": "auto", "active": self.active, "doh_url": self.doh_url, "udp_servers": self.udp_servers(), "system_servers": self.system_servers, "errors": dict(self.errors)}
