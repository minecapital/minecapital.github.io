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

  // Deal tracker: status filter
  var table = document.getElementById("deal-table");
  if (!table) return;
  var rows = Array.prototype.slice.call(table.tBodies[0].rows);
  document.querySelectorAll(".filters button").forEach(function (b) {
    b.addEventListener("click", function () {
      document.querySelectorAll(".filters button").forEach(function (x) { x.classList.remove("on"); });
      b.classList.add("on");
      var f = b.getAttribute("data-filter");
      rows.forEach(function (r) { r.hidden = f !== "all" && r.getAttribute("data-status") !== f; });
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
