// etworks.xyz contact form: a stateless Cloudflare Worker.
//
// It receives the form, checks it, and emails it to TO_ADDRESS through Resend, with reply-to set to the sender so
// pressing Reply answers them directly. It stores nothing: no database, no KV, no logs of what people write.
//
// Settings (worker/wrangler.toml [vars]): TO_ADDRESS, FROM_ADDRESS, ALLOWED_ORIGINS
// Secret (never in a file): RESEND_API_KEY, added with `npx wrangler secret put RESEND_API_KEY`

const TOPICS = ["General / Collaboration", "EDX Quill", "VideoRBI / VRChat", "RBI Crate", "Screen Terminal Plus", "Other"];
const LIMITS = { name: 100, email: 254, message: 5000, minMessage: 10 };
const EMAIL_RE = /^[^\s@<>"(),;:\\]+@[^\s@<>"(),;:\\]+\.[^\s@<>"(),;:\\]{2,}$/;

export default {
  async fetch(request, env) {
    const allowed = (env.ALLOWED_ORIGINS || "https://etworks.xyz").split(",").map((s) => s.trim()).filter(Boolean);
    const origin = request.headers.get("Origin") || "";
    const cors = allowed.includes(origin)
      ? { "Access-Control-Allow-Origin": origin, "Access-Control-Allow-Methods": "POST, OPTIONS",
          "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "86400", "Vary": "Origin" }
      : { "Vary": "Origin" };

    const reply = (status, body) => new Response(JSON.stringify(body), {
      status,
      headers: { ...cors, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store",
                 "X-Content-Type-Options": "nosniff" },
    });

    if (request.method === "OPTIONS") {
      return allowed.includes(origin) ? new Response(null, { status: 204, headers: cors }) : new Response(null, { status: 403 });
    }
    if (request.method !== "POST") return reply(405, { ok: false, error: "Use the form on etworks.xyz." });
    // Only the listed sites may send. Requests with no Origin (scripts, curl) are refused too.
    if (!allowed.includes(origin)) return reply(403, { ok: false, error: "Not allowed from this site." });

    const type = request.headers.get("Content-Type") || "";
    if (!type.includes("application/json")) return reply(415, { ok: false, error: "Send the form as JSON." });
    const size = Number(request.headers.get("Content-Length") || "0");
    if (size > 20000) return reply(413, { ok: false, error: "That message is too long." });

    let data;
    try {
      data = await request.json();
    } catch {
      return reply(400, { ok: false, error: "That didn't look like the contact form." });
    }
    if (!data || typeof data !== "object") return reply(400, { ok: false, error: "That didn't look like the contact form." });

    // Honeypot: people never see the "website" field, bots fill it in. Pretend it worked and send nothing.
    if (typeof data.website === "string" && data.website.trim() !== "") return reply(200, { ok: true });

    const clean = (v) => (typeof v === "string" ? v.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "").trim() : "");
    // Names go into an email header, so no line breaks or address punctuation.
    const name = clean(data.name).replace(/[\r\n<>"]/g, " ").replace(/\s+/g, " ").slice(0, LIMITS.name + 1);
    const email = clean(data.email);
    const message = clean(data.message);
    const topic = TOPICS.includes(data.topic) ? data.topic : "Other";

    if (!name) return reply(422, { ok: false, error: "Add your name." });
    if (name.length > LIMITS.name) return reply(422, { ok: false, error: "That name is too long." });
    if (email.length > LIMITS.email || !EMAIL_RE.test(email)) return reply(422, { ok: false, error: "Add an email address I can reply to." });
    if (message.length < LIMITS.minMessage) return reply(422, { ok: false, error: "Write a little more in your message." });
    if (message.length > LIMITS.message) return reply(422, { ok: false, error: "That message is too long (5,000 characters at most)." });

    if (!env.RESEND_API_KEY || !env.TO_ADDRESS || !env.FROM_ADDRESS) {
      return reply(503, { ok: false, error: "The contact form isn't set up yet. Email matt@etworks.xyz instead." });
    }

    const res = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { "Authorization": `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
      body: JSON.stringify({
        from: env.FROM_ADDRESS,
        to: [env.TO_ADDRESS],
        reply_to: `${name} <${email}>`,
        subject: `[etworks.xyz] ${topic}: ${name}`,
        text: `${message}\n\n---\nFrom: ${name} <${email}>\nTopic: ${topic}\nSent with the contact form on etworks.xyz. Press Reply to answer ${name}.`,
      }),
    });

    if (!res.ok) {
      // Log only the status, never what the person wrote.
      console.log(`Resend refused the message: HTTP ${res.status}`);
      return reply(502, { ok: false, error: "That didn't send. Try again in a minute, or email matt@etworks.xyz." });
    }
    return reply(200, { ok: true });
  },
};
