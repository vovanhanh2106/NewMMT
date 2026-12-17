"""Cưỡng chế phía mạng (cần quyền Administrator, chạy lúc cài đặt và bởi service): trỏ DNS về 127.0.0.1, canh gác cấu hình DNS,
chặn cổng 53 ra ngoài trừ máy chủ upstream, và đặt chính sách trình duyệt tắt DoH. Mọi lệnh đều minh bạch & có thể hoàn tác."""
from __future__ import annotations
import ipaddress, json, os, subprocess

FW_RULE = "OGK-Block-DNS"
FIREFOX_POLICY_KEY = "DNSOverHTTPS"


def complement_ranges(allowed: list[str], v6: bool = False) -> list[str]:
    """Các dải CIDR bao phủ mọi địa chỉ NGOẠI TRỪ allowed (+loopback) – để tạo luật firewall 'chặn tất cả trừ upstream'."""
    root = ipaddress.ip_network("::/0" if v6 else "0.0.0.0/0")
    nets = [root]
    skip = [ipaddress.ip_network("::1/128" if v6 else "127.0.0.0/8")]
    skip += [ipaddress.ip_network(a + ("/128" if v6 else "/32")) for a in allowed if (":" in a) == v6]
    for s in skip:
        nxt = []
        for n in nets:
            if n.overlaps(s):
                nxt.extend(n.address_exclude(s) if n != s and s.subnet_of(n) else [])
            else:
                nxt.append(n)
        nets = nxt
    return [str(n) for n in ipaddress.collapse_addresses(nets)]


class NetEnforceError(RuntimeError):
    """Một lệnh PowerShell thất bại (thông điệp lấy từ stderr)."""


def ps(cmd: str, timeout: int = 40) -> subprocess.CompletedProcess:
    # $ErrorActionPreference='Stop': lỗi của cmdlet => mã thoát 1 (nếu không, PowerShell báo lỗi nhưng thoát mã 0 và ta tưởng đã thành công)
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", "$ErrorActionPreference='Stop'; " + cmd],
                          capture_output=True, text=True, errors="replace", timeout=timeout, creationflags=0x08000000 if os.name == "nt" else 0)


def ps_ok(cmd: str, timeout: int = 40) -> subprocess.CompletedProcess:
    r = ps(cmd, timeout)
    if r.returncode != 0:
        raise NetEnforceError(((r.stderr or r.stdout).strip() or f"mã thoát {r.returncode}")[:500])
    return r


def set_dns_to_loopback(v6: bool = False) -> None:
    """Chỉ chạm vào card mạng đang hoạt động; cần quyền Administrator/SYSTEM. Hoàn tác: restore_dns(). Kết quả được kiểm bằng dns_is_loopback().
    v6=True: đặt thêm DNS IPv6 = ::1 (chỉ khi DNS proxy đã nghe ở [::1]). Nếu KHÔNG đặt, Windows vẫn hỏi máy chủ DNS IPv6 do router cấp (RDNSS/DHCPv6)
    và trình duyệt lọt qua bộ lọc: sự cố thật là chặn facebook.com/example.com không có tác dụng dù DNS IPv4 đã = 127.0.0.1."""
    addrs = "'127.0.0.1','::1'" if v6 else "'127.0.0.1'"
    ps_ok("Get-NetAdapter | Where-Object Status -eq 'Up' | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ServerAddresses (" + addrs + ") -ErrorAction SilentlyContinue }")


def dns_is_loopback() -> bool:
    """True nếu MỌI card mạng đang hoạt động có DNS (IPv4) là 127.0.0.1. Dùng cho watchdog (mạng mới/DHCP có thể ghi đè)."""
    r = ps("@(Get-NetAdapter | Where-Object Status -eq 'Up' | ForEach-Object { Get-DnsClientServerAddress -InterfaceIndex $_.ifIndex -AddressFamily IPv4 } "
           "| Where-Object { $_.ServerAddresses.Count -gt 0 -and $_.ServerAddresses[0] -ne '127.0.0.1' }).Count")
    return r.returncode == 0 and r.stdout.strip() in ("0", "")


