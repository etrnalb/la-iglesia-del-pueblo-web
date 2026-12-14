/* La Iglesia del Pueblo — site behaviour. No dependencies. */
(function () {
  "use strict";

  var EN = document.documentElement.lang === "en";
  var T = EN ? {
    video: "YouTube video",
    map: "Map: location of La Iglesia del Pueblo",
    invalid: "Please check the highlighted fields.",
    yes: "Yes",
    opening: "Opening your email program… If it doesn't open, email us at "
  } : {
    video: "Video de YouTube",
    map: "Mapa: ubicación de La Iglesia del Pueblo",
    invalid: "Por favor revisa los campos marcados.",
    yes: "Sí",
    opening: "Abriendo tu programa de correo… Si no se abre, escríbenos a "
  };

  /* ---------- Mobile navigation ---------- */
  var toggle = document.querySelector("[data-nav-toggle]");
  var nav = document.querySelector("[data-nav]");
  var desktop = window.matchMedia("(min-width: 960px)");

  var subToggles = document.querySelectorAll("[data-sub-toggle]");

  function closeSubs() {
    subToggles.forEach(function (b) { b.setAttribute("aria-expanded", "false"); });
  }

  function setNav(open) {
    if (!open) closeSubs();
    if (!toggle || !nav) return;
    toggle.setAttribute("aria-expanded", String(open));
    nav.classList.toggle("is-open", open);
    document.body.classList.toggle("nav-open", open && !desktop.matches);
  }

  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      setNav(toggle.getAttribute("aria-expanded") !== "true");
    });
    desktop.addEventListener("change", function () { setNav(false); });
  }

  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    if (nav && nav.classList.contains("is-open")) {
      setNav(false);
      toggle.focus();
    } else {
      closeSubs();
    }
  });

  // Close an open submenu when clicking anywhere else.
  document.addEventListener("click", function (e) {
    if (!e.target.closest || !e.target.closest(".has-sub")) closeSubs();
  });

  subToggles.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var open = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", String(!open));
    });
  });

  /* ---------- Lite YouTube: load the player only when clicked ---------- */
  var YT_ID = /^[A-Za-z0-9_-]{11}$/;

  document.addEventListener("click", function (e) {
    var btn = e.target.closest && e.target.closest("[data-yt]");
    if (!btn) return;
    var id = btn.getAttribute("data-yt");
    if (!YT_ID.test(id)) return;

    var iframe = document.createElement("iframe");
    iframe.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&rel=0";
    iframe.title = btn.getAttribute("data-title") || T.video;
    iframe.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
    iframe.allowFullscreen = true;
    iframe.referrerPolicy = "strict-origin-when-cross-origin";

    var wrap = document.createElement("div");
    wrap.className = btn.className;
    wrap.appendChild(iframe);
    btn.replaceWith(wrap);
    iframe.focus();
  });

  // Fall back to the always-available thumbnail when maxres doesn't exist.
  document.querySelectorAll(".yt-lite--featured img").forEach(function (img) {
    img.addEventListener("load", function () {
      if (img.naturalWidth <= 120) img.src = img.src.replace("maxresdefault", "hqdefault");
    });
    img.addEventListener("error", function () {
      img.src = img.src.replace("maxresdefault", "hqdefault");
    }, { once: true });
  });

  /* ---------- Map: load Google Maps only on request ---------- */
  document.querySelectorAll("[data-map-load]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var box = btn.closest("[data-map]");
      var q = encodeURIComponent(box.getAttribute("data-map").replace(/\+/g, " "));
      var iframe = document.createElement("iframe");
      iframe.src = "https://www.google.com/maps?q=" + q + "&output=embed";
      iframe.title = T.map;
      iframe.loading = "lazy";
      iframe.referrerPolicy = "strict-origin-when-cross-origin";
      box.innerHTML = "";
      box.classList.add("is-loaded");
      box.appendChild(iframe);
    });
  });

  /* ---------- Forms: compose an email (no server needed) ---------- */
  document.querySelectorAll("[data-mailto-form]").forEach(function (form) {
    var status = form.querySelector("[data-form-status]");

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var firstBad = null;
      form.querySelectorAll("input, textarea").forEach(function (el) {
        var ok = el.checkValidity();
        el.setAttribute("aria-invalid", String(!ok));
        if (!ok && !firstBad) firstBad = el;
      });
      if (firstBad) {
        status.textContent = T.invalid;
        status.classList.add("is-error");
        firstBad.focus();
        return;
      }

      var lines = [];
      form.querySelectorAll("input, textarea").forEach(function (el) {
        if (el.type === "checkbox") {
          if (el.checked) lines.push(el.labels[0].textContent.trim() + ": " + T.yes);
        } else if (el.value.trim()) {
          var label = el.labels[0].childNodes[0].textContent.trim();
          lines.push(label + ": " + el.value.trim());
        }
      });

      var href = "mailto:" + form.getAttribute("data-to") +
        "?subject=" + encodeURIComponent(form.getAttribute("data-subject")) +
        "&body=" + encodeURIComponent(lines.join("\n\n"));

      status.classList.remove("is-error");
      status.textContent = T.opening + form.getAttribute("data-to") + ".";
      window.location.href = href;
    });
  });

  /* ---------- Events: hide ones that ended after the site was built ---------- */
  document.querySelectorAll("[data-events]").forEach(function (box) {
    var now = Date.now();
    var left = 0;
    box.querySelectorAll("[data-end]").forEach(function (item) {
      var end = Date.parse(item.getAttribute("data-end"));
      if (end && end < now) item.hidden = true; else left++;
    });
    var empty = box.querySelector("[data-events-empty]");
    if (empty && !left) empty.hidden = false;
  });

  /* ---------- Media tabs: highlight the section in view ---------- */
  var tabs = document.querySelectorAll(".tabs a");
  if (tabs.length && "IntersectionObserver" in window) {
    var byId = {};
    tabs.forEach(function (a) { byId[a.getAttribute("href").slice(1)] = a; });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          tabs.forEach(function (a) { a.classList.remove("is-active"); });
          var t = byId[en.target.id];
          if (t) t.classList.add("is-active");
        }
      });
    }, { rootMargin: "-40% 0px -55% 0px" });
    Object.keys(byId).forEach(function (id) {
      var sec = document.getElementById(id);
      if (sec) io.observe(sec);
    });
  }
})();
