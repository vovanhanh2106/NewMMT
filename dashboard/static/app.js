"use strict";
const SVG_TAGS = new Set(["svg", "circle", "path", "rect"]);
const OGK = {
  csrf: "", me: null,
  async api(method, path, body) {
    const opt = { method, headers: { "Content-Type": "application/json", "X-CSRF-Token": OGK.csrf }, credentials: "same-origin" };
    if (body !== undefined) opt.body = JSON.stringify(body);
    const r = await fetch(path, opt);
    let data = {}; try { data = await r.json(); } catch (e) { /* trống */ }
    if (r.status === 401 && !location.pathname.startsWith("/login")) { location.href = "/login"; throw new Error("401"); }
    if (!r.ok) { const d = data.detail; throw new Error(Array.isArray(d) ? d.map(x => x.msg || x).join("; ") : (d || r.statusText)); }
    return data;
  },
  el(tag, props, ...kids) {
    const e = SVG_TAGS.has(tag) ? document.createElementNS("http://www.w3.org/2000/svg", tag) : document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (v == null || (v === false && !k.startsWith("aria-"))) continue;
      if (k.startsWith("aria-")) e.setAttribute(k, String(v));          // aria-pressed="true"/"false" đúng chuẩn
      else if (k === "class") e.setAttribute("class", v);
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else if (k === "value") e.value = v;
      else if (k === "checked") e.checked = !!v;
      else if (k === "selected") e.selected = !!v;
      else e.setAttribute(k, v === true ? "" : v);
    }
    for (const k of kids.flat(Infinity)) { if (k == null || k === false) continue; e.append(k instanceof Node ? k : document.createTextNode(String(k))); }
    return e;                                    // chỉ dùng Text node => chống XSS
  },
  fmt(sec) { sec = Math.round(sec || 0); return sec >= 3600 ? Math.floor(sec / 3600) + " giờ " + Math.floor(sec % 3600 / 60) + " phút" : Math.floor(sec / 60) + " phút"; },
  when(ts) { return ts ? new Date(ts * 1000).toLocaleString("vi-VN") : "—"; },
  ago(ts) {
    if (!ts) return "chưa kết nối lần nào";
    const s = Math.max(0, Math.round(Date.now() / 1000 - ts));
    if (s < 90) return "vừa xong"; if (s < 3600) return Math.round(s / 60) + " phút trước";
    if (s < 86400) return Math.round(s / 3600) + " giờ trước"; return Math.round(s / 86400) + " ngày trước";
  },
  live(ts) { const s = Date.now() / 1000 - (ts || 0); return !ts ? "off" : s < 180 ? "live" : s < 86400 ? "late" : "off"; },

  toast(msg) {
    let t = document.getElementById("toast");
    if (!t) { t = OGK.el("div", { id: "toast", role: "status", "aria-live": "polite" }); document.body.append(t); }
    t.textContent = msg; t.classList.remove("hidden"); clearTimeout(OGK._tt); OGK._tt = setTimeout(() => t.classList.add("hidden"), 3400);
  },
  /** Hộp thoại: build(close) trả về các nút/nội dung. Esc hoặc bấm nền để đóng. */
  modal(build) {
    const prev = document.activeElement;
    const close = () => { ov.remove(); document.removeEventListener("keydown", esc); prev && prev.focus && prev.focus(); };
    const esc = e => e.key === "Escape" && close();
    const ov = OGK.el("div", { class: "ov", onclick: e => e.target === ov && close() }, OGK.el("div", { class: "modal", role: "dialog", "aria-modal": "true" }, build(close)));
    document.addEventListener("keydown", esc); document.body.append(ov);
    const first = ov.querySelector("textarea,input,select,button"); first && first.focus();
    return close;
  },
  confirm(title, text, okLabel = "Đồng ý", danger = false) {
    return new Promise(res => OGK.modal(close => [OGK.el("h3", {}, title), OGK.el("p", {}, text),
      OGK.el("div", { class: "acts" }, OGK.el("button", { class: "btn line", onclick: () => { close(); res(false); } }, "Hủy"),
        OGK.el("button", { class: "btn" + (danger ? " bad" : ""), onclick: () => { close(); res(true); } }, okLabel))]));
  },
  /** Hỏi lại mật khẩu phụ huynh cho thao tác nguy hiểm. Trả về chuỗi mật khẩu hoặc null nếu hủy. */
  askPassword(title, text, okLabel = "Xác nhận") {
    return new Promise(res => OGK.modal(close => {
      const pw = OGK.el("input", { type: "password", autocomplete: "current-password", "aria-label": "Mật khẩu phụ huynh", placeholder: "Mật khẩu của bạn" });
      const go = () => { close(); res(pw.value || null); };
      pw.addEventListener("keydown", e => e.key === "Enter" && go());
      return [OGK.el("h3", {}, title), OGK.el("p", {}, text), pw,
        OGK.el("div", { class: "acts" }, OGK.el("button", { class: "btn line", onclick: () => { close(); res(null); } }, "Hủy"), OGK.el("button", { class: "btn bad", onclick: go }, okLabel))];
    }));
  },
  async copy(text) {
    try { await navigator.clipboard.writeText(text); OGK.toast("Đã sao chép"); }
    catch (e) { const t = OGK.el("textarea", { style: "position:fixed;opacity:0" }, text); document.body.append(t); t.select(); try { document.execCommand("copy"); OGK.toast("Đã sao chép"); } catch (_) { OGK.toast("Hãy chép thủ công"); } t.remove(); }
  },
  /** Xóa hồ sơ trẻ (xác nhận 2 bước: hộp thoại cảnh báo + nhập lại mật khẩu). Trả về true nếu đã xóa. */
  async deleteChild(c) {
    if (!(await OGK.confirm("Xóa hồ sơ của " + c.name + "?", "Xóa vĩnh viễn hồ sơ, luật, báo cáo và tài khoản đăng nhập của con. Các máy đã ghép sẽ được gỡ khỏi quản lý và trả về trạng thái bình thường. Không thể khôi phục.", "Tiếp tục", true))) return false;
    const pw = await OGK.askPassword("Nhập lại mật khẩu để xác nhận", "Đây là thao tác không hoàn tác.", "Xóa hồ sơ"); if (!pw) return false;
    try { const r = await OGK.api("DELETE", "/api/children/" + c.id, { password: pw }); OGK.toast("Đã xóa hồ sơ. " + r.devices_released + " máy sẽ tự gỡ."); return true; }
    catch (e) { OGK.toast(e.message); return false; }
  },
  async init() {
    if (location.pathname.startsWith("/login")) return;
    const me = await OGK.api("GET", "/api/me"); OGK.csrf = me.csrf; OGK.me = me; OGK.role = me.role;
    const onKid = location.pathname.startsWith("/kid");
    // nhận diện tài khoản: trẻ chỉ được ở trang /kid, phụ huynh không vào /kid
    if (me.role === "child" && !onKid) { location.replace("/kid"); return new Promise(() => {}); }
    if (me.role !== "child" && onKid) { location.replace("/"); return new Promise(() => {}); }
    const chip = document.getElementById("role"); if (chip) { chip.textContent = { parent: "Phụ huynh", admin: "Quản trị viên", child: "Tài khoản của em" }[me.role] || ""; chip.className = "rolechip role-" + me.role; chip.hidden = false; }
    document.getElementById("who").textContent = me.display_name;
    const lo = document.getElementById("logout"); lo.classList.remove("hidden");
    lo.addEventListener("click", async () => { await OGK.api("POST", "/api/auth/logout"); location.href = "/login"; });
  }
};
