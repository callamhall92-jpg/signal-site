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
        td.appendChild(el("div", t.c + " · " + (t.p || t.r), "fine"));
        if (t.k) td.appendChild(el("div", "Check: " + t.k, "fine checks")); tr.appendChild(td);
        tr.appendChild(el("td", t.b)); tr.appendChild(el("td", t.v));
        tr.appendChild(el("td", t.d == null ? "" : t.d <= 0 ? "Today" : "In " + t.d + (t.d === 1 ? " day" : " days")));
        body.appendChild(tr);
      });
    };
    fetch("/tools/tenders.json").then(function (res) { return res.json(); }).then(function (rows) {
      all = rows.map(function (t) { t._s = [t.t, t.b, t.r, t.p, t.c, t.k].join(" ").toLowerCase(); return t; });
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

  // Bid pricing worksheet
  var pricing = document.getElementById("pricing");
  if (pricing) {
    var pr = document.getElementById("pricing-result");
    var num = function (id) { var v = parseFloat(String(document.getElementById("ws-" + id).value).replace(/[£,%\s,]/g, "")); return isFinite(v) && v > 0 ? v : 0; };
    var gbp = function (n) { return "£" + Math.round(n).toLocaleString("en-GB"); };
    var sum = function () {
      var labour = num("hours") * num("rate"), direct = labour + num("materials") + num("subs") + num("plant");
      pr.textContent = "";
      if (!direct) return;
      var overhead = direct * num("overhead") / 100, risk = direct * num("risk") / 100, cost = direct + overhead + risk;
      var profit = cost * num("profit") / 100, price = cost + profit;
      pr.appendChild(el("strong", "Tender price: " + gbp(price) + " before VAT"));
      var ul = el("ul");
      [["Labour", labour], ["Materials, subcontractors and site costs", direct - labour], ["Overheads", overhead], ["Risk allowance", risk], ["Profit", profit],
       ["With VAT at 20%", price * 1.2]].forEach(function (x) { ul.appendChild(el("li", x[0] + ": " + gbp(x[1]))); });
      pr.appendChild(ul);
      pr.appendChild(el("p", "Profit is " + (price ? (profit / price * 100).toFixed(1) : "0") + "% of the price. " +
        (num("profit") ? "" : "You have not added any profit yet. ") + (num("overhead") ? "" : "You have not added overheads: most firms need 10% to 20% to cover them.")));
    };
    pricing.addEventListener("input", sum);
  }

  // Tender list for other websites: build the code to copy
  var wf = document.getElementById("widget-form");
  if (wf) {
    var wt = document.getElementById("wg-trade"), wr = document.getElementById("wg-region"), code = document.getElementById("wg-code"),
        prev = document.getElementById("wg-preview"), msg = document.getElementById("wg-msg"), site = wf.dataset.site;
    var make = function () {
      var qs = [wt.value ? "trade=" + wt.value : "", wr.value ? "region=" + wr.value : ""].filter(Boolean).join("&");
      var path = "/widget/embed/" + (qs ? "?" + qs : "");
      code.value = '<iframe src="' + site + path.replace(/&/g, "&amp;") + '" title="Open public-sector tenders" loading="lazy" style="width:100%;max-width:520px;height:520px;border:1px solid #DDE1E7;border-radius:8px"></iframe>\n' +
        '<p style="font-size:13px">Tender list from <a href="' + site + '/">Noticehawk tender alerts</a></p>';
      prev.textContent = "";
      var f = document.createElement("iframe"); f.src = path; f.title = "Preview of the tender list"; f.className = "wg-frame"; prev.appendChild(f);
      msg.textContent = "";
    };
    wt.addEventListener("change", make); wr.addEventListener("change", make); make();
    document.getElementById("wg-copy").addEventListener("click", function () {
      code.select();
      (navigator.clipboard ? navigator.clipboard.writeText(code.value) : Promise.reject()).then(function () { msg.textContent = "Copied."; },
        function () { try { document.execCommand("copy"); msg.textContent = "Copied."; } catch (e) { msg.textContent = "Select the code and copy it."; } });
    });
  }
})();
