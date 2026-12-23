// Pay-per-bid writing: the order form, and the customer's order page.
(function () {
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
  function post(api, body) { return fetch(api, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }); }
  function nice(iso) { return new Date(iso + "T12:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }); }
  var FIELDS = { email: "your email address", business_name: "your business name", tender_title: "which tender it is",
    tender_url: "the link to the notice (it should start https://)", deadline: "the closing date (at least 3 days from today for a bid, tomorrow or later for a check)", too_long: "the text boxes (they hold too much: put long documents in files)" };

  // ----- the order form -----
  var form = document.getElementById("bid-form");
  if (form) {   // arriving from a tender's page: the tender is filled in already
    var q = new URLSearchParams(location.search), fill = function (id, v) { var f = document.getElementById(id); if (f && v && !f.value) f.value = v; };
    fill("b-title", (q.get("tender") || "").slice(0, 300));
    if (/^https:\/\//.test(q.get("notice") || "")) fill("b-url", q.get("notice").slice(0, 500));
    if (/^\d{4}-\d{2}-\d{2}$/.test(q.get("closes") || "")) fill("b-deadline", q.get("closes"));
  }
  if (form) {
    var msg = document.getElementById("bid-msg"), btn = form.querySelector("button"), api = form.dataset.api, pay = form.dataset.pay;
    var say = function (text, bad) { msg.textContent = text; msg.className = bad ? "msg bad" : "msg"; };
    var read = function (file) {
      return new Promise(function (ok, fail) {
        var r = new FileReader();
        r.onload = function () { ok(String(r.result).split(",")[1] || ""); };
        r.onerror = fail; r.readAsDataURL(file);
      });
    };
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var f = form.elements, files = Array.prototype.slice.call(f.files.files || []);
      if (!f.business_name.value.trim() || !f.email.value.trim() || !f.tender_title.value.trim() || !f.deadline.value) return say("Please fill in your business name, email, the tender and its closing date.", true);
      var check = form.dataset.kind === "check";
      if (check) { if (!files.length && !f.tender_url.value.trim()) return say("Please give the link to the tender notice, or upload the tender documents.", true); }
      else if (!files.length && f.questions.value.trim().length < 20) return say("Please upload the tender questions, or paste them into the box.", true);
      if (files.length > 8) return say("Please send no more than 8 files.", true);
      for (var i = 0; i < files.length; i++) {
        if (!/\.(pdf|docx|xlsx|txt)$/i.test(files[i].name)) return say(files[i].name + " is not a PDF, Word, Excel or text file.", true);
        if (files[i].size > 5 * 1024 * 1024) return say(files[i].name + " is larger than 5 MB.", true);
      }
      if (!f.agree.checked) return say("Please tick the box to agree to the terms.", true);
      btn.disabled = true; say("Sending your order.");
      var order = { email: f.email.value, business_name: f.business_name.value, tender_title: f.tender_title.value, tender_url: f.tender_url.value,
        deadline: f.deadline.value, questions: f.questions ? f.questions.value : "", evidence: f.evidence.value, notes: f.notes.value, website: f.website.value, interest: !pay,
        kind: check ? "check" : "bid" };
      var made;
      post(api, { action: "create", order: order }).then(function (res) { return res.json().then(function (j) { return { status: res.status, body: j }; }); }).then(function (r) {
        if (r.status === 422) throw new Error("Please check " + (FIELDS[r.body.field] || "the form") + ".");
        if (r.status === 503) throw new Error("We are getting a lot of orders. Please try again in an hour.");
        if (!r.body.ok || !r.body.order_id) throw new Error("Something went wrong on our side. Please try again, or email hello@noticehawk.co.uk.");
        made = r.body;
        return files.reduce(function (chain, file, n) {
          return chain.then(function () {
            say("Uploading file " + (n + 1) + " of " + files.length + ": " + file.name);
            return read(file).then(function (b64) { return post(api, { action: "file", order_id: made.order_id, token: made.token, name: file.name, b64: b64 }); })
              .then(function (res) { if (!res.ok) throw new Error(file.name + " could not be uploaded. Please try again, or email it to hello@noticehawk.co.uk."); });
          });
        }, Promise.resolve());
      }).then(function () {
        try { localStorage.setItem("nh_bid", made.token); } catch (e) { /* private browsing */ }
        if (made.plan) {
          return post(api, { action: "plan", token: made.token }).then(function (res) {
            if (!res.ok) throw new Error("We could not send your confirmation email. Please write to hello@noticehawk.co.uk.");
            form.hidden = true; say("Nearly done. This uses one of the written bids included in your plan, so there is nothing to pay. We have emailed you a link: click it to confirm the order.");
          });
        }
        if (pay) {
          say("Taking you to the payment page.");
          location.href = pay + (pay.indexOf("?") === -1 ? "?" : "&") + "client_reference_id=bid_" + made.order_id + "&prefilled_email=" + encodeURIComponent(order.email.trim());
        } else {
          form.hidden = true; say("Thank you. We have your tender and will email you as soon as payment opens. Nothing has been charged.");
        }
      }).catch(function (err) { btn.disabled = false; say(err.message || "Something went wrong. Please try again.", true); });
    });
  }

  // ----- the order page -----
  var box = document.getElementById("order");
  if (box) {
    var token = new URLSearchParams(location.search).get("t");
    if (!token) { try { token = localStorage.getItem("nh_bid"); } catch (e) { token = null; } }
    var show = function (nodes) { box.textContent = ""; nodes.forEach(function (n) { box.appendChild(n); }); };
    if (!token) { show([el("p", "", "Open this page from the link in your email.")]); return; }
    fetch(document.getElementById("main").dataset.api + "?t=" + encodeURIComponent(token)).then(function (res) { return res.json(); }).then(function (r) {
      if (!r.ok) { show([el("p", "", "We could not find that order. Open this page from the link in your email, or write to hello@noticehawk.co.uk.")]); return; }
      var o = r.order, isCheck = o.kind === "check", nodes = [el("p", "lede dark", o.tender_title + ", closing " + nice(o.deadline))];
      var STATUS = { interest: "We have your tender. We will email you as soon as payment opens. Nothing has been charged.",
        submitted: new URLSearchParams(location.search).get("left") === "0" ? "You have used the written bids included in your plan this month. You can still order this one from the bid writing page."
          : "We have your tender but no payment or confirmation yet. If you have just paid, this page will update in a minute.",
        paid: "Paid. We are reading your documents.", ready: isCheck ? "Paid. Your tender check is being written and will be ready within 1 working day of your payment." : "Paid. Your answers are being written and will be ready within 2 working days of your payment.",
        drafted: isCheck ? "Your tender check is written and is on its way to you by email." : "Your answers are written and are on their way to you by email.", refunded: "This order was refunded.", cancelled: "This order was cancelled." };
      if (o.status !== "delivered") {
        nodes.push(el("p", "result", STATUS[o.status] || "We are working on it."));
        if (o.files && o.files.length) { nodes.push(el("p", "fine", "Files received: " + o.files.join(", "))); }
        show(nodes); return;
      }
      if (o.gaps) { nodes.push(el("h2", "", isCheck ? "What we could not see" : "Before you submit")); var g = el("div", "result"); g.style.whiteSpace = "pre-wrap"; g.textContent = o.gaps; nodes.push(g); }
      nodes.push(el("h2", "", isCheck ? "Your check" : "Your answers"));
      var copy = el("button", "btn", isCheck ? "Copy the check" : "Copy all the answers"), word = el("button", "btn outline", "Download as a Word document"), bar = el("p"), note = el("span", "fine");
      copy.type = word.type = "button"; bar.appendChild(copy); bar.appendChild(document.createTextNode(" ")); bar.appendChild(word); bar.appendChild(document.createTextNode(" ")); bar.appendChild(note);
      var draft = el("div", "draft"); draft.textContent = o.draft;
      copy.addEventListener("click", function () { navigator.clipboard.writeText(o.draft).then(function () { note.textContent = "Copied."; }, function () { note.textContent = "Select the text and copy it."; }); });
      word.addEventListener("click", function () {
        var esc = function (s) { return s.replace(/[&<>]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]; }); };
        var page = "<html><head><meta charset=\"utf-8\"><title>" + esc(o.tender_title) + "</title></head><body style=\"font-family:Arial;font-size:11pt\"><h1>" + esc(o.tender_title) + "</h1>" +
          o.draft.split(/\n{2,}/).map(function (p) { return "<p>" + esc(p).replace(/\n/g, "<br>") + "</p>"; }).join("") + "</body></html>";
        var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["\ufeff", page], { type: "application/msword" }));
        a.download = isCheck ? "Tender check.doc" : "Tender answers.doc"; document.body.appendChild(a); a.click(); a.remove();
      });
      nodes.push(bar); nodes.push(draft);
      nodes.push(el("p", "fine", isCheck ? "Written by AI from the documents and details you sent. It is a view to help you decide, not advice: check the official notice before you act on it."
        : "Written by AI from the documents you sent. Read every answer before you submit, and check whether the buyer asks you to declare the use of AI."));
      if (isCheck) { var go = el("p"); var a2 = el("a", "btn outline", "Have the answers written for you"); a2.href = "/bid-writing/"; go.appendChild(a2); nodes.push(go); }
      show(nodes);
    }).catch(function () { show([el("p", "", "This page could not load. Please try again in a moment.")]); });
  }
})();
