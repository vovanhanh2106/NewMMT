"""Cưỡng chế phía mạng (cần quyền Administrator, chạy lúc cài đặt và bởi service): trỏ DNS về 127.0.0.1, canh gác cấu hình DNS,
chặn cổng 53 ra ngoài trừ máy chủ upstream, và đặt chính sách trình duyệt tắt DoH. Mọi lệnh đều minh bạch & có thể hoàn tác."""
from __future__ import annotations
import ipaddress, subprocess

FW_RULE = "OGK-Block-DNS"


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


def _ps_exe() -> str:
    import os, shutil
    exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    return exe if os.path.exists(exe) else (shutil.which("powershell") or "powershell")


def ps(cmd: str) -> subprocess.CompletedProcess:
    return subprocess.run([_ps_exe(), "-NoProfile", "-NonInteractive", "-Command", cmd], capture_output=True, text=True, timeout=60)


def set_dns_to_loopback() -> None:
    ps(
        "Get-NetAdapter | Where-Object Status -eq 'Up' | ForEach-Object { "
        "Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ServerAddresses 127.0.0.1; "
        "netsh interface ipv6 set dnsservers \"$($_.Name)\" static ::1 primary validate=no 2>$null | Out-Null }; "
        "ipconfig /flushdns | Out-Null"
    )

def dns_is_loopback() -> bool:
    cmd = (
        "$up = @(Get-NetAdapter | Where-Object Status -eq 'Up' | Select-Object -ExpandProperty ifIndex); "
        "if ($up.Count -eq 0) { 0; exit }; "
        "$bad4 = @(Get-DnsClientServerAddress -AddressFamily IPv4 | Where-Object { "
        "$up -contains $_.InterfaceIndex -and $_.ServerAddresses.Count -gt 0 -and "
        "@($_.ServerAddresses | Where-Object { $_ -ne '127.0.0.1' }).Count -gt 0 }).Count; "
        "$bad6 = @(Get-DnsClientServerAddress -AddressFamily IPv6 | Where-Object { "
        "$up -contains $_.InterfaceIndex -and @($_.ServerAddresses | Where-Object { $_ -ne '::1' }).Count -gt 0 }).Count; "
        "$bad4 + $bad6"
    )
    r = ps(cmd)
    return r.returncode == 0 and r.stdout.strip() in ("0", "")

def restore_dns() -> None:
    ps("Get-NetAdapter | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses }")


def install_dns_firewall(upstream: list[str] | None = None) -> None:
    # Khi dùng DohUpstream (TCP 443), truyền upstream=[] để chặn TOÀN BỘ UDP/TCP 53 ra ngoài (kể cả 8.8.8.8 và 1.1.1.1)
    allowed = upstream or []
    v4 = ",".join(complement_ranges(allowed))
    v6 = ",".join(complement_ranges(allowed, v6=True))
    ps(
        f"Remove-NetFirewallRule -DisplayName '{FW_RULE}' -ErrorAction SilentlyContinue; "
        f"New-NetFirewallRule -DisplayName '{FW_RULE}' -Direction Outbound -Action Block -Protocol UDP -RemotePort 53 -RemoteAddress {v4} | Out-Null; "
        f"New-NetFirewallRule -DisplayName '{FW_RULE}' -Direction Outbound -Action Block -Protocol TCP -RemotePort 53 -RemoteAddress {v4} | Out-Null; "
        f"New-NetFirewallRule -DisplayName '{FW_RULE}' -Direction Outbound -Action Block -Protocol UDP -RemotePort 53 -RemoteAddress {v6} | Out-Null; "
        f"New-NetFirewallRule -DisplayName '{FW_RULE}' -Direction Outbound -Action Block -Protocol TCP -RemotePort 53 -RemoteAddress {v6} | Out-Null"
    )
    
def remove_dns_firewall() -> None:
    ps(f"Remove-NetFirewallRule -DisplayName '{FW_RULE}' -ErrorAction SilentlyContinue")


def set_browser_doh_policies() -> None:
    """Chrome/Edge: DnsOverHttpsMode=off (chính sách doanh nghiệp). Firefox: policies.json (DNSOverHTTPS Enabled=false, Locked)."""
    import winreg
    for key in (r"SOFTWARE\Policies\Google\Chrome", r"SOFTWARE\Policies\Microsoft\Edge"):
        with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, key, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, "DnsOverHttpsMode", 0, winreg.REG_SZ, "off")
            winreg.SetValueEx(k, "QuicAllowed", 0, winreg.REG_DWORD, 0)

def remove_browser_doh_policies() -> None:
    import winreg
    for key in (r"SOFTWARE\Policies\Google\Chrome", r"SOFTWARE\Policies\Microsoft\Edge"):
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key, 0, winreg.KEY_SET_VALUE) as k:
              for val_name in ("DnsOverHttpsMode", "QuicAllowed"):
                  try:
                      winreg.DeleteValue(k, val_name)
                  except FileNotFoundError:
                      pass

def remove_autostart() -> None:
    """Gỡ dịch vụ / Scheduled Task / khóa chạy Tray cùng máy (dịch vụ sẽ biến mất sau khi tiến trình này thoát)."""
    import winreg
    subprocess.run(["sc.exe", "delete", "OpenGuardKids"], capture_output=True, timeout=30)
    for task_name in ("OpenGuardKidsCore", "OpenGuardKids"):
        subprocess.run(["schtasks.exe", "/Delete", "/TN", task_name, "/F"], capture_output=True, timeout=30)
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, "OpenGuardKidsTray")
    except FileNotFoundError:
        pass