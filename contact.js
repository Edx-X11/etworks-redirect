// etworks.xyz contact form.
// Paste the address of your deployed Cloudflare Worker here (see worker/README.md). While it's empty, the form stays
// hidden and visitors see the email link instead, so the page never shows a form that can't send.
const CONTACT_ENDPOINT = "";

(function () {
  "use strict";
  const EMAIL = "matt@etworks.xyz";

  // "Copy email address" button (needs the clipboard, so only shown when it's available)
  const copy = document.getElementById("copy-email");
  if (copy && navigator.clipboard) {
    copy.hidden = false;
    copy.addEventListener("click", function () {
      navigator.clipboard.writeText(EMAIL).then(function () {
        copy.textContent = "Copied";
        setTimeout(function () { copy.textContent = "Copy email address"; }, 2000);
      }, function () {
        copy.textContent = "Couldn't copy: select the address above";
      });
    });
  }

  const form = document.getElementById("contact-form");
  if (!form || !CONTACT_ENDPOINT) return;
  form.hidden = false;
  const status = document.getElementById("form-status");
  const button = form.querySelector("button[type=submit]");

  function show(kind, text) {
    status.hidden = false;
    status.className = "status " + kind;
    status.textContent = text;
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(form).entries());
    data.name = (data.name || "").trim();
    data.email = (data.email || "").trim();
    data.message = (data.message || "").trim();

    if (!data.name) return show("err", "Add your name.");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email)) return show("err", "Add an email address I can reply to.");
    if (data.message.length < 10) return show("err", "Write a little more in your message.");

    button.disabled = true;
    button.textContent = "Sending…";
    fetch(CONTACT_ENDPOINT, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (body) { return { ok: res.ok, body: body }; });
    }).then(function (r) {
      if (r.ok && r.body.ok) {
        form.reset();
        show("ok", "Sent. I'll reply to " + data.email + " as soon as I can.");
      } else {
        show("err", (r.body && r.body.error) || "That didn't send. Try again, or email " + EMAIL + ".");
      }
    }).catch(function () {
      show("err", "That didn't send. Check your connection, or email " + EMAIL + ".");
    }).finally(function () {
      button.disabled = false;
      button.textContent = "Send message";
    });
  });
})();
