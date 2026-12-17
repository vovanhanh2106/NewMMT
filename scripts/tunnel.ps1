# Hỗ trợ link Cloudflare cho scripts\run_server.bat tunnel.
#   tunnel.ps1 start -Cf <đường dẫn cloudflared>   chạy đường hầm, CHỜ tới khi nó nối được tới Cloudflare, in ra đúng MỘT dòng: link https://....trycloudflare.com
#   tunnel.ps1 check -Url <link>                   chờ máy chủ + đường hầm thật sự mở được rồi mới mở trình duyệt (bản cũ mở ngay nên hay báo "không vào được")
# Lý do viết lại: bản cũ in link ngay khi cloudflared vừa ghi dòng đầu (CHƯA nối xong) và dùng giao thức QUIC (UDP 7844) – nhiều mạng/ISP chặn nên
# link in ra nhưng KHÔNG vào được. Nay dùng HTTP/2 (TCP 443, đi được hầu hết mạng), IPv4, và chỉ báo thành công khi có "Registered tunnel connection".
param([string]$Mode = "start", [string]$Cf = "cloudflared", [string]$Url = "")
$ErrorActionPreference = "SilentlyContinue"
function Say($m) { [Console]::Error.WriteLine($m) }

if ($Mode -eq "start") {
    Get-Process cloudflared | Stop-Process -Force
    $log = Join-Path $env:TEMP "ogk-tunnel.log"
    Remove-Item $log -Force
    $cfArgs = @("tunnel", "--no-autoupdate", "--protocol", "http2", "--edge-ip-version", "4", "--url", "http://127.0.0.1:8000", "--logfile", $log)
    Start-Process -FilePath $Cf -ArgumentList $cfArgs -WindowStyle Hidden
    $link = ""; $ready = $false
    for ($i = 0; $i -lt 60 -and -not ($link -and $ready); $i++) {
        Start-Sleep 1
        if (Test-Path $log) {
            $t = Get-Content $log -Raw
            if (-not $link) { $m = [regex]::Match($t, 'https://[a-z0-9-]+\.trycloudflare\.com'); if ($m.Success) { $link = $m.Value } }
            if ($t -match 'Registered tunnel connection') { $ready = $true }
        }
    }
    if ($link -and -not $ready) { Say "[!] Đã có link nhưng đường hầm chưa báo nối xong tới Cloudflare (mạng chặn?). Xem $log" }
    if ($link) { Write-Output $link }
    exit 0
}

if ($Mode -eq "check") {
    $host_ = ([uri]$Url).Host
    for ($i = 0; $i -lt 60; $i++) {                                   # 1) máy chủ cục bộ đã chạy chưa
        try { $r = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:8000/login" -TimeoutSec 3; if ($r.StatusCode -eq 200) { break } } catch {}
        Start-Sleep 1
    }
    $ok = $false
    for ($i = 0; $i -lt 40 -and -not $ok; $i++) {                     # 2) link công khai đã mở được chưa (tên miền mới cần vài giây để lan truyền)
        try { $r = Invoke-WebRequest -UseBasicParsing -Uri "$Url/login" -TimeoutSec 6; if ($r.StatusCode -eq 200) { $ok = $true } } catch {}
        if (-not $ok) { Start-Sleep 2 }
    }
    if ($ok) { Say " [OK] Link Cloudflare đã hoạt động. Đang mở trình duyệt..."; Start-Process "$Url/login"; exit 0 }
    $dns = $false; try { if (Resolve-DnsName $host_ -Server 1.1.1.1 -Type A -DnsOnly) { $dns = $true } } catch {}
    Say ""
    Say " [!] Chưa mở được $Url từ CHÍNH máy này sau ~100 giây."
    if ($dns) { Say "     Tên miền đã có trên Internet => nhiều khả năng DNS của máy này chưa nhận ra nó. Thử: ipconfig /flushdns, hoặc mở link bằng ĐIỆN THOẠI (dùng 4G/Wi-Fi khác)." }
    else { Say "     Đường hầm chưa nối được tới Cloudflare (mạng/tường lửa/antivirus chặn cloudflared, hoặc máy chủ chưa chạy). Xem $env:TEMP\ogk-tunnel.log" }
    Say "     Không dùng được Cloudflare: chạy 'scripts\run_server.bat lan' (điện thoại cùng Wi-Fi)."
    exit 0
}
