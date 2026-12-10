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


def ps(cmd: str) -> subprocess.CompletedProcess:
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd], capture_output=True, text=True, timeout=60)


def set_dns_to_loopback() -> None:
    """Chỉ chạm vào card mạng đang hoạt động; cần quyền Administrator/SYSTEM. Hoàn tác: restore_dns()."""
    ps("Get-NetAdapter | Where-Object Status -eq 'Up' | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ServerAddresses 127.0.0.1 }")


def dns_is_loopback() -> bool:
    """True nếu MỌI card mạng đang hoạt động có DNS (IPv4) là 127.0.0.1. Dùng cho watchdog (mạng mới/DHCP có thể ghi đè)."""
    r = ps("@(Get-NetAdapter | Where-Object Status -eq 'Up' | ForEach-Object { Get-DnsClientServerAddress -InterfaceIndex $_.ifIndex -AddressFamily IPv4 } "
           "| Where-Object { $_.ServerAddresses.Count -gt 0 -and $_.ServerAddresses[0] -ne '127.0.0.1' }).Count")
    return r.stdout.strip() in ("0", "")


def restore_dns() -> None:
    ps("Get-NetAdapter | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses }")


def firewall_ranges(upstream: list[str], mode: str) -> list[str]:
    """Dải địa chỉ bị chặn cổng 53. Chế độ 'doh': chặn MỌI máy ngoài loopback (agent hỏi DNS qua HTTPS nên không cần cổng 53).
    Chế độ 'udp': chừa các máy chủ upstream – lưu ý: ứng dụng nào khác cũng gọi được tới các máy chủ đó (xem M3 #1)."""
    allowed = upstream if mode == "udp" else []
    return complement_ranges(allowed) + complement_ranges(allowed, v6=True)


def install_dns_firewall(upstream: list[str], mode: str = "doh") -> None:
    """Luật Windows Firewall (chiều ra): chặn UDP/TCP 53 (DNS thường) và TCP/UDP 853 (DNS-over-TLS/QUIC) tới mọi nơi trừ loopback."""
    rng = ",".join(firewall_ranges(upstream, mode))
    remove_dns_firewall()
    for proto, port in (("UDP", 53), ("TCP", 53), ("TCP", 853), ("UDP", 853)):
        ps(f"New-NetFirewallRule -DisplayName '{FW_RULE}' -Direction Outbound -Action Block -Protocol {proto} -RemotePort {port} -RemoteAddress {rng}")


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
