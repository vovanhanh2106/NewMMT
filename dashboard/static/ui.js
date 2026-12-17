"use strict";
// Chọn giao diện: "Tự động" (điện thoại khi màn hình hẹp / cảm ứng), hoặc ép "Điện thoại" / "Máy tính". Lưu lựa chọn trên trình duyệt này.
// Tệp này nạp ĐỒNG BỘ ở <head> để gắn data-ui trước khi trang vẽ (không bị nháy giao diện). CSP không cho script nội tuyến nên phải là tệp riêng.
(function () {
  var KEY = "ogkUi", root = document.documentElement;
  var mq = window.matchMedia ? window.matchMedia("(max-width: 820px), (hover: none) and (pointer: coarse) and (max-width: 1024px)") : null;
  function pref() { try { var v = localStorage.getItem(KEY); return v === "mobile" || v === "desktop" ? v : "auto"; } catch (e) { return "auto"; } }
  function mode() { var p = pref(); return p !== "auto" ? p : (mq && mq.matches ? "mobile" : "desktop"); }
  function apply() {
    var m = mode(), old = root.getAttribute("data-ui");
    root.setAttribute("data-ui", m); root.setAttribute("data-uipref", pref());
    if (old && old !== m) { try { window.dispatchEvent(new CustomEvent("ogk-ui", { detail: m })); } catch (e) { /* trình duyệt rất cũ */ } }
    var b = document.getElementById("uiswitch");
    if (b) { var p = pref(); b.textContent = m === "mobile" ? "📱" : "🖥"; b.title = "Giao diện: " + (p === "auto" ? "tự động" : p === "mobile" ? "điện thoại" : "máy tính") + " (bấm để đổi)"; b.setAttribute("aria-label", b.title); }
  }
  window.OGKUI = {
    pref: pref, mode: mode,
    set: function (p) { try { if (p === "auto") localStorage.removeItem(KEY); else localStorage.setItem(KEY, p); } catch (e) { /* chế độ riêng tư */ } apply(); },
    cycle: function () { var o = ["auto", "mobile", "desktop"]; this.set(o[(o.indexOf(pref()) + 1) % 3]); if (window.OGK && OGK.toast) OGK.toast("Giao diện: " + ({ auto: "tự động theo màn hình", mobile: "điện thoại", desktop: "máy tính" })[pref()]); },
    refresh: apply
  };
  if (mq) { if (mq.addEventListener) mq.addEventListener("change", apply); else if (mq.addListener) mq.addListener(apply); }
  apply();
  document.addEventListener("DOMContentLoaded", function () {
    var b = document.getElementById("uiswitch"); if (b) b.addEventListener("click", function () { window.OGKUI.cycle(); });
    apply();
  });
})();
