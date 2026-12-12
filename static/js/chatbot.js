(function () {
  "use strict";

  const root = document.getElementById("chatbot");
  if (!root) return;

  const apiUrl = root.dataset.apiUrl;
  const toggle = document.getElementById("chatbot-toggle");
  const panel = document.getElementById("chatbot-panel");
  const closeBtn = document.getElementById("chatbot-close");
  const log = document.getElementById("chatbot-log");
  const quick = document.getElementById("chatbot-quick");
  const form = document.getElementById("chatbot-form");
  const input = document.getElementById("chatbot-input");
  let started = false;

  function csrfToken() {
    const el = document.querySelector("input[name=csrfmiddlewaretoken]");
    if (el) return el.value;
    const m = document.cookie.match(/csrftoken=([^;]+)/);
    return m ? m[1] : "";
  }

  function addMessage(text, who, link) {
    const div = document.createElement("div");
    div.className = "msg " + who;
    div.textContent = text; // textContent: never inject HTML from the server or user
    if (link && link.url) {
      div.appendChild(document.createElement("br"));
      const a = document.createElement("a");
      a.href = link.url;
      a.className = "msg-link";
      a.textContent = link.label + " →";
      div.appendChild(a);
    }
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
    return div;
  }

  function setQuickReplies(options) {
    quick.innerHTML = "";
    (options || []).forEach(function (label) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = label;
      b.addEventListener("click", function () { send(label); });
      quick.appendChild(b);
    });
  }

  async function send(text, silent) {
    text = (text || "").trim();
    if (!text) return;
    if (!silent) addMessage(text, "user");
    setQuickReplies([]);
    const typing = addMessage("Assistant is typing…", "bot typing");
    try {
      const res = await fetch(apiUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
        credentials: "same-origin",
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      typing.remove();
      addMessage(data.reply || "Sorry, something went wrong.", "bot", data.link);
      setQuickReplies(data.quick_replies);
    } catch (err) {
      typing.remove();
      addMessage("Sorry, I can't connect right now. Please try again in a moment.", "bot");
    }
  }

  function open() {
    panel.hidden = false;
    toggle.hidden = true;
    toggle.setAttribute("aria-expanded", "true");
    input.focus();
    if (!started) {
      started = true;
      send("hello", true);
    }
  }

  function close() {
    panel.hidden = true;
    toggle.hidden = false;
    toggle.setAttribute("aria-expanded", "false");
    toggle.focus();
  }

  toggle.addEventListener("click", open);
  closeBtn.addEventListener("click", close);
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && !panel.hidden) close();
  });
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    const text = input.value;
    input.value = "";
    send(text);
  });
})();
