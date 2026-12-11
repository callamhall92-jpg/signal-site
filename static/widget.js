// The embedded tender list: reads ?trade= and ?region= and lists matching open tenders, soonest closing first.
(function () {
  function slug(s) { return String(s || "").toLowerCase().replace(/&/g, "and").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); }
  var q = new URLSearchParams(location.search), trade = q.get("trade") || "", region = q.get("region") || "";
  var list = document.getElementById("l"), head = document.getElementById("h");
  fetch("/tools/tenders.json").then(function (r) { return r.json(); }).then(function (rows) {
    var hits = rows.filter(function (t) { return (!trade || slug(t.c) === trade) && (!region || slug(t.r) === region) && t.d != null && t.d >= 1; });
    hits.sort(function (a, b) { return a.d - b.d; });
    var name = hits.length && trade ? hits[0].c : "", place = hits.length && region ? hits[0].r : "";
    head.textContent = "Open " + (name ? name.toLowerCase() + " " : "") + "tenders" + (place ? " in " + place : "") + " (" + hits.length + ")";
    if (!hits.length) { var none = document.createElement("li"); none.textContent = "No open tenders match today. New ones are added every morning."; list.appendChild(none); return; }
    hits.slice(0, 8).forEach(function (t) {
      var li = document.createElement("li"), a = document.createElement("a"), s = document.createElement("small");
      a.textContent = t.t; a.href = t.u; a.target = "_blank"; a.rel = "noopener";
      s.textContent = [t.b, t.v, "closes in " + t.d + (t.d === 1 ? " day" : " days")].filter(Boolean).join(" \u00b7 ");
      li.appendChild(a); li.appendChild(s); list.appendChild(li);
    });
  }).catch(function () { head.textContent = "Open tenders"; });
})();
