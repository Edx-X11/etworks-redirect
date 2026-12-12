# etworks-redirect

Sends **etworks.xyz** and **www.etworks.xyz** to the portfolio at **https://maddie.etworks.xyz/**, over HTTPS.

It's a GitHub Pages site with a custom domain, so GitHub provides the HTTPS certificate. Any path is kept:
`etworks.xyz/wiki/edx-quill.html` opens `maddie.etworks.xyz/wiki/edx-quill.html`.

- `index.html` and `404.html`: the redirect, with a meta refresh for browsers without JavaScript.
  A strict Content-Security-Policy allows only that one inline script, so the page loads nothing else.
- `CNAME`: the custom domain. GitHub also redirects `www.etworks.xyz` here.
- The pages are `noindex` and point their canonical address at the portfolio, so search engines list the portfolio, not this.

DNS (Namecheap): four `A` records on `@` to 185.199.108.153, 185.199.109.153, 185.199.110.153 and 185.199.111.153,
and a `CNAME` on `www` to `edx-x11.github.io`.
