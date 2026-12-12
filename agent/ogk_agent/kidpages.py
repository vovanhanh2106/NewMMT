"""Màn hình minh bạch cho trẻ (NT1, NT3, NT5) – cùng ngôn ngữ thiết kế với dashboard phụ huynh: tím chàm, nút viên thuốc,
vòng tròn thời gian còn lại. HTML thuần, không gọi dịch vụ ngoài; mọi dữ liệu đưa vào HTML đều được html.escape."""
from __future__ import annotations
import html, math, time

CSS = """
:root{--bg:#F3F2FB;--sheet:#fff;--ink:#1B1840;--ink2:#5C5880;--rule:#E1DFF1;--pri:#4B3FC4;--pri-s:#E8E5FB;--on:#fff;--ok:#23915F;--ok-s:#DDF4E8;--warn:#C77A0A;--warn-s:#FFF0D6;--bad:#D23F3F;--bad-s:#FDE5E3;--sun:#FFD84D;--serif:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif}
@media (prefers-color-scheme:dark){:root{--bg:#14122A;--sheet:#1E1B3E;--ink:#EFECFF;--ink2:#B4AED9;--rule:#34305F;--pri:#A99DFF;--pri-s:#2D2862;--on:#17123F;--ok:#6FD39A;--ok-s:#1F3D33;--warn:#F0B35A;--warn-s:#44371D;--bad:#FF8F89;--bad-s:#472B34}}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,"Segoe UI",Roboto,Arial,sans-serif;background:var(--bg);color:var(--ink);font-size:18px;line-height:1.55}
.wrap{max-width:780px;margin:0 auto;padding:14px 16px 40px}
nav{display:flex;gap:8px;flex-wrap:wrap;padding:6px 0 14px}
nav a{padding:9px 16px;border-radius:999px;background:var(--sheet);border:2px solid var(--rule);color:var(--ink);text-decoration:none;font-weight:800;font-size:.88rem}
nav a:hover,nav a.on{background:var(--pri);border-color:var(--pri);color:var(--on)}
.frame{background:var(--sheet);border:1px solid var(--rule);border-radius:28px;padding:clamp(18px,4vw,32px);box-shadow:0 18px 40px -30px rgba(27,24,64,.6)}
h1{font-family:var(--serif);font-size:clamp(1.8rem,6vw,2.4rem);margin:0;line-height:1.2}
h2{font-size:1.1rem;margin:0 0 .5em}
.date{color:var(--ink2);font-size:.88rem;margin:2px 0 18px}
mark{background:linear-gradient(transparent 55%,var(--sun) 55%);color:inherit;padding:0 .1em}
.ringrow{display:flex;gap:22px;align-items:center;flex-wrap:wrap;margin-bottom:22px}
.ring{position:relative;width:140px;height:140px;flex:none}
.ring svg{width:100%;height:100%;transform:rotate(-90deg)}
.ring .bg{stroke:var(--pri-s)} .ring .fg{stroke:var(--pri);stroke-linecap:round;transition:stroke-dashoffset .6s}
.ring.warn .fg{stroke:var(--warn)} .ring.bad .fg{stroke:var(--bad)}
.ring .mid{position:absolute;inset:0;display:grid;place-content:center;text-align:center;line-height:1}
.ring .n{font-family:var(--serif);font-size:2.2rem;font-weight:700}.ring .u{font-size:.72rem;color:var(--ink2);margin-top:4px}
.rtxt{flex:1;min-width:220px}.rtxt h2{margin:0 0 4px}.rtxt p{margin:0 0 10px;color:var(--ink2)}
.chip{display:inline-block;border-radius:999px;padding:3px 12px;font-size:.78rem;font-weight:800;background:var(--pri-s);color:var(--pri);margin-right:6px}
.chip.ok{background:var(--ok-s);color:var(--ok)} .chip.warn{background:var(--warn-s);color:var(--warn)} .chip.bad{background:var(--bad-s);color:var(--bad)}
.sub-h{font-size:.92rem;font-weight:800;color:var(--ink2);margin:0 0 10px}
.list{display:grid;gap:10px}
.item{display:flex;align-items:center;gap:14px;padding:12px 14px;border:1px solid var(--rule);border-radius:16px}
.ico{width:42px;height:42px;border-radius:13px;display:grid;place-items:center;font-size:1.25rem;flex:none}
.i-ok{background:var(--ok-s)}.i-warn{background:var(--warn-s)}.i-pri{background:var(--pri-s)}
.item .body{flex:1;min-width:0}.item .t{font-weight:800}.item .d{font-size:.84rem;color:var(--ink2)}
.cta{display:flex;gap:10px;flex-wrap:wrap;margin:20px 0 6px}
button,.btn{font:inherit;display:inline-flex;align-items:center;gap:8px;border:0;border-radius:999px;padding:12px 22px;font-weight:800;cursor:pointer;background:var(--pri);color:var(--on);text-decoration:none;font-size:1rem}
button.soft,.btn.soft{background:var(--pri-s);color:var(--pri)} button.line{background:transparent;color:var(--ink);box-shadow:inset 0 0 0 2px var(--rule)}
button:active{transform:translateY(1px)} :focus-visible{outline:4px solid var(--sun);outline-offset:2px}
.notes{list-style:none;margin:0;padding:0;display:grid;gap:8px}.notes li{padding:10px 14px;border-radius:14px;background:var(--bg);border:1px solid var(--rule)}
.when{color:var(--ink2);font-size:.84rem}
.foot{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:18px;padding-top:16px;border-top:1px dashed var(--rule)}
.help{margin-top:16px;background:var(--sun);color:#2B2300;border-radius:18px;padding:14px 18px;font-weight:800}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px}
.two section{border:1px solid var(--rule);border-radius:20px;padding:16px}
.ok-t{color:var(--ok)}.no-t{color:var(--bad)}
.bar{height:12px;background:var(--pri-s);border-radius:99px;overflow:hidden;margin:4px 0 12px}.bar i{display:block;height:100%;background:var(--pri);border-radius:99px}
dialog{border:0;border-radius:24px;padding:24px;width:min(92vw,500px);background:var(--sheet);color:var(--ink);box-shadow:0 30px 60px -20px rgba(0,0,0,.5)}
dialog::backdrop{background:rgba(27,24,64,.55)}
dialog p{color:var(--ink2);margin:0 0 12px}
.chips{display:flex;gap:8px;margin:6px 0 14px}
.chips button{flex:1;justify-content:center;background:var(--sheet);color:var(--ink);box-shadow:inset 0 0 0 2px var(--rule)}
.chips button[aria-pressed=true]{background:var(--pri-s);color:var(--pri);box-shadow:inset 0 0 0 2px var(--pri)}
label{display:grid;gap:6px;font-weight:700;font-size:.9rem;color:var(--ink2)}
textarea,input{font:inherit;color:var(--ink);background:var(--sheet);border:2px solid var(--rule);border-radius:14px;padding:10px 12px;width:100%}
textarea{min-height:90px;resize:vertical}
.acts{display:flex;justify-content:flex-end;gap:10px;margin-top:16px}
#toast{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);background:var(--ink);color:var(--bg);padding:12px 20px;border-radius:999px;font-weight:700;max-width:92vw;text-align:center}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

NAV = [("", "🏠 Trang chủ"), ("what", "🔍 Máy ghi gì?"), ("today", "📊 Hôm nay"), ("rules", "📜 Ai đổi luật?")]
GROUPS = {"games": ("Game", "🎮", "i-pri"), "social": ("Mạng xã hội", "💬", "i-warn")}


def page(title: str, body: str, token: str = "", active: str = "", h1: str | None = None) -> str:
    q = f"?t={html.escape(token)}" if token else ""
    nav = "".join(f'<a href="/{p}{q}" class="{"on" if p == active else ""}">{t}</a>' for p, t in NAV)
    return (f"<!doctype html><html lang=vi><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<meta name=color-scheme content='light dark'><title>{html.escape(title)}</title><style>{CSS}</style>"
            f"<div class=wrap><nav aria-label='Menu'>{nav}</nav><div class=frame><h1>{html.escape(h1 or title)}</h1>{body}"
            f"<div class=help>Cần người giúp đỡ? Gọi tổng đài bảo vệ trẻ em <b>111</b> (miễn phí).</div></div></div></html>")


def fmt_min(sec) -> str:
    m = int(max(0, sec or 0) // 60)
    return f"{m // 60}g {m % 60:02d}p" if m >= 60 else f"{m}p"


STATES = {"ok": ("Đang ổn", "ok"), "warn": ("Sắp hết giờ", "warn"), "grace": ("Hãy lưu bài nhé", "warn"), "locked": ("Máy đang khóa", "bad"),
          "paused": ("Bố/Mẹ tạm nghỉ luật", "ok"), "degraded_open": ("Chưa nối được máy chủ", "warn"), "no_policy": ("Đang chờ luật từ Bố/Mẹ", "warn"),
          "exempt": ("Tài khoản quản trị – không bị khóa", "ok"), "observe": ("Chế độ thử – máy chưa bị khóa", "warn"), "released": ("Đã được gỡ khỏi quản lý", "ok")}


def ring(status: dict) -> str:
    rem, used = status.get("remaining_sec"), status.get("used_sec") or 0
    c = 2 * math.pi * 54
    frac = 1.0 if rem is None else (rem / (rem + used) if (rem + used) > 0 else 0.0)
    cls = "" if rem is None or rem > 600 else ("bad" if rem <= 60 else "warn")
    num = "∞" if rem is None else fmt_min(rem)
    unit = "không giới hạn" if rem is None else "còn lại"
    return (f'<div class="ring {cls}" role=img aria-label="{html.escape(num)} {unit}">'
            f'<svg viewBox="0 0 120 120"><circle class=bg cx=60 cy=60 r=54 fill=none stroke-width=11 />'
            f'<circle class=fg cx=60 cy=60 r=54 fill=none stroke-width=11 stroke-dasharray="{c:.1f}" stroke-dashoffset="{c * (1 - max(0.0, min(1.0, frac))):.1f}" /></svg>'
            f'<div class=mid><span class=n>{html.escape(num)}</span><span class=u>{unit}</span></div></div>')


def group_rows(status: dict) -> str:
    rows = ['<div class=item><div class="ico i-ok">📘</div><div class=body><div class=t>Phần mềm học tập</div><div class=d>Luôn được dùng</div></div><span class="chip ok">Đang mở</span></div>']
    for g, cfg in (status.get("groups") or {}).items():
        name, icon, cls = GROUPS.get(g, (g, "🧩", "i-pri"))
        lim = cfg.get("limit_min")
        if lim is None:
            desc, chip = "Không giới hạn riêng", ("Đang mở", "ok")
        else:
            left = lim * 60 - (cfg.get("used_sec") or 0)
            desc = f"Còn {fmt_min(left)} (giới hạn {lim}p)" if left > 0 else "Đã hết giờ cho nhóm này hôm nay"
            chip = ("Hết giờ", "bad") if left <= 0 else (("Sắp hết", "warn") if left <= 600 else ("Đang mở", "ok"))
        rows.append(f'<div class=item><div class="ico {cls}">{icon}</div><div class=body><div class=t>{html.escape(name)}</div><div class=d>{html.escape(desc)}</div></div><span class="chip {chip[1]}">{chip[0]}</span></div>')
    return "".join(rows)


STATUS_ICON = {"pending": ("⏳", "Đang chờ Bố/Mẹ"), "approved": ("✅", "Bố/Mẹ đồng ý"), "denied": ("❌", "Bố/Mẹ chưa đồng ý")}
JS = """<script>
const $=i=>document.getElementById(i);let mins=15;
function toast(m){let t=$('toast');if(!t){t=document.createElement('div');t.id='toast';document.body.append(t)}t.textContent=m;t.hidden=false;clearTimeout(window._t);window._t=setTimeout(()=>t.hidden=true,3500)}
async function send(kind,subject,note){const r=await fetch('/api/request'+location.search,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind,subject,note})});
 toast(r.ok?'Đã gửi cho Bố/Mẹ rồi nhé!':'Chưa gửi được, em thử lại sau nhé.');if(r.ok)setTimeout(()=>location.reload(),1200)}
