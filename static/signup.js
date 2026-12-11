// Sends the sign-up form without leaving the page and shows the result underneath.
(function () {
  var form = document.getElementById("signup");
  if (!form) return;
  var msg = document.getElementById("signup-msg");
  var button = form.querySelector("button");
  var labels = { email: "a valid email address", region: "your region", work: "your main type of work" };
  function firstFrom() { try { return JSON.parse(sessionStorage.getItem("nh_from") || "{}"); } catch (e) { return {}; } }
  function say(text, ok) { msg.textContent = text; msg.className = "msg " + (ok ? "good" : "bad"); }
  // How many new tenders a week to expect, from the last four weeks, so nobody signs up expecting more than comes.
  var rates = {};
  try { rates = JSON.parse(form.dataset.rates || "{}"); } catch (e) { rates = {}; }
  var hint = document.getElementById("s-rate");
  function showRate() {
    var f = form.elements, key = f.region.value + "|" + f.work.value;
    if (!hint || !f.region.value || !f.work.value || !Object.keys(rates).length) { if (hint) hint.textContent = ""; return; }
    var n = rates[key] || 0;
    if (n >= 3) hint.textContent = "About " + Math.round(n) + " new tenders a week match this in " + f.region.value + ". The free plan sends the best 10 every Monday; paid plans send them all, scored.";
    else if (n >= 1) hint.textContent = "About " + (Math.round(n * 2) / 2) + " new tenders a week match this in " + f.region.value + ". When there are fewer than three, the free plan adds the best from neighbouring regions, marked as nearby.";
    else hint.textContent = (n > 0 ? "This type of work comes up rarely in " + f.region.value + " (about " + Math.max(1, Math.round(n * 4)) + " in the last four weeks)."
                                     : "None of this type of work came up in " + f.region.value + " in the last four weeks.") + " We add the best from neighbouring regions to make up three where we can, or you could choose a broader type of work, such as repairs and maintenance.";
  }
  // On a tender list page the form starts with that page's region and type of work chosen.
  if (form.dataset.region) form.elements.region.value = form.dataset.region;
  if (form.dataset.work) form.elements.work.value = form.dataset.work;
  showRate();
  form.elements.region.addEventListener("change", showRate);
  form.elements.work.addEventListener("change", showRate);
  // A firm that types its company name or number gets its region and type of work suggested from the public
  // contracts it has won. Only empty choices are filled, and they can be changed.
  var company = form.elements.company;
  if (company) company.addEventListener("change", function () {
    var f = form.elements, q = company.value.trim();
    if (q.length < 4 || (f.region.value && f.work.value)) return;
    fetch(form.action.replace("lead-form", "company-hint"), {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ q: q })
    }).then(function (res) { return res.json(); }).then(function (h) {
      if (!h || (!h.region && !h.work)) return;
      var set = false;
      if (h.region && !f.region.value) { f.region.value = h.region; set = set || f.region.value === h.region; }
      if (h.work && !f.work.value) { f.work.value = h.work; set = set || f.work.value === h.work; }
      if (!set) return;
      showRate();
      var note = document.getElementById("s-company-note");
      if (note) note.textContent = "We've set your region and type of work from " + (h.name || "your company") + "'s public contracts. Change them if they're not right.";
    }).catch(function () {});
  });
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var f = form.elements;
    if (!f.email.value.trim() || !f.region.value || !f.work.value) {
      say("Please enter your email and choose a region and type of work.", false);
      return;
    }
    button.disabled = true;
    say("Sending…", true);
    fetch(form.action, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: f.email.value, company: f.company.value, region: f.region.value, work: f.work.value,
        partner_opt_in: f.partner_opt_in.checked, product_updates: f.product_updates.checked, website: f.website.value, page: location.pathname,
        referrer: firstFrom().ref, utm: firstFrom().utm, heard_from: f.heard_from ? f.heard_from.value : ""
      })
    }).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (body) { return { status: res.status, body: body }; });
    }).then(function (r) {
      if (r.status === 200) {
        form.reset();
        if (window.nhStep) window.nhStep("form_sent");
        say("Check your inbox. We have sent a link to confirm your email address.", true);
      } else if (r.status === 422) {
        say("Please enter " + (labels[r.body.field] || "the missing details") + ".", false);
      } else {
        say("Sorry, that did not go through. Please try again in a few minutes.", false);
      }
    }).catch(function () {
      say("Sorry, that did not go through. Check your connection and try again.", false);
    }).then(function () { button.disabled = false; });
  });
})();

// The one-field form above a tender list. The page fixes the region and type of work, so only the email is asked for.
// It sends no marketing consent: the visitor has not been shown the choice, so both stay off.
(function () {
  var form = document.getElementById("quick-signup");
  if (!form) return;
  var msg = document.getElementById("quick-msg");
  var button = form.querySelector("button");
  function firstFrom() { try { return JSON.parse(sessionStorage.getItem("nh_from") || "{}"); } catch (e) { return {}; } }
  function say(text, ok) { msg.textContent = text; msg.className = "msg " + (ok ? "good" : "bad"); }
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var f = form.elements;
    if (!f.email.value.trim()) { say("Please enter your email address.", false); return; }
    button.disabled = true;
    say("Sending…", true);
    fetch(form.action, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: f.email.value, company: "", region: form.dataset.region, work: form.dataset.work,
        partner_opt_in: false, product_updates: false, website: f.website.value, page: location.pathname,
        referrer: firstFrom().ref, utm: firstFrom().utm, heard_from: ""
      })
    }).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (body) { return { status: res.status, body: body }; });
    }).then(function (r) {
      if (r.status === 200) { form.reset(); if (window.nhStep) window.nhStep("form_sent"); say("Check your inbox. We have sent a link to confirm your email address.", true); }
      else if (r.status === 422) say("Please enter a valid email address.", false);
      else say("Sorry, that did not go through. Please try again in a few minutes.", false);
    }).catch(function () {
      say("Sorry, that did not go through. Check your connection and try again.", false);
    }).then(function () { button.disabled = false; });
  });
})();
