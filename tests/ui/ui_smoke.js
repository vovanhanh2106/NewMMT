const { JSDOM } = require("jsdom");
const base = process.env.BASE, cookieJar = {};
async function login(user, pw) {
  const r = await fetch(base + "/api/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: user, password: pw }) });
  const sc = r.headers.getSetCookie().map(c => c.split(";")[0]).join("; "); return { cookie: sc, body: await r.json(), status: r.status };
}
async function openPage(path, cookie, waitMs = 1500) {
  const errors = [];
  const html = await (await fetch(base + path, { headers: { cookie } })).text();
  const dom = new JSDOM(html, { url: base + path, runScripts: "dangerously", resources: "usable", pretendToBeVisual: true,
    beforeParse(w) {
      w.fetch = (u, o = {}) => fetch(new URL(u, base + path), { ...o, headers: { ...(o.headers || {}), cookie } });
      w.structuredClone = w.structuredClone || (v => JSON.parse(JSON.stringify(v)));      // jsdom chưa có; trình duyệt thật có
      w.matchMedia = w.matchMedia || (() => ({ matches: false, addEventListener() {}, addListener() {} }));
      w.addEventListener("error", e => errors.push("JS error: " + e.message));
      w.console.error = (...a) => errors.push("console.error: " + a.join(" "));
      w.HTMLElement.prototype.scrollIntoView = () => {}; w.location.replace = u => errors.push("REDIRECT->" + u);
    } });
  await new Promise(r => setTimeout(r, waitMs));
  return { dom, errors, text: dom.window.document.body.textContent.replace(/\s+/g, " ") };
}
(async () => {
  const kid = await login("be.an", "BeAn2026Demo"); console.log("kid login:", kid.status, kid.body.role);
  let p = await openPage("/kid", kid.cookie);
  console.log("KID PAGE errors:", p.errors); console.log("role chip:", p.dom.window.document.getElementById("role").textContent);
  for (const k of ["Chào Bé An", "Hôm nay em đã dùng máy", "Giờ em được dùng máy", "Các loại trang web", "Xin bố mẹ", "không", "Ai đã đổi luật"]) console.log(" has", JSON.stringify(k), p.text.includes(k));
  p = await openPage("/", kid.cookie, 800); console.log("kid on '/': ", p.errors.filter(e => e.startsWith("REDIRECT")));

  const par = await login("phuhuynh@demo.vn", "MatKhauDemo2026"); console.log("parent login:", par.status, par.body.role || "(parent)");
  p = await openPage("/", par.cookie); console.log("PARENT INDEX errors:", p.errors);
  console.log(" has link box:", p.text.includes("Mở bảng điều khiển trên điện thoại"), "| xoa ho so:", p.text.includes("Xóa hồ sơ"), "| them tb:", p.text.includes("Thêm thiết bị"), "| url:", p.dom.window.document.getElementById("myurl").textContent, "| role:", p.dom.window.document.getElementById("role").textContent);
  const kids = await (await fetch(base + "/api/children", { headers: { cookie: par.cookie } })).json(); const cid = kids[0].id;
  p = await openPage("/children/" + cid, par.cookie, 1500); console.log("CHILD PAGE errors:", p.errors);
  p.dom.window.location.hash = "#devices"; await new Promise(r => setTimeout(r, 1200));
  const t = p.dom.window.document.body.textContent.replace(/\s+/g, " ");
  console.log(" devices page:", ["Thêm thiết bị", "Tải bộ cài", "Tạo mã", "Xóa hồ sơ của con", "Xóa toàn bộ dữ liệu"].map(k => k + "=" + t.includes(k)).join(", "));
  // --- bộ đếm mã ghép: tạo mã -> có đếm ngược -> (giả lập quá 10 phút) -> báo hết hạn + mời tạo mã mới
  const doc = p.dom.window.document, btn = () => [...doc.querySelectorAll("button")].find(b => b.textContent.trim() === "Tạo mã" || b.textContent.trim() === "Tạo mã mới");
  btn().click(); await new Promise(r => setTimeout(r, 1500));
  let tt = doc.body.textContent.replace(/\s+/g, " ");
  const m = tt.match(/Còn hiệu lực: (\d\d:\d\d)/); console.log(" countdown shown:", m ? m[1] : "NO", "| code:", (doc.querySelector(".code") || {}).textContent);
  const real = p.dom.window.Date.now; p.dom.window.Date.now = () => real() + 11 * 60 * 1000; await new Promise(r => setTimeout(r, 1600));
  tt = doc.body.textContent.replace(/\s+/g, " ");
  console.log(" expired msg:", tt.includes("đã hết hạn mà chưa được dùng"), "| new-code button:", !!btn() && btn().textContent.trim(), "| asks new code:", tt.includes("Tạo mã mới"));
  p.dom.window.Date.now = real;
  // --- mã mới -> máy của con ghép xong -> hộp mã tự báo thành công
  btn().click(); await new Promise(r => setTimeout(r, 1300));
  const code2 = (doc.querySelector(".code") || {}).textContent;
  const en = await fetch(base + "/api/enroll", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ code: code2, fingerprint: "u".repeat(32), hostname: "PC-UI-TEST" }) });
  await new Promise(r => setTimeout(r, 5000));
  console.log(" enroll status:", en.status, "| paired msg:", doc.body.textContent.includes("Đã ghép đôi: PC-UI-TEST"));
  // --- Lọc web: danh sách theo nhóm (xem / chuyển nhóm / thêm tên miền)
  p.dom.window.location.hash = "#web"; await new Promise(r => setTimeout(r, 1500));
  const wd = p.dom.window.document, wt = () => wd.body.textContent.replace(/\s+/g, " ");
  console.log(" web page has group list:", wt().includes("Danh sách trang theo nhóm"), "| shows facebook.com in default group:", wt().includes("facebook.com"));
  const mv = [...wd.querySelectorAll("select")].find(s => (s.getAttribute("aria-label") || "").startsWith("Chuyển facebook.com"));
  mv.value = "education"; mv.dispatchEvent(new p.dom.window.Event("change")); await new Promise(r => setTimeout(r, 300));
  console.log(" moved facebook.com -> still listed in social tab:", [...wd.querySelectorAll(".item .t")].some(e => e.textContent === "facebook.com"), "| info mentions edits:", wt().includes("bạn đã chỉnh 1"));
  const addIn = [...wd.querySelectorAll("input")].find(i => i.getAttribute("aria-label") === "Tên miền cần thêm vào nhóm"); addIn.value = "zing.vn";
  [...wd.querySelectorAll("button")].find(b => b.textContent === "Thêm vào nhóm").click(); await new Promise(r => setTimeout(r, 300));
  console.log(" added zing.vn:", [...wd.querySelectorAll(".item .t")].some(e => e.textContent === "zing.vn"), "| info mentions 2 edits:", wt().includes("bạn đã chỉnh 2"));
  p.dom.window.location.hash = "#devices"; await new Promise(r => setTimeout(r, 800));
  const nav = [...p.dom.window.document.querySelectorAll("nav a, nav button, [role=tab]")].map(e => e.textContent.trim()); console.log(" nav:", nav.join(" | "));
  const hasProf = nav.find(x => x.includes("Hồ sơ")); console.log(" profile nav:", hasProf);
  for (const el of [...p.dom.window.document.querySelectorAll("nav a, nav button, [role=tab]")]) if (el.textContent.includes("Hồ sơ")) el.click();
  await new Promise(r => setTimeout(r, 1200));
  const t2 = p.dom.window.document.body.textContent.replace(/\s+/g, " "); console.log(" profile page:", ["Tài khoản đăng nhập của con", "Bảo mật tài khoản", "be.an"].map(k => k + "=" + t2.includes(k)).join(", ")); console.log(" errors after:", p.errors);
  const bad = await login("be.an", "sai"); console.log("bad kid login:", bad.status);
})().catch(e => { console.error("FAIL", e); process.exit(1); });