document.querySelectorAll('#chips button').forEach(b=>b.onclick=()=>{mins=+b.dataset.m;document.querySelectorAll('#chips button').forEach(x=>x.setAttribute('aria-pressed',x===b))});
$('open-time').onclick=()=>$('dlg-time').showModal();$('open-wrong').onclick=()=>$('dlg-wrong').showModal();
document.querySelectorAll('dialog .cancel').forEach(b=>b.onclick=()=>b.closest('dialog').close());
$('send-time').onclick=()=>{$('dlg-time').close();send('more_time',String(mins),$('note-time').value)};
$('send-wrong').onclick=()=>{const d=$('dom').value.trim();if(!d){toast('Em nhập tên trang web nhé');return}$('dlg-wrong').close();send('unblock',d,$('note-wrong').value)};
</script>"""

DIALOGS = """
<dialog id=dlg-time aria-labelledby=h-time><h2 id=h-time>Xin thêm giờ</h2><p>Yêu cầu sẽ gửi tới Bố/Mẹ kèm lý do. Bố/Mẹ duyệt thì em có thêm giờ ngay.</p>
<div class=chips id=chips><button type=button data-m=15 aria-pressed=true>+15 phút</button><button type=button data-m=30 aria-pressed=false>+30 phút</button><button type=button data-m=45 aria-pressed=false>+45 phút</button></div>
<label>Lý do (em viết cho Bố/Mẹ hiểu):<textarea id=note-time maxlength=300 placeholder="Ví dụ: em cần thêm thời gian làm xong bài tập nhóm…"></textarea></label>
<div class=acts><button type=button class="line cancel">Hủy</button><button type=button id=send-time>Gửi yêu cầu</button></div></dialog>
<dialog id=dlg-wrong aria-labelledby=h-wrong><h2 id=h-wrong>Em nghĩ trang này bị chặn nhầm</h2><p>Bố/Mẹ sẽ xem và trả lời em.</p>
<label>Tên trang web (ví dụ: vietjack.com):<input id=dom maxlength=100 placeholder="vietjack.com"></label><br>
<label>Vì sao em cần trang này?<textarea id=note-wrong maxlength=300 placeholder="Ví dụ: cô giáo giao bài trên trang này…"></textarea></label>
<div class=acts><button type=button class="line cancel">Hủy</button><button type=button id=send-wrong>Gửi yêu cầu</button></div></dialog>"""


def home(status: dict, requests: list, token: str, audit: list | None = None) -> str:
    label, cls = STATES.get(status.get("state", ""), ("Đang ổn", "ok"))
    who = html.escape(status.get("set_by") or "Bố/Mẹ")
    rem, used = status.get("remaining_sec"), status.get("used_sec") or 0
    total = "" if rem is None else f" trong tổng <b>{fmt_min(rem + used)}</b> được phép"
    d = time.strftime("%d/%m/%Y")
    reqs = "".join(
        f"<li><b>{'Xin thêm ' + (r.get('subject') if str(r.get('subject', '')).isdigit() else '15') + ' phút' if r.get('kind') == 'more_time' else 'Báo chặn nhầm: ' + html.escape(r.get('subject', ''))}</b><br>"
        f"{STATUS_ICON.get(r.get('status', ''), ('', ''))[0]} {html.escape(r.get('response_text') or STATUS_ICON.get(r.get('status', ''), ('', ''))[1])}</li>" for r in requests[:5]
    ) or "<li>Em chưa gửi yêu cầu nào. Cần gì cứ nhờ Bố/Mẹ nhé!</li>"
    log = "".join(f"<li><span class=when>{time.strftime('%d/%m %H:%M', time.localtime(a['ts']))}</span> · <b>{html.escape(a['actor'])}</b>: {html.escape(a['summary'])}</li>" for a in (audit or [])[:3]) or "<li>Chưa có thay đổi nào.</li>"
    body = f"""<div class=date>Hôm nay, {d} · Luật do <b>{who}</b> đặt</div>
