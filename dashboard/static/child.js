"use strict";
(async () => {
  await OGK.init();
  const E = OGK.el, $ = id => document.getElementById(id);
  const id = $("shell").dataset.child, base = "/api/children/" + id;
  const S = { kid: null, policy: null, requests: [], page: "overview" };
  const CAT = { education: ["Học tập", "📘"], entertainment: ["Giải trí", "🎬"], social: ["Mạng xã hội", "💬"], games: ["Trò chơi", "🎮"], inappropriate: ["Không phù hợp lứa tuổi", "⛔"], unclassified: ["Chưa phân loại", "❔"] };
  const DAYS = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];
  const NAV = [["overview", "🏠", "Tổng quan"], ["apps", "🧩", "Ứng dụng & Khung giờ"], ["web", "🌐", "Lọc web"], ["report", "📊", "Báo cáo"], ["requests", "📨", "Yêu cầu"],
               ["remote", "📡", "Điều khiển từ xa"], ["devices", "💻", "Thiết bị"], ["audit", "📜", "Nhật ký"], ["profile", "👪", "Hồ sơ & Độ tuổi"]];
  // mức mặc định theo độ tuổi (khớp ogk_common/policy.py; hạn mức là gợi ý của giao diện)
  const PRESET = {
    "6-11":  { name: "Chặt chẽ", quota: [90, 120], cats: { education: "allow", entertainment: "allow", social: "block", games: "budget:games", inappropriate: "block", unclassified: "allow" }, groups: { games: 45 },
               items: ["Mạng xã hội bị chặn", "Game có ngân sách 45 phút", "Lọc web theo nhóm", "1 giờ 30 phút/ngày"] },
    "12-14": { name: "Cân bằng", quota: [120, 150], cats: { education: "allow", entertainment: "allow", social: "budget:social", games: "budget:games", inappropriate: "block", unclassified: "allow" }, groups: { games: 45, social: 30 },
               items: ["Mạng xã hội có ngân sách 30 phút", "Game 45 phút", "Chỉ chặn nội dung không phù hợp", "2 giờ/ngày"] },
    "15-17": { name: "Nới dần", quota: [180, 240], cats: { education: "allow", entertainment: "allow", social: "allow", games: "budget:games", inappropriate: "block", unclassified: "allow" }, groups: { games: 60 },
              items: ["Tự quản phần lớn", "Chỉ chặn nội dung không phù hợp", "Báo cáo cùng xem", "3 giờ/ngày"] },
  };
  const fmMin = m => m >= 60 ? Math.floor(m / 60) + " giờ" + (m % 60 ? " " + (m % 60) + " phút" : "") : m + " phút";
  const head = (t, s) => [E("h2", {}, t), E("p", { class: "sub" }, s)];
  const card = (...k) => E("div", { class: "card" }, k);
  const who = a => a.startsWith("parent:") ? "Phụ huynh" : a === "agent" ? "Hệ thống" : a;
  const activeDevs = () => S.kid.devices.filter(d => !d.revoked);
  const pendingN = () => S.requests.filter(r => r.status === "pending").length;
  const reqMinutes = r => /^\d+$/.test(r.subject) ? +r.subject : 15;

  // ---------- dữ liệu ----------
  async function loadKid() { S.kid = (await OGK.api("GET", "/api/children")).find(k => String(k.id) === id); if (!S.kid) throw new Error("Không tìm thấy hồ sơ"); $("kname").textContent = S.kid.name; $("av").textContent = S.kid.name.trim().charAt(0).toUpperCase(); }
  async function loadPolicy() { S.policy = await OGK.api("GET", base + "/policy"); $("kage").textContent = (S.policy.age_band || S.kid.age_band).replace("-", "–") + " tuổi"; }
  async function loadReqs() { S.requests = (await OGK.api("GET", base + "/requests")).items; renderNav(); }
  async function savePolicy(P, okMsg) { const r = await OGK.api("PUT", base + "/policy", P); await loadPolicy(); OGK.toast((okMsg || "Đã lưu") + " – phiên bản " + r.version + ", hiệu lực trên máy con trong tối đa 60 giây"); }
  async function sendCommand(d, kind, minutes) {
    if (kind === "lock" && !(await OGK.confirm("Khóa máy của con?", "Máy sẽ khóa ngay, con sẽ thấy thông báo công khai là Bố/Mẹ vừa khóa.", "Khóa ngay", true))) return;
    try { const r = await OGK.api("POST", "/api/devices/" + d.id + "/commands", { kind, minutes: minutes || 15 });
      OGK.toast(r.pushed ? "Đã gửi tới máy con." : "Máy con chưa kết nối, lệnh sẽ tới ở nhịp liên lạc kế tiếp (tối đa 60 giây)."); } catch (e) { OGK.toast(e.message); }
  }

  // ---------- điều hướng ----------
  const isMobile = () => document.documentElement.dataset.ui === "mobile";
  const TABS = ["overview", "web", "requests", "remote"], SHORT = { overview: "Tổng quan", web: "Lọc web", requests: "Yêu cầu", remote: "Từ xa" };
  const NEEDS_POLICY = new Set(["overview", "apps", "web", "report", "profile"]);
  function openMore() {                                              // "Thêm" trên thanh tab: các mục còn lại, dạng bảng trượt từ dưới lên
    OGK.modal(close => [E("h3", {}, "Thêm"),
      E("div", { class: "list" }, NAV.filter(n => !TABS.includes(n[0])).map(([k, ic, name]) => E("button", { type: "button", class: "item more-item", "aria-current": S.page === k ? "page" : null, onclick: () => { close(); location.hash = k; } },
        E("span", { class: "ico i-pri", "aria-hidden": "true" }, ic), E("span", { class: "body t" }, name)))),
      E("div", { class: "acts" }, E("button", { class: "btn line", onclick: close }, "Đóng"))]);
  }
  function renderNav() {
    $("nav").replaceChildren(...NAV.map(([k, ic, name]) => E("button", { "aria-current": S.page === k ? "page" : null, onclick: () => { location.hash = k; } },
      E("span", { class: "ic", "aria-hidden": "true" }, ic), name, k === "requests" && pendingN() ? E("span", { class: "badge" }, pendingN()) : null)));
    const tb = $("tabbar");                                          // thanh tab dưới cùng cho điện thoại (CSS chỉ hiện ở giao diện điện thoại)
    if (tb) tb.replaceChildren(...NAV.filter(n => TABS.includes(n[0])).map(([k, ic]) => E("button", { type: "button", "aria-current": S.page === k ? "page" : null, onclick: () => { location.hash = k; } },
      E("span", { class: "ic", "aria-hidden": "true" }, ic), SHORT[k], k === "requests" && pendingN() ? E("span", { class: "badge" }, pendingN()) : null)),
      E("button", { type: "button", "aria-haspopup": "dialog", "aria-current": !TABS.includes(S.page) ? "page" : null, onclick: openMore }, E("span", { class: "ic", "aria-hidden": "true" }, "☰"), "Thêm"));
  }
  async function show(page) {
    if (!PAGES[page]) page = "overview";
    S.page = page; renderNav(); const panel = $("panel"); panel.replaceChildren(E("p", { class: "empty" }, "Đang tải…"));
    try {
      // Luôn lấy chính sách MỚI NHẤT từ máy chủ. Bản cũ dùng bản đã tải lúc mở trang: sau khi duyệt "báo chặn nhầm" (máy chủ đổi luật chặn -> cho phép)
      // mục "Luật tên miền riêng" vẫn hiện "Chặn", và bấm Lưu còn GHI ĐÈ mất luật vừa duyệt.
      if (NEEDS_POLICY.has(page)) await loadPolicy();
      const node = await PAGES[page](); panel.replaceChildren(node); window.scrollTo(0, 0);
    } catch (e) { panel.replaceChildren(card(E("p", { class: "msg" }, "Lỗi: " + e.message))); }
  }
  window.addEventListener("hashchange", () => show(location.hash.slice(1)));
  window.addEventListener("ogk-ui", () => show(S.page));            // đổi giao diện điện thoại <-> máy tính: dựng lại trang hiện tại
  let painting = null; window.addEventListener("pointerup", () => { painting = null; });

  // ================= TỔNG QUAN =================
  async function overview() {
    const [today, audit] = await Promise.all([OGK.api("GET", base + "/report?days=1"), OGK.api("GET", base + "/audit")]);
    await loadReqs();
    const used = today.daily.length ? today.daily[today.daily.length - 1].seconds : 0;
    const wd = (new Date().getDay() + 6) % 7, quota = S.policy.daily_quota_min[wd >= 5 ? "weekend" : "weekday"] * 60, left = Math.max(0, quota - used), act = activeDevs();
    const lead = !act.length ? E("p", { class: "lead" }, "Chưa có máy nào được ghép đôi với ", E("b", {}, S.kid.name), ". Vào mục Thiết bị để tạo mã ghép.")
      : E("p", { class: "lead" }, E("b", {}, S.kid.name), " đã dùng máy ", E("mark", {}, OGK.fmt(used)), " hôm nay, còn lại ", E("mark", {}, OGK.fmt(left)), ". ",
          today.blocked ? ["Có ", E("b", {}, String(today.blocked)), " lần bị chặn. "] : "Chưa có lần nào bị chặn. ",
          pendingN() ? ["Con có ", E("b", {}, String(pendingN())), " yêu cầu đang chờ bạn."] : "");
    const d = act[0];
    const btns = !act.length ? [E("button", { class: "btn", onclick: () => { location.hash = "devices"; } }, "💻 Ghép đôi máy")]
      : [pendingN() ? E("button", { class: "btn", onclick: () => { location.hash = "requests"; } }, "📨 Xem yêu cầu") : null,
         E("button", { class: pendingN() ? "btn soft" : "btn", onclick: () => sendCommand(d, "add_time", 15) }, "➕ Cộng 15 phút"),
         E("button", { class: "btn soft", onclick: () => { location.hash = "remote"; } }, "📡 Gửi lệnh khác")];
    const log = audit.items.slice(0, 5).map(a => E("div", { class: "d", style: "font-size:.88rem" }, E("b", {}, OGK.when(a.ts) + " · " + who(a.actor) + ": "), a.summary || a.action));
    return E("div", {}, head("Tổng quan hôm nay", "Mọi thứ con thấy trên máy, bạn đều thấy ở đây, và ngược lại."),
      card(lead, E("div", { class: "row c" }, btns)),
      E("div", { class: "grid2" },
        card(E("h3", {}, "Trạng thái máy của con"), act.length ? E("div", { class: "list" }, act.map(x => E("div", {}, E("span", { class: "dot " + OGK.live(x.last_seen), "aria-hidden": "true" }), E("b", {}, x.hostname), " – ", OGK.ago(x.last_seen), " (", x.state || "?", ")"))) : E("p", { class: "empty" }, "Chưa có máy nào."),
          E("p", { class: "sub", style: "margin:10px 0 0" }, "Khi mất mạng, máy vẫn áp dụng quy tắc đã có.")),
        card(E("h3", {}, "Nhật ký công khai"), E("p", { class: "sub", style: "margin:0 0 8px" }, "Con cũng xem được danh sách này."), E("div", { class: "list" }, log.length ? log : [E("p", { class: "empty" }, "Chưa có thay đổi nào.")]))));
  }

  // ================= ỨNG DỤNG & KHUNG GIỜ =================
  async function apps() {
    const P = structuredClone(S.policy), msg = E("p", { class: "msg", role: "alert" });
    const slider = (label, key) => { const out = E("b", {}, fmMin(P.daily_quota_min[key]));
      return E("label", { class: "f" }, E("span", {}, label + ": ", out), E("input", { type: "range", min: 0, max: 600, step: 15, value: P.daily_quota_min[key], "aria-label": label, oninput: e => { P.daily_quota_min[key] = +e.target.value; out.textContent = fmMin(P.daily_quota_min[key]); } })); };
    const sel = (label, opts, cur, set) => E("label", { class: "f" }, label, E("select", { onchange: e => set(+e.target.value) }, opts.map(([v, t]) => E("option", { value: v, selected: v === cur }, t))));
    const lim = (g, label) => E("label", { class: "f" }, label, E("input", { type: "number", min: 0, max: 1440, placeholder: "Không giới hạn", value: P.groups[g]?.limit_min ?? "", onchange: e => { if (e.target.value === "") delete P.groups[g]; else P.groups[g] = { limit_min: +e.target.value }; } }));

    const grid = E("div", { class: "sched", "aria-label": "Lịch tuần" }, E("div", {}, ""), Array.from({ length: 48 }, (_, h) => E("div", {}, h % 4 === 0 ? String(h / 2) : "")));
    P.schedule.forEach((row, d) => { grid.append(E("div", {}, DAYS[d])); for (let s = 0; s < 48; s++) { const c = E("div", { class: "cell" + (row[s] === "1" ? " on" : ""), title: DAYS[d] + " " + String(Math.floor(s / 2)).padStart(2, "0") + ":" + (s % 2 ? "30" : "00") }); c.dataset.d = d; c.dataset.s = s; grid.append(c); } });
    const paint = (c, v) => { const d = +c.dataset.d, s = +c.dataset.s, r = P.schedule[d].split(""); r[s] = v; P.schedule[d] = r.join(""); c.classList.toggle("on", v === "1"); };
    grid.addEventListener("pointerdown", e => { const c = e.target.closest(".cell"); if (!c) return; painting = c.classList.contains("on") ? "0" : "1"; paint(c, painting); });
    grid.addEventListener("pointerover", e => { const c = e.target.closest(".cell"); if (painting && c) paint(c, painting); });
    // Điện thoại: lưới 48 cột phải cuộn ngang + kéo ngón tay để tô => vừa khó dùng vừa chặn cuộn trang. Thay bằng chọn ngày + chạm từng khung 30 phút.
    const hh = s => String(Math.floor(s / 2)).padStart(2, "0") + ":" + (s % 2 ? "30" : "00");
    const rng = row => { const out = []; let st = -1; for (let i = 0; i <= 48; i++) { const on = i < 48 && row[i] === "1"; if (on && st < 0) st = i; if (!on && st >= 0) { out.push(hh(st) + "–" + (i === 48 ? "24:00" : hh(i))); st = -1; } } return out; };
    let redrawM = () => {};
    const mobileSched = () => {
      let day = (new Date().getDay() + 6) % 7;
      const chips = E("div", { class: "dchips", role: "group", "aria-label": "Chọn ngày" }), slots = E("div", { class: "slots", role: "group", "aria-label": "Các khung 30 phút" }), sum = E("p", { class: "sub", style: "margin:10px 0" });
      const setRow = (v) => { P.schedule[day] = v; redrawM(); };
      redrawM = () => {
        chips.replaceChildren(...DAYS.map((n, d) => E("button", { type: "button", class: "dchip", "aria-pressed": day === d, onclick: () => { day = d; redrawM(); } }, n)));
        slots.replaceChildren(...Array.from({ length: 48 }, (_, i) => { const on = P.schedule[day][i] === "1";
          return E("button", { type: "button", class: "slot" + (on ? " on" : ""), "aria-pressed": on, "aria-label": hh(i) + (on ? " được dùng" : " bị khóa"), onclick: () => { const r = P.schedule[day].split(""); r[i] = on ? "0" : "1"; P.schedule[day] = r.join(""); redrawM(); } }, hh(i)); }));
        const r = rng(P.schedule[day]); sum.replaceChildren("Thứ ", E("b", {}, DAYS[day]), ": ", r.length ? E("b", {}, r.join(", ")) : "khóa cả ngày");
      };
      redrawM();
      return E("div", {}, chips, E("p", { class: "sub", style: "margin:10px 0 8px" }, "Chạm vào từng khung 30 phút: xanh = được dùng máy, gạch đỏ = khóa."), slots, sum,
        E("div", { class: "row c" }, E("button", { class: "btn soft sm", onclick: () => setRow("1".repeat(48)) }, "Cho phép cả ngày"), E("button", { class: "btn soft sm", onclick: () => setRow("0".repeat(48)) }, "Khóa cả ngày"),
          E("button", { class: "btn soft sm", onclick: () => { const row = P.schedule[day]; P.schedule = P.schedule.map(() => row); redrawM(); OGK.toast("Đã chép lịch ngày " + DAYS[day] + " sang cả tuần"); } }, "Chép sang cả tuần")));
    };
    const preset = (fn) => () => { P.schedule = Array.from({ length: 7 }, (_, d) => Array.from({ length: 48 }, (_, s) => fn(d, s) ? "1" : "0").join("")); grid.querySelectorAll(".cell").forEach(c => c.classList.toggle("on", P.schedule[+c.dataset.d][+c.dataset.s] === "1")); redrawM(); };

    const tbody = E("tbody"), modeSel = E("select", { class: "auto", onchange: e => { P.app_mode = e.target.value; } }, [["denylist", "Chặn theo danh sách"], ["allowlist", "Chỉ cho phép theo danh sách"]].map(([v, t]) => E("option", { value: v, selected: P.app_mode === v }, t)));
    const drawRules = () => tbody.replaceChildren(...(P.app_rules.length ? P.app_rules.map((r, i) => E("tr", {}, E("td", { "data-label": "Tên tệp" }, r.name || "(theo hash)"), E("td", { class: "mcol", "data-label": "SHA-256" }, (r.sha256 || "").slice(0, 12) || "—"), E("td", { "data-label": "Hành động" }, r.action === "block" ? "Chặn" : "Cho phép"), E("td", { class: "mcol", "data-label": "Nhóm" }, r.group || "—"),
      E("td", {}, E("button", { class: "btn soft sm", onclick: () => { P.app_rules.splice(i, 1); drawRules(); } }, "Xóa")))) : [E("tr", {}, E("td", { class: "empty" }, "Chưa có luật nào."))]));
    drawRules();
    const nIn = E("input", { type: "text", placeholder: "game.exe", "aria-label": "Tên tệp" }), hIn = E("input", { type: "text", placeholder: "64 ký tự hex (tuỳ chọn)", "aria-label": "SHA-256" });
    const gSel = E("select", { class: "auto", "aria-label": "Nhóm" }, [["", "(không nhóm)"], ["games", "Trò chơi"], ["social", "Mạng xã hội"]].map(([v, t]) => E("option", { value: v }, t)));
    const aSel = E("select", { class: "auto", "aria-label": "Hành động" }, E("option", { value: "block" }, "Chặn"), E("option", { value: "allow" }, "Cho phép"));
    const addRule = () => { const n = nIn.value.trim(), h = hIn.value.trim().toLowerCase(); if (!n && !h) return; if (h && !/^[0-9a-f]{64}$/.test(h)) { msg.textContent = "SHA-256 phải gồm 64 ký tự hex."; return; }
      msg.textContent = ""; P.app_rules.push({ name: n || undefined, sha256: h || undefined, action: aSel.value, group: gSel.value || null }); nIn.value = hIn.value = ""; drawRules(); };

    return E("div", {}, head("Ứng dụng & Khung giờ", "Hạn mức mỗi ngày, ngân sách theo nhóm và giờ được phép dùng máy."),
      E("div", { class: "grid2" },
        card(E("h3", {}, "Hạn mức mỗi ngày"), slider("Ngày thường", "weekday"), slider("Cuối tuần", "weekend"),
          sel("Ân hạn trước khi khóa", [[0, "Không có"], [30, "30 giây"], [60, "60 giây"], [120, "2 phút"]], P.grace_sec, v => { P.grace_sec = v; }),
          sel("Coi là nghỉ nếu không thao tác", [[120, "2 phút"], [300, "5 phút"], [600, "10 phút"], [900, "15 phút"]], P.idle_timeout_sec, v => { P.idle_timeout_sec = v; })),
        card(E("h3", {}, "Ngân sách theo nhóm"), E("p", { class: "sub", style: "margin:0 0 10px" }, "Áp dụng khi nhóm trang web ở chế độ “Tính vào ngân sách” (mục Lọc web)."), lim("games", "🎮 Trò chơi (phút/ngày)"), lim("social", "💬 Mạng xã hội (phút/ngày)"))),
      card(E("h3", {}, "Thời khóa biểu máy tính (bấm hoặc kéo để đổi, mỗi ô 30 phút)"), E("div", { class: "legend" }, E("span", {}, E("i", { class: "lg-on" }), "Được dùng"), E("span", {}, E("i", { class: "lg-off" }), "Khóa")),
        isMobile() ? mobileSched() : E("div", { class: "scroll" }, grid),
        E("div", { class: "row c", style: "margin-top:12px" }, E("button", { class: "btn soft sm", onclick: preset((d, s) => s >= 12 && s < 42) }, "Giờ học 6:00–21:00"), E("button", { class: "btn soft sm", onclick: preset(() => true) }, "Cho phép tất cả"), E("button", { class: "btn soft sm", onclick: preset(() => false) }, "Khóa tất cả"))),
      card(E("h3", {}, "Luật ứng dụng"), E("label", { class: "f" }, "Chế độ", modeSel),
        E("div", { class: "row" }, E("label", { class: "f sp" }, "Tên tệp", nIn), E("label", { class: "f sp" }, "SHA-256 (chống đổi tên)", hIn), E("label", { class: "f" }, "Nhóm", gSel), E("label", { class: "f" }, "Hành động", aSel), E("button", { class: "btn soft", style: "margin-bottom:12px", onclick: addRule }, "Thêm")),
        E("table", { class: "stack" }, tbody)),
      E("div", { class: "row c savebar" }, E("button", { class: "btn", onclick: async () => { msg.textContent = ""; try { await savePolicy(P, "Đã lưu hạn mức và khung giờ"); show("apps"); } catch (e) { msg.textContent = e.message; } } }, "Lưu thay đổi")), msg);
  }

  // ================= LỌC WEB =================
  async function web() {
    const P = structuredClone(S.policy), msg = E("p", { class: "msg", role: "alert" });
    const MODES = [["allow", "Cho phép"], ["block", "Chặn"], ["budget:games", "Tính vào ngân sách Trò chơi"], ["budget:social", "Tính vào ngân sách Mạng xã hội"]];
    const cats = E("div", { class: "list" }, Object.entries(CAT).map(([k, [name, ic]]) => E("div", { class: "item" }, E("span", { "aria-hidden": "true" }, ic), E("div", { class: "body t" }, name),
      E("select", { class: "auto", "aria-label": name, onchange: e => { P.categories[k] = e.target.value; } }, MODES.map(([v, t]) => E("option", { value: v, selected: P.categories[k] === v }, t))))));
    const tbody = E("tbody"), draw = () => tbody.replaceChildren(...(P.domain_rules.length ? P.domain_rules.map((r, i) => E("tr", {}, E("td", { "data-label": "Tên miền" }, r.domain), E("td", { "data-label": "Hành động" }, r.action === "block" ? "Chặn" : "Cho phép"), E("td", {}, E("button", { class: "btn soft sm", onclick: () => { P.domain_rules.splice(i, 1); draw(); } }, "Xóa")))) : [E("tr", {}, E("td", { class: "empty" }, "Chưa có luật riêng."))]));
    draw();
    const dIn = E("input", { type: "text", placeholder: "example.com", "aria-label": "Tên miền riêng" }), dAct = E("select", { class: "auto", "aria-label": "Hành động" }, E("option", { value: "block" }, "Chặn"), E("option", { value: "allow" }, "Cho phép"));
    // ô thử tên miền: nhóm lấy từ server, quyết định tính theo cấu hình đang chỉnh (chưa lưu)
    const res = E("p", { class: "sub", style: "margin:10px 0 0" }), tIn = E("input", { type: "text", placeholder: "facebook.com", "aria-label": "Tên miền cần kiểm tra" });
    const test = async () => {
      try { const r = await OGK.api("GET", "/api/classify?domain=" + encodeURIComponent(tIn.value)); let block, why;
        const rule = P.domain_rules.filter(x => r.domain === x.domain || r.domain.endsWith("." + x.domain)).sort((a, b) => b.domain.length - a.domain.length)[0];
        const ov = Object.entries(P.category_overrides || {}).filter(([d]) => r.domain === d || r.domain.endsWith("." + d)).sort((a, b) => b[0].length - a[0].length)[0], cat = ov ? ov[1] : r.category;
        if (rule) { block = rule.action === "block"; why = "luật riêng của phụ huynh"; } else { const m = P.categories[cat]; block = m === "block"; why = "nhóm “" + CAT[cat][0] + "”" + (ov ? " (do bạn chỉnh)" : "") + (m.startsWith("budget:") ? " – tính vào ngân sách, chặn khi hết giờ" : ""); }
        res.replaceChildren(E("span", { class: "chip " + (block ? "bad" : "ok") }, block ? "⛔ Bị chặn" : "✓ Cho phép"), "  " + r.domain + " – " + why);
      } catch (e) { res.textContent = e.message; }
    };
    tIn.addEventListener("keydown", e => e.key === "Enter" && test());

    // ---- Danh sách trang theo nhóm: XEM các tên miền thuộc từng nhóm, CHUYỂN nhóm, THÊM tên miền vào nhóm (lưu trong chính sách: category_overrides) ----
    P.category_overrides = P.category_overrides || {};
    const CLS = await OGK.api("GET", "/api/classification"), builtin = {};
    for (const [c, ds] of Object.entries(CLS.categories)) for (const d of ds) builtin[d] = c;
    let cur = "social", q = "";
    const eff = d => P.category_overrides[d] || builtin[d];
    const members = c => { const set = new Set(); for (const d of Object.keys(builtin)) if (eff(d) === c) set.add(d); for (const [d, v] of Object.entries(P.category_overrides)) if (v === c) set.add(d); return [...set].sort(); };
    const move = (d, to) => { if (builtin[d] === to) delete P.category_overrides[d]; else P.category_overrides[d] = to; drawCls(); };
    const tabs = E("select", { class: "auto", "aria-label": "Chọn nhóm để xem" }), listEl = E("div", { class: "list", style: "margin-top:10px;max-height:420px;overflow:auto" }), info = E("p", { class: "sub", style: "margin:8px 0 0" });
    const find = E("input", { type: "search", placeholder: "Tìm tên miền trong nhóm…", "aria-label": "Tìm tên miền" }); find.addEventListener("input", () => { q = find.value.trim().toLowerCase(); drawCls(); });
    tabs.addEventListener("change", () => { cur = tabs.value; drawCls(); });
    const addIn = E("input", { type: "text", placeholder: "tên-trang.com", "aria-label": "Tên miền cần thêm vào nhóm" }), addCat = E("select", { class: "auto", "aria-label": "Nhóm" }, Object.entries(CAT).map(([k, [n]]) => E("option", { value: k }, n)));
    function drawCls() {
      tabs.replaceChildren(...Object.entries(CAT).map(([k, [n, ic]]) => E("option", { value: k, selected: k === cur }, ic + " " + n + " (" + members(k).length + ")")));
      const rows = members(cur).filter(d => !q || d.includes(q));
      listEl.replaceChildren(...(rows.length ? rows.map(d => {
        const custom = d in P.category_overrides, orig = builtin[d];
        const sel = E("select", { class: "auto", "aria-label": "Chuyển " + d + " sang nhóm khác", onchange: e => { if (e.target.value) move(d, e.target.value); } }, E("option", { value: "" }, "Chuyển nhóm…"), ...Object.entries(CAT).filter(([k]) => k !== cur).map(([k, [n]]) => E("option", { value: k }, n)));
        return E("div", { class: "item" }, E("div", { class: "body" }, E("div", { class: "t" }, d), E("div", { class: "d" }, custom ? (orig ? "Bạn đã chuyển từ nhóm “" + CAT[orig][0] + "”" : "Do bạn thêm") : "Mặc định")), sel,
          custom ? E("button", { class: "btn soft sm", onclick: () => { delete P.category_overrides[d]; drawCls(); } }, orig ? "Hoàn tác" : "Xóa") : null);
      }) : [E("p", { class: "empty" }, members(cur).length ? "Không có tên miền khớp." : "Nhóm này chưa có tên miền nào.")]));
      const n = Object.keys(P.category_overrides).length;
      info.textContent = "Bảng mặc định có " + CLS.total + " tên miền; bạn đã chỉnh " + n + ". Tên miền con (vd. m.facebook.com) theo nhóm của tên miền cha. Nhớ bấm “Lưu thay đổi” bên dưới.";
    }
    drawCls();
    const clsCard = card(E("h3", {}, "Danh sách trang theo nhóm"), E("p", { class: "sub", style: "margin:0 0 10px" }, "Xem các trang thuộc từng nhóm và chỉnh lại cho phù hợp với con: chuyển trang sang nhóm khác, hoặc thêm trang mới vào một nhóm."),
      E("div", { class: "row" }, tabs, E("div", { class: "sp" }, find)), listEl, info,
      E("div", { class: "row", style: "margin-top:12px" }, E("div", { class: "sp" }, addIn), addCat, E("button", { class: "btn soft", onclick: () => {
        const d = addIn.value.trim().toLowerCase().replace(/^https?:\/\//, "").split("/")[0]; if (!/^[a-z0-9][a-z0-9.-]*\.[a-z0-9-]{2,}$/.test(d)) { OGK.toast("Hãy nhập tên miền, ví dụ vietjack.com"); return; }
        cur = addCat.value; move(d, cur); addIn.value = ""; } }, "Thêm vào nhóm")));
    return E("div", {}, head("Lọc web", "Chặn theo nhóm tên miền ngay ở bước phân giải DNS. Không đọc nội dung trang, không lưu địa chỉ đầy đủ."),
      E("div", { class: "grid2" },
        card(E("h3", {}, "Nhóm trang web"), cats, E("label", { class: "f inline", style: "margin:14px 0 0" }, E("span", { class: "switch" }, E("input", { type: "checkbox", checked: P.safesearch, onchange: e => { P.safesearch = e.target.checked; } }), E("span")), "Ép SafeSearch (Google, Bing, YouTube, DuckDuckGo)")),
        E("div", {}, card(E("h3", {}, "Thử một tên miền"), E("div", { class: "row" }, E("div", { class: "sp" }, tIn), E("button", { class: "btn", onclick: test }, "Kiểm tra")), res),
          card(E("h3", {}, "Luật tên miền riêng"), E("div", { class: "row" }, E("div", { class: "sp" }, dIn), dAct, E("button", { class: "btn soft", onclick: () => { const d = dIn.value.trim().toLowerCase(); if (!d) return; P.domain_rules.push({ domain: d, action: dAct.value }); dIn.value = ""; draw(); } }, "Thêm")), E("table", { class: "stack", style: "margin-top:10px" }, tbody)))),
      clsCard,
      E("div", { class: "row c savebar" }, E("button", { class: "btn", onclick: async () => { msg.textContent = ""; try { await savePolicy(P, "Đã lưu luật lọc web"); } catch (e) { msg.textContent = e.message; } } }, "Lưu thay đổi")), msg);
  }

  // ================= BÁO CÁO =================
  async function report() {
    const days = E("select", { class: "auto", "aria-label": "Khoảng thời gian" }, [[7, "7 ngày"], [1, "Hôm nay"], [30, "30 ngày"]].map(([v, t]) => E("option", { value: v }, t)));
    const out = E("div"); let last = null;
    async function draw() {
      const r = last = await OGK.api("GET", base + "/report?days=" + days.value), quotaSec = S.policy.daily_quota_min.weekday * 60, mx = Math.max(1, quotaSec, ...r.daily.map(d => d.seconds));
      const plot = E("div", { class: "plot", role: "img", "aria-label": "Biểu đồ thời gian dùng máy theo ngày" }), axis = E("div", { class: "axis" });
      const dense = r.daily.length > (isMobile() ? 8 : 16); plot.classList.toggle("dense", dense); axis.classList.toggle("dense", dense);       // nhiều cột: ẩn số trên cột, nhãn trục cách quãng (không đè lên nhau)
      r.daily.forEach((d, i) => { const bar = E("div", { class: "bar", title: d.day + ": " + OGK.fmt(d.seconds) }); bar.style.setProperty("--h", d.seconds / mx);
        plot.append(E("div", { class: "col" + (i === r.daily.length - 1 ? " today" : "") }, E("div", { class: "val" }, d.seconds ? Math.round(d.seconds / 60) + "p" : ""), bar)); axis.append(E("span", {}, dense && (r.daily.length - 1 - i) % 5 ? "" : d.day.slice(8) + "/" + d.day.slice(5, 7))); });
      const q = E("div", { class: "quota-line" }); q.style.setProperty("--q", quotaSec / mx); plot.append(q);
      const rows = (arr, f) => arr.length ? arr.map(f) : [E("tr", {}, E("td", { class: "empty" }, "Chưa có dữ liệu."))];
      const mxa = Math.max(1, ...r.top_apps.map(a => a.seconds)), mxd = Math.max(1, ...r.top_domains.map(d => d.count));
      const meter = v => E("td", { class: "mcol", style: "width:35%" }, E("div", { class: "meter" }, E("i", { style: "width:" + Math.round(100 * v) + "%" })));
      out.replaceChildren(card(E("h3", {}, "Thời gian dùng máy theo ngày (phút)"), plot, axis, E("p", { class: "legend" }, E("span", {}, E("i", { class: "lg-quota" }), "Hạn mức ngày thường: " + S.policy.daily_quota_min.weekday + " phút")), E("p", { class: "empty" }, "Tổng cộng: " + OGK.fmt(r.total_sec) + " trong " + r.days + " ngày.")),
        E("div", { class: "grid2" }, card(E("h3", {}, "Ứng dụng dùng nhiều nhất"), E("table", {}, rows(r.top_apps, a => E("tr", {}, E("td", {}, a.name), meter(a.seconds / mxa), E("td", {}, OGK.fmt(a.seconds)))))),
          card(E("h3", {}, "Trang web hay vào"), E("table", {}, rows(r.top_domains, d => E("tr", {}, E("td", {}, d.name), meter(d.count / mxd), E("td", {}, d.count + " lần")))))),
        card(E("h3", {}, "Số lần bị chặn: " + r.blocked), E("small", {}, "Mỗi lần chặn, con đều được thấy lý do và người đặt luật.")));
    }
    days.addEventListener("change", draw);
    const csv = () => { if (!last) return; const esc = v => { v = String(v); if (/^[=+\-@]/.test(v)) v = "'" + v; return '"' + v.replace(/"/g, '""') + '"'; };    // chống CSV injection
      const rows = [["loai", "ten", "gia_tri"], ...last.daily.map(d => ["ngay", d.day, d.seconds]), ...last.top_apps.map(a => ["ung_dung", a.name, a.seconds]), ...last.top_domains.map(d => ["ten_mien", d.name, d.count])];
      const url = URL.createObjectURL(new Blob(["\ufeff" + rows.map(r => r.map(esc).join(",")).join("\n")], { type: "text/csv" })); E("a", { href: url, download: "bao-cao.csv" }).click(); URL.revokeObjectURL(url); };
    await draw();
    return E("div", {}, head("Báo cáo", "Con xem được cùng báo cáo này trên máy của con."), E("div", { class: "row c", style: "margin-bottom:14px" }, E("label", { class: "f inline", style: "margin:0" }, "Khoảng thời gian", days), E("button", { class: "btn soft sm", onclick: csv }, "Xuất CSV"), E("button", { class: "btn soft sm", onclick: () => window.print() }, "In / lưu PDF")), out);
  }

  // ================= YÊU CẦU =================
  async function requests() {
    await loadReqs(); const items = S.requests;
    const one = r => { const mins = reqMinutes(r), isTime = r.kind === "more_time";
      const title = isTime ? "Xin thêm " + mins + " phút" : "Báo chặn nhầm: " + r.subject;
      if (r.status !== "pending") return card(E("div", { class: "row c" }, E("h3", { class: "sp", style: "margin:0" }, title), E("span", { class: "chip " + (r.status === "approved" ? "ok" : "bad") }, r.status === "approved" ? "Đã duyệt" : "Đã từ chối")),
        E("p", { class: "empty" }, OGK.when(r.created_at) + (r.note ? " · “" + r.note + "”" : "")), r.response_text ? E("p", { class: "empty" }, "Bạn trả lời: " + r.response_text) : null);
      const mIn = isTime ? E("input", { type: "number", min: 1, max: 240, value: mins, "aria-label": "Số phút cho thêm" }) : null, tIn = E("input", { type: "text", maxlength: 300, placeholder: "Lời nhắn cho con (tuỳ chọn)", "aria-label": "Lời nhắn cho con" });
      const act = ok => async () => { try { await OGK.api("POST", "/api/requests/" + r.id + "/resolve", { approve: ok, response_text: tIn.value, minutes: mIn ? Math.max(1, Math.min(240, +mIn.value || 15)) : 15 }); OGK.toast(ok ? "Đã duyệt – hiệu lực trên máy con ngay" : "Đã từ chối"); show("requests"); } catch (e) { OGK.toast(e.message); } };
      return card(E("div", { class: "row c" }, E("div", { class: "ico i-bad", "aria-hidden": "true" }, isTime ? "⏰" : "🌐"), E("div", { class: "sp" }, E("h3", { style: "margin:0" }, E("mark", {}, title)), E("small", {}, OGK.when(r.created_at) + (r.note ? " · “" + r.note + "”" : "")))),
        E("div", { class: "row", style: "margin-top:12px" }, mIn ? E("label", { class: "f", style: "width:120px;margin:0" }, "Cho thêm (phút)", mIn) : null, E("label", { class: "f sp", style: "margin:0" }, "Trả lời con", tIn),
          E("button", { class: "btn ok", onclick: act(true) }, "Duyệt"), E("button", { class: "btn line", onclick: act(false) }, "Từ chối")));
    };
    return E("div", {}, head("Yêu cầu từ con", "Con có thể xin thêm giờ hoặc báo một trang bị chặn nhầm, kèm lý do. Bạn duyệt hoặc từ chối: đây là cuộc trao đổi, không phải mệnh lệnh."), ...(items.length ? items.map(one) : [card(E("p", { class: "empty" }, "Con chưa gửi yêu cầu nào."))]));
  }

  // ================= ĐIỀU KHIỂN TỪ XA =================
  async function remote() {
    await loadKid(); const act = activeDevs();
    if (!act.length) return E("div", {}, head("Điều khiển từ xa", "Gửi lệnh tới máy của con ở bất cứ đâu."), card(E("p", { class: "empty" }, "Chưa có máy nào được ghép đôi."), E("button", { class: "btn", onclick: () => { location.hash = "devices"; } }, "Ghép đôi máy")));
    let dev = act[0]; const status = E("p", { class: "sub", style: "margin-top:16px" });
    const setStatus = () => status.replaceChildren(E("span", { class: "dot " + OGK.live(dev.last_seen), "aria-hidden": "true" }), "Trạng thái: máy ", E("b", {}, dev.hostname), OGK.live(dev.last_seen) === "live" ? " đang online" : " chưa liên lạc gần đây", ", đồng bộ lần cuối ", OGK.ago(dev.last_seen), ". Khi mất mạng, máy vẫn áp dụng quy tắc đã có.");
    setStatus();
    const minSel = E("select", { class: "auto", "aria-label": "Số phút cộng thêm" }, [15, 30, 45, 60].map(m => E("option", { value: m, selected: m === 15 }, "+" + m + " phút")));
    const pauseSel = E("select", { class: "auto", "aria-label": "Thời lượng tạm nghỉ" }, [[15, "15 phút"], [30, "30 phút"], [60, "1 giờ"], [120, "2 giờ"]].map(([m, l]) => E("option", { value: m, selected: m === 15 }, l)));
    const row = (ico, cls, t, d, ...ctl) => E("div", { class: "item" }, E("div", { class: "ico " + cls, "aria-hidden": "true" }, ico), E("div", { class: "body" }, E("div", { class: "t" }, t), E("div", { class: "d" }, d)), ...ctl);
    return E("div", {}, head("Điều khiển từ xa", "Gửi lệnh tới máy của con ở bất cứ đâu. Mọi lệnh đều hiển thị thông báo công khai cho con – không có điều khiển lén."),
      act.length > 1 ? card(E("label", { class: "f", style: "margin:0" }, "Gửi tới máy", E("select", { onchange: e => { dev = act.find(x => String(x.id) === e.target.value); setStatus(); } }, act.map(x => E("option", { value: x.id }, x.hostname))))) : null,
      E("div", { class: "list" },
        row("⏸", "i-ok", "Tạm nghỉ kiểm soát", "Tạm dừng luật, lọc web và đồng hồ giờ dùng (có ghi nhật ký, con thấy thông báo công khai).", pauseSel, E("button", { class: "btn ok", onclick: () => sendCommand(dev, "pause", +pauseSel.value) }, "Gửi")),
        row("⏳", "i-warn", "Cộng thêm giờ hôm nay", "Cho con thêm thời gian trong hạn mức của ngày hôm nay.", minSel, E("button", { class: "btn warn", onclick: () => sendCommand(dev, "add_time", +minSel.value) }, "Gửi")),
        row("🔒", "i-bad", "Khóa máy ngay", "Khóa màn hình khi cần nhắc con dừng việc đang làm.", E("button", { class: "btn bad", onclick: () => sendCommand(dev, "lock") }, "Gửi")),
        row("🔓", "i-pri", "Mở khóa", "Gỡ lệnh khóa và cho con dùng thêm 15 phút.", E("button", { class: "btn soft", onclick: () => sendCommand(dev, "unlock") }, "Gửi"))), status);
  }

  // ================= THIẾT BỊ =================
  /** Hộp "Tạo mã ghép": hiện mã + đếm ngược; hết hạn mà chưa dùng thì báo và mời tạo mã mới; tự phát hiện khi máy đã ghép xong. */
  function pairingBox() {
    const box = E("div", { style: "margin-top:8px" }), known = S.kid.devices.length;
    let tick = null, poll = null;
    const stop = () => { clearInterval(tick); clearInterval(poll); tick = poll = null; };
    const mmss = ms => { const s = Math.max(0, Math.ceil(ms / 1000)); return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0"); };
    const create = E("button", { class: "btn sm", onclick: start }, "Tạo mã");
    function idle(msg) { stop(); box.replaceChildren(...(msg ? [E("p", { class: "msg", role: "status", style: "margin:0 0 8px" }, msg)] : []), create); create.textContent = msg ? "Tạo mã mới" : "Tạo mã"; }
    async function start() {
      let r; try { r = await OGK.api("POST", base + "/pairing-code"); } catch (e) { OGK.toast(e.message); return; }
      stop(); const deadline = Date.now() + r.expires_in * 1000;
      const codeEl = E("p", { class: "code", style: "margin:6px 0" }, r.code), left = E("b", {}), bar = E("i", {});
      const meter = E("div", { class: "meter", "aria-hidden": "true" }, bar);
      box.replaceChildren(codeEl, E("p", { style: "margin:0" }, "Còn hiệu lực: ", left, " (mã dùng một lần)"), meter);
      const draw = () => {
        if (!document.body.contains(box)) { stop(); return; }                          // đã chuyển sang trang khác
        const rem = deadline - Date.now();
        if (rem <= 0) { idle("⏱ Mã " + r.code + " đã hết hạn mà chưa được dùng. Hãy bấm “Tạo mã mới” để lấy mã khác."); return; }
        left.textContent = mmss(rem); bar.style.width = (rem * 100 / (r.expires_in * 1000)) + "%";
        meter.className = "meter" + (rem < 60000 ? " bad" : rem < 180000 ? " warn" : "");
      };
      draw(); tick = setInterval(draw, 1000);
      poll = setInterval(async () => {                                                  // máy của con đã ghép xong chưa?
        if (!document.body.contains(box)) { stop(); return; }
        try { const c = (await OGK.api("GET", "/api/children")).find(x => x.id === S.kid.id);
          if (c && c.devices.length > known) { stop(); box.replaceChildren(E("p", { class: "msg ok", role: "status", style: "margin:0" }, "✅ Đã ghép đôi: " + c.devices[c.devices.length - 1].hostname + ". Mã đã được dùng.")); setTimeout(() => { if (S.page === "devices") show("devices"); }, 2500); } } catch (e) {}
      }, 4000);
    }
    box.append(create); return box;
  }

  async function devices() {
    await loadKid();
    const info = await OGK.api("GET", "/api/installer/info");
    const list = S.kid.devices.length ? S.kid.devices.map(d => card(E("div", { class: "dev-head" }, E("h3", { style: "margin:0" }, E("span", { class: "dot " + OGK.live(d.last_seen), "aria-hidden": "true" }), d.hostname),
      E("small", {}, "Thấy lần cuối " + OGK.ago(d.last_seen) + " · trạng thái: " + (d.state || "?"))),
      E("div", { class: "row", style: "margin-top:10px" }, E("button", { class: "btn soft sm", onclick: async () => {
        if (await OGK.confirm("Gỡ máy " + d.hostname + " khỏi quản lý?", "Máy sẽ ngừng được kiểm soát: DNS, tường lửa và giờ dùng máy trả về bình thường (ngay nếu máy đang trực tuyến, nếu không thì ở lần kết nối tới máy chủ kế tiếp). Muốn quản lý lại phải ghép đôi bằng mã mới.", "Gỡ máy", true)) {
          const r = await OGK.api("DELETE", "/api/devices/" + d.id); OGK.toast(r.agent_notified ? "Đã gỡ, máy đã được báo ngay." : "Đã gỡ, máy sẽ tự nhả khi kết nối lại."); show("devices"); } } }, "Gỡ máy này")))) : [card(E("p", { class: "empty" }, "Chưa có máy nào. Làm theo 3 bước ở trên để thêm máy của con."))];
    const step = (n, ...kids) => E("li", { style: "margin:0 0 12px" }, E("b", {}, n + ". "), ...kids);
    return E("div", {}, head("Thiết bị & Ghép đôi", "Mỗi máy của con được ghép đôi bằng một mã dùng một lần. Việc ghép đôi là bước ghi nhận sự đồng ý của phụ huynh."),
      card(E("h3", {}, "Thêm thiết bị (máy Windows của con)"),
        E("ol", { style: "padding-left:18px;margin:0" },
          step(1, "Tải bộ cài về máy của con: ", E("a", { class: "btn sm", href: "/api/installer/download", download: "OpenGuardKids-Setup.zip" }, "⬇ Tải bộ cài (.zip)"), " ",
            E("small", {}, info.exe_ready ? "Bản .exe (OGKSetup.exe), không cần cài Python." : "Repo chưa có bản .exe nên bộ cài này là bản script (CAI_DAT.bat, cần Python 3.11+; Python cài “chỉ cho tôi” cũng được). Muốn bản .exe: chạy scripts\\fetch_installer.bat (Windows) hoặc bash scripts/fetch_installer.sh.")),
          step(2, "Tạo mã ghép (dùng một lần, hiệu lực 10 phút):", pairingBox()),
          step(3, "Trên máy của con: giải nén zip → bấm đúp ", E("code", {}, info.exe_ready ? "OGKSetup.exe" : "CAI_DAT.bat"), " → nhập mã ở bước 2 → tích đồng ý → Cài đặt. Khoảng 1 phút sau biểu tượng OGK hiện ở khay hệ thống.")),
        E("small", {}, "Máy của con sẽ nối về: ", E("code", {}, info.server_url), info.pin ? " (có ghim chứng chỉ)" : "")),
      ...list,
      card(E("h3", {}, "Xóa dữ liệu"), E("p", { class: "sub", style: "margin:0 0 10px" }, "Xóa toàn bộ dữ liệu sử dụng của con trên máy chủ và trong bộ đệm của agent (giữ nguyên hồ sơ và luật). Dữ liệu cũng tự xóa sau 90 ngày."),
        E("button", { class: "btn bad", onclick: async () => { if (await OGK.confirm("Xóa toàn bộ dữ liệu của con?", "Không thể khôi phục.", "Xóa dữ liệu", true)) { const r = await OGK.api("DELETE", base + "/data"); OGK.toast("Đã xóa. Đã báo " + r.devices_notified + " máy xóa bộ đệm."); } } }, "Xóa toàn bộ dữ liệu của con tôi")),
      card(E("h3", {}, "Xóa hồ sơ của con"), E("p", { class: "sub", style: "margin:0 0 10px" }, "Xóa hẳn hồ sơ này cùng luật, báo cáo, tài khoản đăng nhập của con; các máy đã ghép được gỡ khỏi quản lý. Cần nhập lại mật khẩu."),
        E("button", { class: "btn bad", onclick: async () => { if (await OGK.deleteChild(S.kid)) location.href = "/"; } }, "Xóa hồ sơ này")));
  }

  // ================= NHẬT KÝ =================
  async function audit() {
    const items = (await OGK.api("GET", base + "/audit")).items;
    return E("div", {}, head("Nhật ký thay đổi", "Ai đã làm gì và khi nào. Con xem được phần tóm tắt, không thấy địa chỉ IP."),
      card(E("div", { class: "scroll" }, E("table", { class: "stack" }, E("tr", { class: "hd" }, ...["Thời điểm", "Ai", "IP", "Hành động", "Chi tiết"].map(h => E("th", {}, h))), items.map(a => E("tr", {}, E("td", { "data-label": "Thời điểm" }, OGK.when(a.ts)), E("td", { "data-label": "Ai" }, who(a.actor)), E("td", { "data-label": "IP" }, a.ip), E("td", { "data-label": "Hành động" }, a.action), E("td", { "data-label": "Chi tiết" }, a.summary)))))));
  }

  // ================= HỒ SƠ & ĐỘ TUỔI =================
  async function profile() {
    const items = (await OGK.api("GET", base + "/audit")).items, enr = items.filter(a => a.action === "device_enrolled").pop(), cur = S.policy.age_band || S.kid.age_band;
    const apply = async k => { const p = PRESET[k];
      if (!(await OGK.confirm("Áp dụng mức “" + p.name + "” (" + k.replace("-", "–") + " tuổi)?", "Hạn mức, nhóm trang web và ngân sách sẽ đặt theo mức này. Lịch tuần và các luật riêng của bạn được giữ nguyên.", "Áp dụng"))) return;
      const P = structuredClone(S.policy); P.age_band = k; P.daily_quota_min = { weekday: p.quota[0], weekend: p.quota[1] }; P.categories = { ...p.cats }; P.groups = Object.fromEntries(Object.entries(p.groups).map(([g, m]) => [g, { limit_min: m }]));
      try { await savePolicy(P, "Đã áp dụng mức " + p.name); show("profile"); } catch (e) { OGK.toast(e.message); } };
    return E("div", {}, head("Hồ sơ & Quy tắc theo độ tuổi", "Mức kiểm soát nên nới dần khi con lớn lên. Phần mềm là “giàn giáo tạm thời”, hướng tới việc con tự điều chỉnh."),
      E("div", { class: "ages" }, Object.entries(PRESET).map(([k, p]) => E("button", { class: "age", "aria-pressed": cur === k, onclick: () => apply(k) }, E("small", {}, k.replace("-", "–") + " tuổi"), E("h4", {}, p.name), E("ul", {}, p.items.map(i => E("li", {}, i)))))),
      E("div", { class: "consent" }, E("div", { class: "ico", "aria-hidden": "true" }, "✓"), E("div", {}, E("b", {}, "Đồng thuận đã ghi nhận"),
        E("div", { style: "font-size:.9rem" }, enr ? "Bạn đã ghép đôi máy của con vào " + OGK.when(enr.ts) + " (ghi nhận sự đồng ý của phụ huynh theo Nghị định 13/2023/NĐ-CP). " : "Chưa ghép đôi máy nào. ",
          "Hãy giải thích cho con biết phần mềm làm gì; con xem lại bất cứ lúc nào trong mục “Phần mềm này làm gì?” trên máy của con."))),
      await kidAccount(), security());
  }

  // Tài khoản đăng nhập của trẻ (vai trò child-view: chỉ xem phần của mình + gửi yêu cầu)
  async function kidAccount() {
    const cur = (await OGK.api("GET", base + "/account")).username;
    const out = E("div", {});
    const draw = (username) => {
      const u = E("input", { value: username || "", placeholder: "vd. be.an", autocapitalize: "none", "aria-label": "Tên đăng nhập của con", maxlength: 30 });
      const p = E("input", { type: "password", placeholder: "Mật khẩu (≥ 8 ký tự, có chữ và số)", autocomplete: "new-password", "aria-label": "Mật khẩu của con" });
      out.replaceChildren(
        E("p", { class: "sub", style: "margin:0 0 10px" }, username ? "Con đăng nhập bằng tên: " : "Tạo tài khoản để con tự xem giờ dùng máy, luật và gửi yêu cầu cho bố mẹ (chỉ xem, không sửa được gì).", username ? E("b", {}, username) : null),
        E("div", { class: "row" }, u, p),
        E("div", { class: "row", style: "margin-top:10px" },
          E("button", { class: "btn", onclick: async () => { try { const r = await OGK.api("PUT", base + "/account", { username: u.value.trim(), password: p.value }); OGK.toast("Đã lưu tài khoản của con."); draw(r.username); } catch (e) { OGK.toast(e.message); } } }, username ? "Đặt lại mật khẩu / đổi tên" : "Tạo tài khoản cho con"),
          username ? E("button", { class: "btn line", onclick: async () => { if (await OGK.confirm("Xóa tài khoản của con?", "Con sẽ không đăng nhập xem được nữa. Máy của con vẫn được quản lý bình thường.", "Xóa tài khoản", true)) { await OGK.api("DELETE", base + "/account"); draw(null); } } }, "Xóa tài khoản") : null),
        E("small", {}, "Cùng trang đăng nhập với phụ huynh (", E("code", {}, location.origin), ") – hệ thống tự nhận ra tài khoản của con."));
    };
    draw(cur);
    return card(E("h3", {}, "Tài khoản đăng nhập của con"), out);
  }

  // Xác thực 2 lớp (TOTP, RFC 6238) – điểm cộng F5
  function security() {
    const out = E("div", {});
    const draw = () => out.replaceChildren(...(OGK.me.totp_enabled
      ? [E("p", { class: "sub", style: "margin:0" }, "✓ Xác thực 2 lớp đang bật: khi đăng nhập cần thêm mã 6 số từ ứng dụng xác thực.")]
      : [E("p", { class: "sub", style: "margin:0 0 10px" }, "Thêm một lớp bảo vệ cho tài khoản phụ huynh: ngoài mật khẩu, cần mã 6 số đổi mỗi 30 giây."),
         E("button", { class: "btn soft", onclick: start }, "Bật xác thực 2 lớp")]));
    async function start() {
      try {
        const r = await OGK.api("POST", "/api/auth/totp/setup", {});
        const code = E("input", { inputmode: "numeric", maxlength: 6, placeholder: "Mã 6 số", "aria-label": "Mã 6 số từ ứng dụng xác thực", style: "max-width:180px" });
        out.replaceChildren(
          E("p", {}, "1) Mở Google Authenticator, Microsoft Authenticator hoặc Authy → Thêm tài khoản → Nhập khóa thiết lập."),
          E("p", {}, "Khóa bí mật: ", E("code", {}, r.secret), " (loại: theo thời gian)"),
          E("p", {}, "2) Nhập mã 6 số đang hiển thị trong ứng dụng để xác nhận:"),
          E("div", { class: "row" }, code, E("button", { class: "btn", onclick: async () => {
            try { await OGK.api("POST", "/api/auth/totp/enable", { code: code.value.trim() }); OGK.me.totp_enabled = true; OGK.toast("Đã bật xác thực 2 lớp."); draw(); }
            catch (e) { OGK.toast(e.message); } } }, "Xác nhận")));
      } catch (e) { OGK.toast(e.message); }
    }
    draw();
    return card(E("h3", {}, "Bảo mật tài khoản"), out);
  }

  const PAGES = { overview, apps, web, report, requests, remote, devices, audit, profile };
  await loadKid(); await Promise.all([loadPolicy(), loadReqs()]);
  show(location.hash.slice(1) || "overview");
})();
