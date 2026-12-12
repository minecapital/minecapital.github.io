(function () {
  // Remember the chosen language for the root redirect
  try { localStorage.setItem("mc-lang", document.documentElement.lang); } catch (e) {}

  // Mobile sidebar
  var btn = document.querySelector(".menu-btn");
  var scrim = document.querySelector(".scrim");
  function toggle(open) {
    document.body.classList.toggle("nav-open", open);
    if (btn) btn.setAttribute("aria-expanded", open ? "true" : "false");
  }
  if (btn) btn.addEventListener("click", function () { toggle(!document.body.classList.contains("nav-open")); });
  if (scrim) scrim.addEventListener("click", function () { toggle(false); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") toggle(false); });

  // Deal of the month pop-up: shown once per visit (session), closes on ×, backdrop or Esc
  var modal = document.getElementById("dotm-modal");
  if (modal) {
    var key = "mb-dotm-seen";
    var seen = false;
    try { seen = sessionStorage.getItem(key) === "1"; } catch (e) {}
    var closeModal = function () { modal.hidden = true; document.body.classList.remove("modal-open"); };
    if (!seen) {
      setTimeout(function () {
        modal.hidden = false;
        document.body.classList.add("modal-open");
        var c = modal.querySelector(".dotm-close"); if (c) c.focus();
      }, 700);
      try { sessionStorage.setItem(key, "1"); } catch (e) {}
    }
    modal.addEventListener("click", function (e) {
      if (e.target === modal || e.target.closest(".dotm-close")) closeModal();
    });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !modal.hidden) closeModal(); });
  }

  // Deal tracker: sector + status filters (combined)
  var table = document.getElementById("deal-table");
  if (!table) return;
  var rows = Array.prototype.slice.call(table.tBodies[0].rows);
  var active = { group: "all", status: "all" };
  function apply() {
    rows.forEach(function (r) {
      r.hidden = (active.group !== "all" && r.getAttribute("data-group") !== active.group) ||
                 (active.status !== "all" && r.getAttribute("data-status") !== active.status);
    });
  }
  document.querySelectorAll(".filters").forEach(function (box) {
    var kind = box.getAttribute("data-kind") || "status";
    box.querySelectorAll("button").forEach(function (b) {
      b.addEventListener("click", function () {
        box.querySelectorAll("button").forEach(function (x) { x.classList.remove("on"); });
        b.classList.add("on");
        active[kind] = b.getAttribute("data-filter");
        apply();
      });
    });
  });

  // Deal tracker: sort by date
  var th = table.querySelector("th[data-sort]");
  var asc = false;
  if (th) th.addEventListener("click", function () {
    asc = !asc;
    rows.sort(function (a, b) {
      var x = a.cells[0].getAttribute("data-v"), y = b.cells[0].getAttribute("data-v");
      return asc ? (x > y ? 1 : -1) : (x < y ? 1 : -1);
    });
    rows.forEach(function (r) { table.tBodies[0].appendChild(r); });
  });
})();
