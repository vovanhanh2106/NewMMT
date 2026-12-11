"use strict";
// Trang dành cho TRẺ (vai trò child-view): chỉ đọc + gửi yêu cầu. Dùng cùng dữ liệu với phụ huynh (NT5: minh bạch).
(async () => {
  await OGK.init();
  const E = OGK.el, root = document.getElementById("kid");
  const card = (...k) => E("section", { class: "card" }, ...k);
  const CAT = { education: ["📚", "Học tập"], entertainment: ["🎬", "Giải trí"], social: ["💬", "Mạng xã hội"], games: ["🎮", "Trò chơi"], inappropriate: ["🚫", "Không phù hợp lứa tuổi"], unclassified: ["❔", "Trang chưa phân loại"] };
  const catText = v => v === "allow" ? "Được vào" : v === "block" ? "Đang chặn" : "Được vào, có giới hạn thời gian";
  const hhmm = slot => String(Math.floor(slot / 2)).padStart(2, "0") + ":" + (slot % 2 ? "30" : "00");
  function ranges(row) {                       // chuỗi 48 ký tự 0/1 -> các khoảng giờ được dùng máy
    const out = []; let st = -1;
    for (let i = 0; i <= 48; i++) { const on = i < 48 && row[i] === "1"; if (on && st < 0) st = i; if (!on && st >= 0) { out.push(hhmm(st) + "–" + (i === 48 ? "24:00" : hhmm(i))); st = -1; } }
    return out;
  }
  async function load() {
    const [me, sum, audit, reqs] = await Promise.all([OGK.api("GET", "/api/kid/me"), OGK.api("GET", "/api/kid/summary?days=1"), OGK.api("GET", "/api/kid/audit"), OGK.api("GET", "/api/kid/requests")]);
    document.getElementById("hi").textContent = "Chào " + me.name + "!";
    const dow = (new Date().getDay() + 6) % 7, weekend = dow >= 5;               // lịch 0 = Thứ hai
    const quota = weekend ? me.quota_min.weekend : me.quota_min.weekday, usedMin = Math.round(me.used_sec / 60), pct = quota ? Math.min(100, usedMin * 100 / quota) : 0;
    const left = Math.max(0, quota - usedMin);
    const meter = E("div", { class: "meter" + (pct >= 100 ? " bad" : pct >= 80 ? " warn" : ""), role: "img", "aria-label": "Đã dùng " + usedMin + " trên " + quota + " phút" }, E("i", { style: "width:" + pct + "%" }));
    const dev = me.devices.length ? me.devices.map(d => E("li", {}, E("span", { class: "dot " + OGK.live(d.last_seen), "aria-hidden": "true" }), d.hostname, " – ", OGK.ago(d.last_seen))) : [E("li", {}, "Chưa có máy nào được ghép với hồ sơ của em.")];

    const f = { kind: E("select", { "aria-label": "Em muốn xin gì" }, E("option", { value: "more_time" }, "Xin thêm giờ"), E("option", { value: "unblock" }, "Báo trang web bị chặn nhầm")),
                val: E("input", { placeholder: "15 phút / vietjack.com", "aria-label": "Số phút hoặc tên trang web" }), note: E("input", { placeholder: "Em muốn nói thêm gì không? (không bắt buộc)", maxlength: 300 }) };
    f.kind.addEventListener("change", () => { f.val.value = ""; f.val.placeholder = f.kind.value === "more_time" ? "Số phút, ví dụ 15" : "Tên trang web, ví dụ vietjack.com"; });
    const send = E("button", { class: "btn", onclick: async () => {
      try { await OGK.api("POST", "/api/kid/requests", { kind: f.kind.value, subject: f.val.value.trim(), note: f.note.value.trim() }); OGK.toast("Đã gửi cho bố mẹ rồi nhé!"); f.val.value = f.note.value = ""; load(); }
      catch (e) { OGK.toast(e.message); } } }, "Gửi cho bố mẹ");
    const ST = { pending: "Đang chờ bố mẹ", approved: "Bố mẹ đồng ý ✓", denied: "Bố mẹ chưa đồng ý" };

    root.replaceChildren(
      card(E("h2", {}, "Hôm nay em đã dùng máy"), E("p", { style: "margin:0" }, E("b", {}, usedMin + " phút"), " / " + quota + " phút"), meter,
        E("p", { class: "sub", style: "margin:0" }, left ? "Còn khoảng " + left + " phút." : "Em đã dùng hết thời gian hôm nay. Em có thể xin bố mẹ thêm giờ ở bên dưới.")),
      card(E("h2", {}, "Giờ em được dùng máy"), E("ul", { class: "ranges" }, (ranges(me.schedule[dow]).length ? ranges(me.schedule[dow]) : ["Hôm nay không có khung giờ nào"]).map(t => E("li", {}, t))),
        E("p", { class: "sub", style: "margin:8px 0 0" }, "Luật do " + (me.set_by || "bố mẹ") + " đặt. Ngoài khung giờ, máy sẽ nhắc em rồi khóa lại.")),
      card(E("h2", {}, "Các loại trang web"), E("ul", { class: "kcats" }, Object.entries(me.categories).map(([k, v]) => E("li", {}, E("span", { "aria-hidden": "true", style: "font-size:1.4rem" }, (CAT[k] || ["", k])[0]), E("div", {}, E("b", {}, (CAT[k] || ["", k])[1]), E("br"), E("small", {}, catText(v) + (v.startsWith("budget:") && me.groups[v.slice(7)] ? " (" + me.groups[v.slice(7)].limit_min + " phút/ngày)" : ""))))))),
      card(E("h2", {}, "Xin bố mẹ"), E("div", { class: "row" }, f.kind, f.val), E("div", { class: "row", style: "margin-top:10px" }, f.note, send),
        reqs.items.length ? E("ul", { style: "padding-left:18px;margin:12px 0 0" }, reqs.items.slice(0, 6).map(r => E("li", {}, (r.kind === "more_time" ? "Xin thêm " + r.subject + " phút" : "Báo chặn nhầm " + r.subject) + " – ", E("b", {}, ST[r.status] || r.status), r.response_text && r.status !== "pending" ? " (“" + r.response_text + "”)" : ""))) : null),
      card(E("h2", {}, "Máy của em"), E("ul", { style: "padding-left:18px;margin:0" }, dev)),
      card(E("h2", {}, "Phần mềm này ghi nhận gì về em?"), E("p", { style: "margin:0 0 8px" }, "Chỉ những thứ này: ", E("b", {}, "em dùng máy bao lâu"), ", ", E("b", {}, "em mở ứng dụng nào"), ", ", E("b", {}, "em vào tên trang web nào"), " (chỉ tên trang, không phải nội dung), và lúc nào có trang bị chặn."),
        E("p", { style: "margin:0" }, "Phần mềm ", E("b", {}, "không"), " đọc tin nhắn, không chụp màn hình, không ghi phím em gõ, không xem camera. Bố mẹ xem cùng bản báo cáo như em đang xem. Nếu em thấy không ổn, em có thể nói chuyện với bố mẹ hoặc gọi tổng đài bảo vệ trẻ em ", E("b", {}, "111"), " (miễn phí).")),
      card(E("h2", {}, "Hôm nay em đã vào gì?"), E("p", { style: "margin:0 0 6px" }, "Số lần trang bị chặn: ", E("b", {}, String(sum.blocked))),
        E("ul", { style: "padding-left:18px;margin:0" }, (sum.top_domains.length ? sum.top_domains.slice(0, 5).map(d => E("li", {}, d.name, " – ", d.count, " lần")) : [E("li", {}, "Chưa có dữ liệu hôm nay.")]))),
      card(E("h2", {}, "Ai đã đổi luật gần đây?"), audit.items.length ? E("ul", { style: "padding-left:18px;margin:0" }, audit.items.slice(0, 8).map(a => E("li", {}, OGK.when(a.ts), " – ", E("b", {}, a.actor), ": ", a.summary))) : E("p", { class: "empty", style: "margin:0" }, "Chưa có thay đổi nào.")));
  }
  load().catch(e => { root.replaceChildren(card(E("p", { class: "msg" }, "Lỗi: " + e.message))); });
})();
