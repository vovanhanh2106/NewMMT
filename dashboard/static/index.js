"use strict";
(async () => {
  await OGK.init();
  const E = OGK.el, box = document.getElementById("children");
  document.getElementById("greet").textContent = "Xin chào, " + OGK.me.display_name;
  async function load() {
    box.replaceChildren();
    const kids = await OGK.api("GET", "/api/children");
    const pending = kids.reduce((n, c) => n + c.pending_requests, 0);
    document.getElementById("greet-sub").textContent = !kids.length ? "Hãy thêm hồ sơ đầu tiên cho con ở bên dưới."
      : pending ? "Có " + pending + " yêu cầu của con đang chờ bạn trả lời." : "Không có yêu cầu nào đang chờ. Mọi thứ đang ổn.";
    for (const c of kids) {
      const devs = c.devices.filter(d => !d.revoked);
      const lis = devs.length ? devs.map(d => E("li", {}, E("span", { class: "dot " + OGK.live(d.last_seen), "aria-hidden": "true" }), d.hostname, " – ", OGK.ago(d.last_seen)))
                              : [E("li", {}, E("span", { class: "dot", "aria-hidden": "true" }), "Chưa ghép đôi máy nào")];
      box.append(E("article", { class: "card kid" },
        E("div", { class: "kid-head" }, E("div", { class: "av", "aria-hidden": "true" }, (c.name || "?").trim().charAt(0).toUpperCase()),
          E("div", {}, E("h3", {}, c.name), E("small", {}, c.age_band.replace("-", "–") + " tuổi"))),
        E("ul", {}, lis),
        E("div", { class: "kid-actions" }, E("a", { href: "/children/" + c.id, class: "btn" }, "Mở bảng điều khiển"),
          c.pending_requests ? E("span", { class: "chip warn" }, c.pending_requests + " yêu cầu chờ") : "",
          E("button", { class: "btn line sm", style: "margin-left:auto", onclick: () => OGK.deleteChild(c.id, c.name, load) }, "Xóa hồ sơ"))));
    }
  }
  document.getElementById("addchild").addEventListener("click", async () => {
    const m = document.getElementById("msg");
    try { await OGK.api("POST", "/api/children", { name: document.getElementById("cname").value, age_band: document.getElementById("cage").value }); m.textContent = ""; document.getElementById("cname").value = ""; load(); }
    catch (e) { m.textContent = e.message; }
  });
  load();
})();
