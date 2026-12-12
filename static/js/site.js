/* Zim.gov — site behaviour. No inline scripts (the Content-Security-Policy forbids them). */
(function () {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function csrfToken() {
    const el = $("input[name=csrfmiddlewaretoken]");
    return el ? el.value : "";
  }

  /* ---------- Sticky header shadow ---------- */
  function initHeader() {
    const header = $("[data-header]");
    if (!header) return;
    const onScroll = () => header.classList.toggle("is-scrolled", window.scrollY > 4);
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* ---------- Mobile menu + dropdowns ---------- */
  function initNav() {
    const toggle = $("[data-nav-toggle]");
    const nav = $("#primary-nav");
    if (toggle && nav) {
      toggle.addEventListener("click", () => {
        const open = toggle.getAttribute("aria-expanded") !== "true";
        toggle.setAttribute("aria-expanded", String(open));
        nav.classList.toggle("is-open", open);
      });
    }

    const closeAll = (except) => {
      $$(".has-dropdown.is-open").forEach((li) => {
        if (li === except) return;
        li.classList.remove("is-open");
        const b = $("[data-dropdown]", li);
        if (b) b.setAttribute("aria-expanded", "false");
      });
    };

    $$("[data-dropdown]").forEach((btn) => {
      const li = btn.closest(".has-dropdown");
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const open = !li.classList.contains("is-open");
        closeAll(li);
        li.classList.toggle("is-open", open);
        btn.setAttribute("aria-expanded", String(open));
      });
    });
    document.addEventListener("click", (e) => {
      if (!e.target.closest(".has-dropdown")) closeAll();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        const open = $(".has-dropdown.is-open [data-dropdown]");
        closeAll();
        if (open) open.focus();
      }
    });
  }

  /* ---------- Light / dark theme ---------- */
  function initTheme() {
    const btn = $("[data-theme-toggle]");
    if (!btn) return;
    const root = document.documentElement;
    btn.addEventListener("click", () => {
      const current = root.dataset.theme ||
        (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
      const next = current === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      // Remember the choice only if the visitor accepted preference cookies.
      if (root.dataset.prefsAllowed === "1") {
        const body = new URLSearchParams({ theme: next });
        fetch(btn.dataset.url, {
          method: "POST",
          headers: { "X-CSRFToken": csrfToken(), "Content-Type": "application/x-www-form-urlencoded" },
          body,
          credentials: "same-origin",
        }).catch(() => {});
      }
    });
  }

  /* ---------- Cookie banner spacing ---------- */
  function initCookieBanner() {
    if ($("[data-cookie-banner]")) document.body.classList.add("has-cookie-banner");
  }

  /* ---------- Carousel ---------- */
  function initCarousel() {
    const root = $("[data-carousel]");
    if (!root) return;
    const slides = $$(".slide", root);
    const texts = $$("[data-slide-text]", root);  // headline blocks that change with the picture
    const dotsWrap = $("[data-carousel-dots]", root);
    const prev = $("[data-carousel-prev]", root);
    const next = $("[data-carousel-next]", root);
    const pauseBtn = $("[data-carousel-pause]", root);
    const live = $("[data-carousel-live]", root);
    const interval = parseInt(root.dataset.interval || "7000", 10);
    root.style.setProperty("--slide-ms", interval + "ms");
    if (slides.length < 2) {
      const controls = $(".carousel-controls", root);
      if (controls) controls.hidden = true;
      return;
    }

    let index = 0;
    let timer = null;
    let paused = reduceMotion;  // never auto-rotate for people who asked for less motion
    let userPaused = reduceMotion;

    const dots = slides.map((slide, i) => {
      const dot = document.createElement("button");
      dot.type = "button";
      dot.className = "carousel-dot";
      dot.setAttribute("aria-label", `Show slide ${i + 1} of ${slides.length}`);
      dot.addEventListener("click", () => { go(i); restart(); });
      dotsWrap.appendChild(dot);
      return dot;
    });

    function go(i) {
      index = (i + slides.length) % slides.length;
      slides.forEach((s, n) => {
        const active = n === index;
        s.classList.toggle("is-active", active);
        s.setAttribute("aria-hidden", String(!active));
        $$("a, button", s).forEach((el) => (el.tabIndex = active ? 0 : -1));
      });
      texts.forEach((t, n) => {
        const active = n === index;
        t.classList.toggle("is-active", active);
        t.setAttribute("aria-hidden", String(!active));
        $$("a", t).forEach((el) => (el.tabIndex = active ? 0 : -1));
      });
      dots.forEach((d, n) => {
        // Re-trigger the progress animation.
        d.removeAttribute("aria-current");
        if (n === index) { void d.offsetWidth; d.setAttribute("aria-current", "true"); }
      });
      const heading = texts[index] ? $("h1, h2", texts[index]) : $("h1, h2", slides[index]);
      if (live && heading) live.textContent = `Slide ${index + 1} of ${slides.length}: ${heading.textContent}`;
    }
    function stop() { clearInterval(timer); timer = null; }
    function start() { stop(); if (!paused) timer = setInterval(() => go(index + 1), interval); }
    function restart() { start(); }
    function setPaused(p) {
      paused = p;
      root.classList.toggle("is-paused", p);
      if (pauseBtn) pauseBtn.setAttribute("aria-label", p ? "Play slideshow" : "Pause slideshow");
      p ? stop() : start();
    }

    prev && prev.addEventListener("click", () => { go(index - 1); restart(); });
    next && next.addEventListener("click", () => { go(index + 1); restart(); });
    pauseBtn && pauseBtn.addEventListener("click", () => { userPaused = !paused; setPaused(!paused); });

    // Pause while hovered or focused (WCAG 2.2.2), resume afterwards unless the user paused.
    root.addEventListener("mouseenter", () => !userPaused && setPaused(true));
    root.addEventListener("mouseleave", () => !userPaused && setPaused(false));
    root.addEventListener("focusin", () => !userPaused && setPaused(true));
    root.addEventListener("focusout", (e) => { if (!root.contains(e.relatedTarget) && !userPaused) setPaused(false); });
    root.addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft") { go(index - 1); }
      if (e.key === "ArrowRight") { go(index + 1); }
    });
    document.addEventListener("visibilitychange", () => (document.hidden ? stop() : !paused && start()));

    // Swipe on touch screens
    let x0 = null;
    root.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
    root.addEventListener("touchend", (e) => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 40) { go(index + (dx < 0 ? 1 : -1)); restart(); }
      x0 = null;
    });

    go(0);
    setPaused(paused);
  }

  /* ---------- Eligibility checker (home page) ---------- */
  function initChecker() {
    const form = $("[data-checker]");
    if (!form) return;
    const out = $("[data-checker-result]", form);
    form.addEventListener("change", () => {
      const expired = (form.querySelector("input[name=expired]:checked") || {}).value;
      const hasIt = (form.querySelector("input[name=has_passport]:checked") || {}).value;
      if (!expired || !hasIt) return;
      let html;
      if (hasIt === "no") {
        html = "Lost or stolen passports can't be renewed online. Report it to the police, then visit a <a href=\"" +
          form.dataset.contactUrl + "\">passport office</a> to apply for a replacement.";
      } else if (expired === "no") {
        html = "This online service is for passports that have already expired. If yours expires soon, ask your " +
          "<a href=\"" + form.dataset.contactUrl + "\">passport office</a> about early renewal.";
      } else {
        html = "You can use this service. <a href=\"" + form.dataset.applyUrl + "\">Start your application →</a>";
      }
      out.innerHTML = html;
      out.hidden = false;
    });
  }

  /* ---------- Application form: step sidebar + photo preview ---------- */
  function initApplyForm() {
    const steps = $$("[data-form-steps] a");
    if (steps.length) {
      const sections = steps.map((a) => document.getElementById(a.getAttribute("href").slice(1))).filter(Boolean);
      const update = () => {
        let current = 0;
        sections.forEach((sec, i) => { if (sec.getBoundingClientRect().top < window.innerHeight * 0.4) current = i; });
        steps.forEach((a, i) => {
          a.classList.toggle("is-current", i === current);
          a.classList.toggle("is-done", i < current);
        });
      };
      window.addEventListener("scroll", update, { passive: true });
      update();
    }

    $$("input[type=file][data-preview]").forEach((input) => {
      const img = document.getElementById(input.dataset.preview);
      if (!img) return;
      input.addEventListener("change", () => {
        const f = input.files && input.files[0];
        if (f && f.type.startsWith("image/")) {
          img.src = URL.createObjectURL(f);
          img.hidden = false;
        } else {
          img.hidden = true;
        }
      });
    });
  }

  /* ---------- Show/hide password ---------- */
  function initPasswordToggles() {
    $$("[data-password-toggle]").forEach((btn) => {
      const input = document.getElementById(btn.dataset.passwordToggle);
      if (!input) return;
      btn.addEventListener("click", () => {
        const show = input.type === "password";
        input.type = show ? "text" : "password";
        btn.textContent = show ? "Hide password" : "Show password";
      });
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initHeader();
    initNav();
    initTheme();
    initCookieBanner();
    initCarousel();
    initChecker();
    initApplyForm();
    initPasswordToggles();
  });
})();
