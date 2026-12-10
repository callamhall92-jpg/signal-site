// Free tools: tender search, bid or no bid, tender readiness check, and the homepage finder. Nothing is sent anywhere.
(function () {
  function el(tag, text, cls) { var e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; }

  // Homepage finder
  var finder = document.getElementById("finder");
  if (finder) {
    var pairs = JSON.parse(finder.dataset.pairs || "{}"), w = document.getElementById("f-work"), r = document.getElementById("f-region"), out = document.getElementById("f-out");
    var show = function () {
      if (!w.value || !r.value) { out.textContent = "Pick both to see how many tenders are open today."; return; }
      var hit = pairs[w.value + "|" + r.value];
      out.textContent = "";
      var label = w.options[w.selectedIndex].text.toLowerCase(), where = r.value;
      if (!hit) { out.appendChild(el("span", "None open today for " + label + " in " + where + ". New ones arrive most weeks: ")); var a0 = el("a", "get them by email, free"); a0.href = "#start"; out.appendChild(a0); out.appendChild(el("span", ".")); return; }
      out.appendChild(el("b", hit[0] + (hit[0] === 1 ? " tender" : " tenders") + " open today. "));
      var a = el("a", "See " + (hit[0] === 1 ? "it" : "them")); a.href = hit[1]; out.appendChild(a);
    };
    w.addEventListener("change", show); r.addEventListener("change", show);
  }

  // Tender search
  var q = document.getElementById("ts-q");
  if (q) {
    var body = document.getElementById("ts-rows"), count = document.getElementById("ts-count"), sort = document.getElementById("ts-sort"), all = [];
    var draw = function () {
      var words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
      var hits = all.filter(function (t) { return words.every(function (x) { return t._s.indexOf(x) !== -1; }); });
      if (sort.value === "d") hits.sort(function (a, b) { return (a.d == null ? 9999 : a.d) - (b.d == null ? 9999 : b.d); });
      count.textContent = hits.length + (hits.length === 1 ? " tender" : " tenders") + (words.length ? " matching" : " open") + (hits.length > 100 ? ", showing the first 100" : "");
      body.textContent = "";
      hits.slice(0, 100).forEach(function (t) {
        var tr = el("tr"), td = el("td"), a = el("a", t.t); a.href = t.u; a.rel = "noopener"; td.appendChild(a);
        td.appendChild(el("div", t.c + " · " + (t.p || t.r), "fine")); tr.appendChild(td);
        tr.appendChild(el("td", t.b)); tr.appendChild(el("td", t.v));
        tr.appendChild(el("td", t.d == null ? "" : t.d <= 0 ? "Today" : "In " + t.d + (t.d === 1 ? " day" : " days")));
        body.appendChild(tr);
      });
    };
    fetch("/tools/tenders.json").then(function (res) { return res.json(); }).then(function (rows) {
      all = rows.map(function (t) { t._s = [t.t, t.b, t.r, t.p, t.c].join(" ").toLowerCase(); return t; });
      var first = new URLSearchParams(location.search).get("q"); if (first) q.value = first;
      draw();
    }).catch(function () { count.textContent = "The search could not load. Please try again in a moment."; });
    q.addEventListener("input", draw); sort.addEventListener("change", draw);
  }

  // Bid or no bid
  var bid = document.getElementById("bidcalc");
  if (bid) {
    var res = document.getElementById("bid-result");
    bid.addEventListener("change", function () {
      var sets = bid.querySelectorAll("fieldset"), got = 0, max = 0, done = 0, missing = [];
      sets.forEach(function (f) {
        var wgt = Number(f.dataset.w), c = f.querySelector("input:checked"); max += wgt;
        if (c) { done++; if (c.value === "1") got += wgt; else if (wgt >= 3) missing.push(f.querySelector("legend").textContent.replace(/^\d+\.\s*/, "")); }
      });
      if (done < sets.length) { res.hidden = true; return; }
      var pct = Math.round(100 * got / max), head, text;
      if (missing.length) { head = "Probably leave it"; text = "You answered no to a question buyers usually mark pass or fail: " + missing.join(" ") + " Fix that first, or look for a tender that fits better."; }
      else if (pct >= 75) { head = "Bid"; text = "This looks like a good fit. Start with the pass or fail questions, then put your time into the quality answers."; }
      else if (pct >= 50) { head = "Think twice"; text = "It could be worth it, but the no answers will cost marks. Bid only if you can close those gaps before the deadline."; }
      else { head = "Leave it"; text = "The fit is weak. Your time is better spent on a tender closer to your recent work."; }
      res.hidden = false; res.textContent = "";
      res.appendChild(el("strong", head + " (" + pct + " out of 100)")); res.appendChild(el("p", text));
    });
  }

  // Readiness check
  var ready = document.getElementById("ready");
  if (ready) {
    var rr = document.getElementById("ready-result");
    var tally = function () {
      var boxes = ready.querySelectorAll("input"), have = ready.querySelectorAll("input:checked").length, left = [];
      boxes.forEach(function (bx) { if (!bx.checked) left.push(bx.parentNode.textContent.trim()); });
      rr.textContent = "";
      rr.appendChild(el("strong", have + " of " + boxes.length + " in place"));
      rr.appendChild(el("p", have === boxes.length ? "You have what most public buyers ask for. Keep the certificates in date and in one folder."
        : have >= boxes.length - 4 ? "Nearly there. Still to get:" : "A few things to put in place before you bid. Still to get:"));
      if (left.length) { var ul = el("ul"); left.forEach(function (t) { ul.appendChild(el("li", t)); }); rr.appendChild(ul); }
    };
    ready.addEventListener("change", tally); tally();
  }
})();
