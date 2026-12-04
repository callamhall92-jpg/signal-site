// Remembers, for this visit only, where the visitor first arrived from, so a sign-up can say which channel brought it.
(function () {
  try {
    var q = new URLSearchParams(location.search), ref = "", team = false;
    // Our own devices: ?team=on stops this device being counted in visits and clicks, ?team=off counts it again.
    try {
      if (q.get("team") === "on") localStorage.setItem("nh_team", "1");
      if (q.get("team") === "off") localStorage.removeItem("nh_team");
      team = localStorage.getItem("nh_team") === "1";
      if (q.get("team") === "on" || q.get("team") === "off") {
        var n = document.createElement("div");
        n.textContent = team ? "This device is no longer counted in visits or clicks." : "This device is counted again.";
        n.setAttribute("role", "status");
        n.style.cssText = "position:fixed;left:12px;right:12px;bottom:12px;z-index:99;padding:12px 16px;background:#14213d;color:#fff;border-radius:8px;text-align:center";
        document.body.appendChild(n);
      }
    } catch (e) {}
    var HIT = "https://wboavagwignktkodqvwa.supabase.co/functions/v1/hit";
    if (!sessionStorage.getItem("nh_from")) {
      try { var h = new URL(document.referrer).hostname; if (h && h.replace(/^www\./, "") !== location.hostname.replace(/^www\./, "")) ref = h; } catch (e) {}
      var utm = [q.get("utm_source"), q.get("utm_medium"), q.get("utm_campaign")].filter(Boolean).join(" / ");
      sessionStorage.setItem("nh_from", JSON.stringify({ ref: ref, utm: utm }));
      // The channel this visit came through, for counting how far visitors get: the tag on the link if there is one,
      // otherwise search, an AI assistant, another website, or straight here.
      var src = (q.get("utm_source") || "").toLowerCase(), med = (q.get("utm_medium") || "").toLowerCase();
      if (!src) {
        src = !ref ? "direct" : /google|bing|duckduckgo|yahoo|ecosia|brave|yandex/.test(ref) ? "search"
          : /chatgpt|openai|perplexity|claude|copilot|gemini/.test(ref) ? "ai" : "referral";
        med = "";
      }
      sessionStorage.setItem("nh_src", JSON.stringify({ s: src, m: med, p: location.pathname }));
      // Count the arrival against the post or email that brought it: the tag, this page and the day, nothing about the visitor.
      if (q.get("utm_source") && !team && navigator.sendBeacon) {
        navigator.sendBeacon(HIT, JSON.stringify({ s: q.get("utm_source"), m: q.get("utm_medium") || "", c: q.get("utm_campaign") || "", p: location.pathname }));
      }
    }
    // How far this visit gets, each step counted once: arrived, looked around, started the sign-up form, sent it.
    // Only the step, the channel, the first page and the day are sent. Nothing about the visitor.
    function step(name) {
      try {
        if (team || !navigator.sendBeacon || sessionStorage.getItem("nh_step_" + name)) return;
        var from = JSON.parse(sessionStorage.getItem("nh_src") || "null");
        if (!from || !/^[a-z0-9_-]{1,40}$/.test(from.s) || !/^[a-z0-9_-]{0,40}$/.test(from.m)) return;
        sessionStorage.setItem("nh_step_" + name, "1");
        navigator.sendBeacon(HIT, JSON.stringify({ e: name, s: from.s, m: from.m, p: from.p }));
      } catch (e) {}
    }
    window.nhStep = step;
    step("arrived");
    // "Looked around" needs a real scroll, tap or key press and eight seconds here. The automatic link checkers that
    // company email systems run open the page and leave, so they stop at "arrived".
    var acted = false, waited = false;
    function engaged() { if (acted && waited) step("engaged"); }
    ["scroll", "pointerdown", "keydown", "touchstart"].forEach(function (ev) {
      window.addEventListener(ev, function () { acted = true; engaged(); }, { passive: true, once: true });
    });
    setTimeout(function () { waited = true; engaged(); }, 8000);
    document.addEventListener("focusin", function (e) {
      if (e.target && e.target.closest && e.target.closest("#signup, #quick-signup")) step("form_started");
    });
  } catch (e) {}
})();
