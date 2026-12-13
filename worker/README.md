# etworks-contact

The Cloudflare Worker behind the contact form on [etworks.xyz](https://etworks.xyz/#contact).

It checks each message and emails it to `matt@etworks.xyz` through [Resend](https://resend.com), with reply-to set to the
sender, so pressing **Reply** in your mail app answers them directly. It's stateless: no database, no storage, and it
never logs what people write.

What it refuses:

- Requests from any site other than `etworks.xyz`, `www.etworks.xyz` and `maddie.etworks.xyz` (and requests with no site at all, such as scripts).
- Missing or overlong names, invalid email addresses, and messages under 10 or over 5,000 characters.
- Spam bots that fill in the hidden `website` field: they're told it worked, and nothing is sent.

## Setting it up

You only do this once. You need a free [Cloudflare](https://dash.cloudflare.com) account and a free Resend account.

1. **Resend: verify the domain.** In Resend go to **Domains → Add domain**, enter `etworks.xyz`, and add the DNS records it
   shows you in Namecheap (**Advanced DNS**). Wait for Resend to show the domain as verified.
2. **Resend: make a key.** In Resend go to **API Keys → Create API key**, with **Sending access** only. Copy it.
3. **Deploy the Worker.** On your computer, in this `worker` folder:

   ```sh
   npx wrangler login
   npx wrangler secret put RESEND_API_KEY     # paste the key when it asks; it's stored by Cloudflare, not in a file
   npx wrangler deploy
   ```

   The last command prints the Worker's address, like `https://etworks-contact.<your-subdomain>.workers.dev`.
4. **Turn the form on.** Put that address in `CONTACT_ENDPOINT` at the top of `contact.js` in this repo, commit, and the
   form appears on the site. Until then the page shows the email link instead.

## Changing it

- Who it emails, who it's from, and which sites may send are in `wrangler.toml` under `[vars]`. Redeploy after changing them.
- `node worker/test.mjs` runs the tests (no Cloudflare account needed).
