/* Installable web app: registers the service worker and shows an
   "Install the app" prompt on Android (Chrome/Edge/Samsung) and
   "Add to Home Screen" instructions on iPhone/iPad (Safari). */
(function () {
  "use strict";

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js").catch(function () {});
    });
  }

  var banner = document.querySelector("[data-install-banner]");
  if (!banner) return;

  var standalone = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
  var dismissedKey = "zg_install_dismissed";
  function dismissed() { try { return localStorage.getItem(dismissedKey) === "1"; } catch (e) { return false; } }
  if (standalone || dismissed()) return;

  var installBtn = banner.querySelector("[data-install-btn]");
  var iosHelp = banner.querySelector("[data-install-ios]");
  var closeBtn = banner.querySelector("[data-install-close]");
  var deferred = null;

  function show() { banner.hidden = false; document.body.classList.add("has-install-banner"); }
  function hide() { banner.hidden = true; document.body.classList.remove("has-install-banner"); }

  closeBtn.addEventListener("click", function () {
    hide();
    try { localStorage.setItem(dismissedKey, "1"); } catch (e) {}
  });

  // Android and desktop Chromium browsers
  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    deferred = e;
    installBtn.hidden = false;
    iosHelp.hidden = true;
    show();
  });
  installBtn.addEventListener("click", function () {
    if (!deferred) return;
    deferred.prompt();
    deferred.userChoice.finally(function () { deferred = null; hide(); });
  });
  window.addEventListener("appinstalled", hide);

  // iPhone / iPad: Safari has no install prompt, so show instructions instead
  var ua = window.navigator.userAgent;
  var isIOS = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  if (isIOS) {
    installBtn.hidden = true;
    iosHelp.hidden = false;
    setTimeout(show, 2500);
  }
})();