<div class=ringrow>{ring(status)}<div class=rtxt><h2>Thời gian dùng máy hôm nay</h2>
<p>Em đã dùng <b>{fmt_min(used)}</b>{total}. Máy sẽ nhắc trước 10 phút khi sắp hết giờ để em kịp lưu bài.</p>
<span class="chip {cls}">{label}</span><span class=chip>Đã dùng {fmt_min(used)}</span></div></div>
<p class=sub-h>Hôm nay em được dùng</p><div class=list>{group_rows(status)}</div>
<div class=cta><button id=open-time>⏰ Xin thêm giờ</button><button id=open-wrong class=soft>🙋 Em nghĩ trang này bị chặn nhầm</button></div>
<p class=sub-h style="margin-top:18px">Yêu cầu của em</p><ul class=notes>{reqs}</ul>
<p class=sub-h style="margin-top:18px">Ai đã đổi luật?</p><ul class=notes>{log}</ul>
<div class=foot><span class="chip ok">● Công khai</span><a class="btn soft" href="/today">📊 Báo cáo của em</a><a class="btn soft" href="/what">Phần mềm này làm gì?</a></div>
{DIALOGS}{JS}"""
    return page("Chào em!", body, token, "", h1="Xin chào em! 😊")


def what() -> str:
    return page("Ứng dụng này ghi nhận gì về em?", """