def dns6_is_loopback() -> bool:
    """True nếu card mạng nào CÓ máy chủ DNS IPv6 thì máy chủ đầu tiên là ::1 (card không có DNS IPv6 thì bỏ qua)."""
    r = ps("@(Get-NetAdapter | Where-Object Status -eq 'Up' | ForEach-Object { Get-DnsClientServerAddress -InterfaceIndex $_.ifIndex -AddressFamily IPv6 } "
           "| Where-Object { $_.ServerAddresses.Count -gt 0 -and $_.ServerAddresses[0] -ne '::1' }).Count")
    return r.returncode == 0 and r.stdout.strip() in ("0", "")


def list_dns_servers() -> list[str]:
    """Mô tả DNS (IPv4 + IPv6) của từng card mạng đang hoạt động – cho công cụ chẩn đoán: 'Wi-Fi: 127.0.0.1, ::1'."""
    r = ps("Get-NetAdapter | Where-Object Status -eq 'Up' | ForEach-Object { $a=$_; Get-DnsClientServerAddress -InterfaceIndex $a.ifIndex | Where-Object { $_.ServerAddresses.Count -gt 0 } "
           "| ForEach-Object { $a.Name + ' [' + $_.AddressFamily + ']: ' + ($_.ServerAddresses -join ', ') } }")
    return [l.strip() for l in (r.stdout or "").splitlines() if l.strip()] if r.returncode == 0 else []


def system_dns_servers() -> list[str]:
    """DNS IPv4 hiện đang cấu hình trên các card mạng đang hoạt động, TRỪ 127.0.0.1 (thường là DNS do router/DHCP cấp). Phải đọc TRƯỚC khi đổi DNS máy."""
    r = ps("Get-NetAdapter | Where-Object Status -eq 'Up' | ForEach-Object { (Get-DnsClientServerAddress -InterfaceIndex $_.ifIndex -AddressFamily IPv4).ServerAddresses } | Where-Object { $_ -and $_ -ne '127.0.0.1' } | Select-Object -Unique")
    if r.returncode != 0: return []
    out = []
    for line in r.stdout.splitlines():
        try: ipaddress.ip_address(line.strip()); out.append(line.strip())
        except ValueError: pass
    return out


def flush_dns_cache() -> None:
    """ipconfig /flushdns: xóa bộ nhớ đệm DNS của Windows để tên miền đã bị chặn không còn được trả từ cache và để kiểm tra kết nối KHÔNG bị cache che."""
    try: subprocess.run(["ipconfig", "/flushdns"], capture_output=True, timeout=15, creationflags=0x08000000 if os.name == "nt" else 0)
    except (OSError, subprocess.SubprocessError): pass


def restore_dns() -> None:
    ps("Get-NetAdapter | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses -ErrorAction SilentlyContinue }")


def complement_address_ranges(allowed: list[str], v6: bool = False) -> list[str]:
    """Mọi địa chỉ NGOẠI TRỪ loopback và `allowed`, dạng DẢI 'đầu-cuối' (New-NetFirewallRule -RemoteAddress nhận dải).
    Chỉ vài mục thay vì hàng trăm dải CIDR: bản cũ liệt kê 136 mục x 4 luật khiến cmdlet chạy hàng phút."""
    cls = ipaddress.IPv6Address if v6 else ipaddress.IPv4Address
    top = (1 << (128 if v6 else 32)) - 1
    skip = [ipaddress.ip_network("::1/128" if v6 else "127.0.0.0/8")]
    skip += [ipaddress.ip_network(a + ("/128" if v6 else "/32")) for a in allowed if (":" in a) == v6]
    out, cur = [], 0
    for lo, hi in sorted((int(n.network_address), int(n.broadcast_address)) for n in skip):
        if lo > cur: out.append((cur, lo - 1))
        cur = max(cur, hi + 1)
    if cur <= top: out.append((cur, top))
    return [str(cls(a)) if a == b else f"{cls(a)}-{cls(b)}" for a, b in out]


