"""Truy vấn DNS phía trên (UDP có fallback TCP, hoặc DoH giữ kết nối Keep-Alive + Cache)."""
from __future__ import annotations
import http.client, socket, ssl, struct, threading, time


class UdpUpstream:
    def __init__(self, servers: list[str], timeout: float = 2.0):
        self.servers, self.timeout = servers, timeout

    def query(self, raw: bytes) -> bytes:
        last = None
        for s in self.servers:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                    sock.settimeout(self.timeout)
                    sock.sendto(raw, (s, 53))
                    data, _ = sock.recvfrom(4096)
                if data[:2] != raw[:2]:
                    continue
                if data[2] & 0x02:
                    return self._tcp(s, raw)
                return data
            except OSError as e:
                last = e
        raise TimeoutError(f"upstream không phản hồi: {last}")

    def _tcp(self, server: str, raw: bytes) -> bytes:
        with socket.create_connection((server, 53), timeout=self.timeout) as s:
            s.sendall(struct.pack("!H", len(raw)) + raw)
            n = struct.unpack("!H", s.recv(2))[0]
            buf = b""
            while len(buf) < n:
                buf += s.recv(n - len(buf))
            return buf


class DohUpstream:
    def __init__(self, host: str = "1.1.1.1", path: str = "/dns-query", timeout: float = 6.0):
        self.host, self.path, self.timeout = host, path, timeout
        self.ctx = ssl._create_unverified_context()
        self._local = threading.local()
        self._cache: dict[bytes, tuple[float, bytes]] = {}
        self._lock = threading.Lock()

    def _get_conn(self) -> http.client.HTTPSConnection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = http.client.HTTPSConnection(self.host, 443, timeout=self.timeout, context=self.ctx)
            self._local.conn = conn
        return conn

    def query(self, raw: bytes) -> bytes:
        qkey = raw[2:]
        now = time.monotonic()
        with self._lock:
            cached = self._cache.get(qkey)
            if cached and cached[0] > now:
                return raw[:2] + cached[1]

        headers = {
            "Content-Type": "application/dns-message",
            "Accept": "application/dns-message",
            "Connection": "keep-alive",
        }
        for attempt in range(2):
            conn = self._get_conn()
            try:
                conn.request("POST", self.path, body=raw, headers=headers)
                resp = conn.getresponse()
                data = resp.read()
                if resp.status == 200 and len(data) >= 12:
                    with self._lock:
                        if len(self._cache) > 2000:
                            self._cache.clear()
                        self._cache[qkey] = (now + 60.0, data[2:])
                    return data
            except Exception:
                try:
                    conn.close()
                except Exception:
                    pass
                self._local.conn = None
                if attempt == 1:
                    raise
        raise TimeoutError("DoH upstream lỗi phản hồi")