<div class=two>
<section><h2 class=ok-t>✔ Máy CÓ ghi</h2><ul class=notes><li>Tên chương trình em mở (ví dụ: <i>Minecraft</i>)</li>
<li>Tên chính của trang web em vào (ví dụ: <i>youtube.com</i>)</li><li>Em dùng trong bao lâu</li><li>Lúc nào</li></ul></section>
<section><h2 class=no-t>✘ Máy KHÔNG ghi</h2><ul class=notes><li>Em gõ chữ gì trên bàn phím</li><li>Tin nhắn, thư, bài làm của em</li>
<li>Hình chụp màn hình</li><li>Địa chỉ đầy đủ của trang web, tiêu đề trang</li></ul></section></div>
<p style="margin-top:16px">Bố/Mẹ xem được <mark>đúng những điều này</mark>, em cũng xem được ở mục “Hôm nay”. Biểu tượng của chương trình luôn hiện ở góc màn hình để em biết nó đang chạy. Dữ liệu tự xóa sau 90 ngày.</p>""", "", "what")


def today(summary: dict, token: str = "") -> str:
    apps, doms = summary.get("top_apps", []), summary.get("top_domains", [])
    mx = max([a["seconds"] for a in apps] + [1]); md = max([d["count"] for d in doms] + [1])
    arows = "".join(f"<div><b>{html.escape(a['name'])}</b> – {fmt_min(a['seconds'])}<div class=bar><i style='width:{int(100 * a['seconds'] / mx)}%'></i></div></div>" for a in apps) or "<p>Chưa có gì.</p>"
    drows = "".join(f"<div><b>{html.escape(d['name'])}</b> – {d['count']} lần<div class=bar><i style='width:{int(100 * d['count'] / md)}%'></i></div></div>" for d in doms) or "<p>Chưa có gì.</p>"
    return page("Hôm nay em đã dùng gì?", f"""
<p>Em đã dùng máy <mark>{fmt_min(summary.get('total_sec'))}</mark>. Có <b>{summary.get('blocked', 0)}</b> lần máy chặn giúp em.</p>
<div class=two><section><h2>🧩 Chương trình em dùng nhiều</h2>{arows}</section><section><h2>🌐 Trang web em hay vào</h2>{drows}</section></div>""", token, "today")


def rules(audit: list, token: str = "") -> str:
    rows = "".join(f"<li><span class=when>{time.strftime('%d/%m %H:%M', time.localtime(a['ts']))}</span><br><b>{html.escape(a['actor'])}</b>: {html.escape(a['summary'])}</li>" for a in audit) or "<li>Chưa có thay đổi nào.</li>"
    return page("Ai đã đổi luật?", f"<p>Mỗi lần Bố/Mẹ đổi luật, em đều được biết ở đây.</p><ul class=notes>{rows}</ul>", token, "rules")
