"use strict";
(async () => {
  await OGK.init();
  const E = OGK.el, box = document.getElementById("children");
  document.getElementById("greet").textContent = "Xin chào, " + OGK.me.display_name;
  document.getElementById("myurl").textContent = location.origin;
  document.getElementById("copyurl").addEventListener("click", () => OGK.copy(location.origin));
  async function load() {
    box.replaceChildren();
    const kids = await OGK.api("GET", "/api/children");
    const pending = kids.reduce((n, c) => n + c.pending_requests, 0);
    document.getElementById("greet-sub").textContent = !kids.length ? "Hãy thêm hồ sơ đầu tiên cho con ở bên dưới."
      : pending ? "Có " + pending + " yêu cầu của con đang chờ bạn trả lời." : "Không có yêu cầu nào đang chờ. Mọi thứ đang ổn.";
    for (const c of kids) {
      const devs = c.devices.filter(d => !d.revoked);
      const lis = devs.length ? devs.map(d => E("li", {}, E("span", { class: "dot " + OGK.live(d.last_seen), "aria-hidden": "true" }), d.hostname, " – ", OGK.ago(d.last_seen), " ",
          E("button", { class: "btn line sm", "aria-label": "Gỡ máy " + d.hostname, onclick: async () => {
            if (!(await OGK.confirm("Gỡ máy " + d.hostname + "?", "Máy sẽ được gỡ khỏi quản lý và trả về bình thường (khi kết nối được tới máy chủ).", "Gỡ máy", true))) return;
            try { await OGK.api("DELETE", "/api/devices/" + d.id); OGK.toast("Đã gỡ " + d.hostname); load(); } catch (e) { OGK.toast(e.message); } } }, "Gỡ")))
                              : [E("li", {}, E("span", { class: "dot", "aria-hidden": "true" }), "Chưa ghép đôi máy nào")];
      box.append(E("article", { class: "card kid" },
        E("div", { class: "kid-head" }, E("div", { class: "av", "aria-hidden": "true" }, (c.name || "?").trim().charAt(0).toUpperCase()),
          E("div", {}, E("h3", {}, c.name), E("small", {}, c.age_band.replace("-", "–") + " tuổi"))),
        E("ul", {}, lis),
        E("div", { class: "kid-actions" }, E("a", { href: "/children/" + c.id, class: "btn" }, "Mở bảng điều khiển"),
          E("a", { href: "/children/" + c.id + "#devices", class: "btn soft" }, "+ Thêm thiết bị"),
          E("button", { class: "btn line bad-text", onclick: async () => { if (await OGK.deleteChild(c)) load(); } }, "Xóa hồ sơ"),
          c.pending_requests ? E("span", { class: "chip warn" }, c.pending_requests + " yêu cầu chờ") : "")));
    }
  }
  document.getElementById("addchild").addEventListener("click", async () => {
    const m = document.getElementById("msg");
    try { await OGK.api("POST", "/api/children", { name: document.getElementById("cname").value, age_band: document.getElementById("cage").value }); m.textContent = ""; document.getElementById("cname").value = ""; load(); }
    catch (e) { m.textContent = e.message; }
  });
  load();
})();
