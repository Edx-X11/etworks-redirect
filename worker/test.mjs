// Tests for contact-worker.js, with Resend replaced by a fake. Run: node worker/test.mjs
import worker from "./contact-worker.js";

const env = {
  RESEND_API_KEY: "test-key", TO_ADDRESS: "matt@etworks.xyz", FROM_ADDRESS: "etworks.xyz contact <contact@etworks.xyz>",
  ALLOWED_ORIGINS: "https://etworks.xyz,https://www.etworks.xyz,https://maddie.etworks.xyz",
};
let sent = [];
let resendStatus = 200;
globalThis.fetch = async (url, init) => {
  if (url !== "https://api.resend.com/emails") throw new Error("unexpected fetch " + url);
  sent.push({ headers: init.headers, body: JSON.parse(init.body) });
  return new Response("{}", { status: resendStatus });
};

const good = { name: "Ada", email: "ada@example.com", topic: "EDX Quill", message: "Hello there, a question about Quill.", website: "" };
function post(body, { origin = "https://etworks.xyz", type = "application/json", method = "POST" } = {}) {
  const headers = { "Content-Type": type };
  if (origin) headers.Origin = origin;
  return worker.fetch(new Request("https://worker.test/", {
    method, headers, body: method === "POST" ? (typeof body === "string" ? body : JSON.stringify(body)) : undefined,
  }), env);
}

let failures = 0;
async function check(name, fn) {
  sent = []; resendStatus = 200;
  try { await fn(); console.log("ok   " + name); }
  catch (e) { failures++; console.log("FAIL " + name + ": " + e.message); }
}
function eq(a, b, what) { if (a !== b) throw new Error(`${what}: expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`); }

await check("a good message is sent, with reply-to the sender", async () => {
  const r = await post(good);
  eq(r.status, 200, "status"); eq((await r.json()).ok, true, "ok");
  eq(sent.length, 1, "emails sent");
  const m = sent[0].body;
  eq(m.to[0], "matt@etworks.xyz", "to"); eq(m.reply_to, "Ada <ada@example.com>", "reply_to");
  eq(m.subject, "[etworks.xyz] EDX Quill: Ada", "subject");
  eq(sent[0].headers.Authorization, "Bearer test-key", "auth header");
  eq(r.headers.get("Access-Control-Allow-Origin"), "https://etworks.xyz", "CORS origin");
});
await check("www and maddie may send too", async () => {
  eq((await post(good, { origin: "https://www.etworks.xyz" })).status, 200, "www");
  eq((await post(good, { origin: "https://maddie.etworks.xyz" })).status, 200, "maddie");
});
await check("other sites are refused and get no CORS header", async () => {
  const r = await post(good, { origin: "https://evil.example" });
  eq(r.status, 403, "status"); eq(r.headers.get("Access-Control-Allow-Origin"), null, "CORS header"); eq(sent.length, 0, "sent");
});
await check("look-alike origins are refused", async () => {
  eq((await post(good, { origin: "https://etworks.xyz.evil.example" })).status, 403, "suffix trick");
  eq((await post(good, { origin: "http://etworks.xyz" })).status, 403, "plain http");
});
await check("requests with no Origin (scripts) are refused", async () => {
  eq((await post(good, { origin: null })).status, 403, "status"); eq(sent.length, 0, "sent");
});
await check("preflight is answered only for allowed sites", async () => {
  eq((await post(null, { method: "OPTIONS" })).status, 204, "allowed");
  eq((await post(null, { method: "OPTIONS", origin: "https://evil.example" })).status, 403, "refused");
});
await check("the honeypot pretends success and sends nothing", async () => {
  const r = await post({ ...good, website: "http://spam.example" });
  eq(r.status, 200, "status"); eq((await r.json()).ok, true, "ok"); eq(sent.length, 0, "sent");
});
await check("bad input is refused with a clear reason", async () => {
  eq((await post({ ...good, name: "" })).status, 422, "no name");
  eq((await post({ ...good, email: "not-an-email" })).status, 422, "bad email");
  eq((await post({ ...good, email: "a@b.c" })).status, 422, "one-letter TLD");
  eq((await post({ ...good, message: "short" })).status, 422, "short message");
  eq((await post({ ...good, message: "x".repeat(5001) })).status, 422, "long message");
  eq((await post({ ...good, name: "n".repeat(101) })).status, 422, "long name");
  eq(sent.length, 0, "sent");
});
await check("names can't inject email headers", async () => {
  await post({ ...good, name: "Eve\r\nBcc: x@evil.example <x>" });
  const rt = sent[0].body.reply_to;
  if (/[\r\n]/.test(rt) || rt.includes("<x>")) throw new Error("reply_to not cleaned: " + JSON.stringify(rt));
});
await check("unknown topics become Other", async () => {
  await post({ ...good, topic: "<script>" }); eq(sent[0].body.subject, "[etworks.xyz] Other: Ada", "subject");
});
await check("non-JSON and broken JSON are refused", async () => {
  eq((await post("name=a", { type: "application/x-www-form-urlencoded" })).status, 415, "form-encoded");
  eq((await post("{not json", {})).status, 400, "broken JSON");
});
await check("only POST is accepted", async () => {
  eq((await post(null, { method: "GET" })).status, 405, "GET");
});
await check("a Resend failure is reported without the message", async () => {
  resendStatus = 500;
  const r = await post(good); eq(r.status, 502, "status");
});
await check("without the secret it says it isn't set up", async () => {
  const r = await worker.fetch(new Request("https://worker.test/", { method: "POST", headers: { "Content-Type": "application/json", Origin: "https://etworks.xyz" }, body: JSON.stringify(good) }), { ...env, RESEND_API_KEY: "" });
  eq(r.status, 503, "status");
});

if (failures) { console.log(`\n${failures} failed`); process.exit(1); }
console.log("\nAll worker tests passed.");
