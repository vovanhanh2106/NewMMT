"""Truy vấn DNS phía trên: UDP (có fallback TCP) hoặc DoH do chính agent thực hiện.
DoH cho phép firewall chặn MỌI cổng 53 ra ngoài (kể cả khi trẻ/ứng dụng tự đặt 8.8.8.8) mà bộ lọc của agent vẫn phân giải được."""
from __future__ import annotations
import http.client, socket, ssl, struct, threading, time
from urllib.parse import urlparse


def split_server(s: str) -> tuple[str, int]:
    """'1.1.1.1' -> ('1.1.1.1', 53); '127.0.0.1:5300' -> ('127.0.0.1', 5300) (cổng tùy chọn để thử nghiệm)."""
    host, sep, port = s.rpartition(":")
    return (host, int(port)) if sep and host and port.isdigit() and s.count(":") == 1 else (s, 53)


class UdpUpstream:
    def __init__(self, servers: list[str], timeout: float = 2.0):
        self.servers, self.timeout = servers, timeout

    def query(self, raw: bytes) -> bytes:
        last = None
        for s in self.servers:
            host, port = split_server(s)
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                    sock.settimeout(self.timeout)
                    sock.sendto(raw, (host, port))
                    data, _ = sock.recvfrom(4096)
                if data[:2] != raw[:2]:
                    continue
                if data[2] & 0x02:   # TC => thử TCP
                    return self._tcp(host, port, raw)
                return data
            except OSError as e:
                last = e
        raise TimeoutError(f"upstream không phản hồi: {last}")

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
                ctx = ssl.create_default_context(); ctx.minimum_version = ssl.TLSVersion.TLSv1_2
                c = http.client.HTTPSConnection(self.host, self.port, timeout=self.timeout, context=ctx)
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
            data = UdpUpstream(self.udp_servers()).query(raw); self.active = "udp"; self.errors["udp"] = ""
            return data
        except Exception as e:
            self.errors["udp"] = f"{type(e).__name__}: {e}"; self.active = None
            raise

    def describe(self) -> dict:
        return {"mode": "auto", "active": self.active, "doh_url": self.doh_url, "udp_servers": self.udp_servers(), "system_servers": self.system_servers, "errors": dict(self.errors)}