def firewall_ranges(upstream: list[str], mode: str) -> list[str]:
    """Dải bị chặn cổng 53. Chế độ 'doh': chặn MỌI máy ngoài loopback (agent hỏi DNS qua HTTPS nên không cần cổng 53).
    Chế độ 'udp': chừa các máy chủ upstream – lưu ý: ứng dụng nào khác cũng gọi được tới các máy chủ đó (xem M3 #1)."""
    allowed = upstream if mode == "udp" else []
    return complement_address_ranges(allowed) + complement_address_ranges(allowed, v6=True)


FW_PORTS = (("UDP", 53), ("TCP", 53), ("TCP", 853), ("UDP", 853))


def install_dns_firewall(upstream: list[str], mode: str = "doh") -> str:
    """Luật Windows Firewall (chiều ra): chặn UDP/TCP 53 (DNS thường) và TCP/UDP 853 (DNS-over-TLS/QUIC) tới mọi nơi trừ loopback.
    Ném NetEnforceError nếu thất bại (không còn bỏ qua im lặng). Trả về mô tả cách đã tạo luật."""
    rng = ",".join(firewall_ranges(upstream, mode))
    remove_dns_firewall()
    for proto, port in FW_PORTS:
        ps_ok(f"New-NetFirewallRule -DisplayName '{FW_RULE}' -Direction Outbound -Action Block -Protocol {proto} -RemotePort {port} -RemoteAddress {rng} | Out-Null")
    n = firewall_rule_count()
    if n != len(FW_PORTS):
        raise NetEnforceError(f"Chỉ tạo được {n}/{len(FW_PORTS)} luật tường lửa")
    return f"{n} luật, {len(rng.split(','))} dải địa chỉ"


def firewall_rule_count() -> int:
    r = ps(f"@(Get-NetFirewallRule -DisplayName '{FW_RULE}' -ErrorAction SilentlyContinue).Count")
    try: return int(r.stdout.strip() or 0)
    except ValueError: return 0


def firewall_installed() -> bool:
    return firewall_rule_count() == len(FW_PORTS)


def remove_dns_firewall() -> None:
    ps(f"Remove-NetFirewallRule -DisplayName '{FW_RULE}' -ErrorAction SilentlyContinue")


# ---- chính sách trình duyệt tắt DNS-over-HTTPS ----
CHROMIUM_KEYS = (r"SOFTWARE\Policies\Google\Chrome", r"SOFTWARE\Policies\Microsoft\Edge")
FIREFOX_POLICY_FILES = (r"C:\Program Files\Mozilla Firefox\distribution\policies.json", r"C:\Program Files (x86)\Mozilla Firefox\distribution\policies.json")


def firefox_policy_merge(path: str, enable: bool) -> bool:
    """Thêm/gỡ khoá DNSOverHTTPS (Enabled=false, Locked=true) trong policies.json mà KHÔNG xoá các chính sách có sẵn. Trả về True nếu đã ghi."""
    try:
        data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    except (OSError, ValueError):
        return False
    pol = data.setdefault("policies", {})
    if enable:
        pol[FIREFOX_POLICY_KEY] = {"Enabled": False, "Locked": True}
    else:
        pol.pop(FIREFOX_POLICY_KEY, None)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return True


def set_browser_doh_policies() -> None:
    """Chrome/Edge: DnsOverHttpsMode=off (chính sách doanh nghiệp, hiện ở chrome://policy). Firefox: policies.json (nếu đã cài)."""
    import winreg
    for key in CHROMIUM_KEYS:
        with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, key, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, "DnsOverHttpsMode", 0, winreg.REG_SZ, "off")
    for f in FIREFOX_POLICY_FILES:
        if os.path.isdir(os.path.dirname(f)) or os.path.isdir(os.path.dirname(os.path.dirname(f))):
            firefox_policy_merge(f, True)


def restore_browser_doh_policies() -> None:
    """Hoàn tác đúng những gì set_browser_doh_policies đã đặt (gỡ cài đặt hợp pháp phải trả máy về như cũ)."""
    import winreg
    for key in CHROMIUM_KEYS:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, "DnsOverHttpsMode")
        except OSError:
            pass
    for f in FIREFOX_POLICY_FILES:
        if os.path.exists(f):
            firefox_policy_merge(f, False)
