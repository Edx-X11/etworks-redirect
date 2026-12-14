<p align="center"><img src="logo.png" alt="etworks.xyz logo" width="96"></p>

<h1 align="center">etworks.xyz</h1>

<p align="center">The software hub of Maddie/Matta (E_DX): every project, its own <code>*.etworks.xyz</code> site, and every release in one place.<br>Themed with <a href="https://github.com/Edx-X11/E_DX-Rose">E_DX Rose</a>.</p>

<p align="center">
<a href="https://github.com/Edx-X11/etworks.xyz/actions/workflows/check.yml"><img alt="Check" src="https://img.shields.io/github/actions/workflow/status/Edx-X11/etworks.xyz/check.yml?branch=main&style=for-the-badge&labelColor=160c12&color=8fd6a5&label=check"></a>
<a href="https://etworks.xyz/"><img alt="Website" src="https://img.shields.io/badge/website-etworks.xyz-e7a3ad?style=for-the-badge&labelColor=160c12"></a>
<a href="https://etworks.xyz/updates.html"><img alt="Updates" src="https://img.shields.io/badge/updates-every%20release-b9a0f0?style=for-the-badge&labelColor=160c12"></a>
<a href="https://github.com/Edx-X11/etworks.xyz/wiki"><img alt="Wiki" src="https://img.shields.io/badge/wiki-read%20me-f3c1c9?style=for-the-badge&labelColor=160c12"></a>
</p>

The home page of **[etworks.xyz](https://etworks.xyz/)**: the software hub and directory of Maddie/Matta (E_DX), with a
link to every project's own `*.etworks.xyz` address, a contact form, and an [Updates](https://etworks.xyz/updates.html)
page listing every release of every project.

It's published to GitHub Pages by `.github/workflows/pages.yml`, on every push to `main` and every hour, so new releases
appear on the Updates page within the hour without anyone touching it.

## Files

- `sites.json`: the directory. **Edit this, not `index.html`.** Set a site's `"live": true` once its `*.etworks.xyz`
  address works, then run `python3 tools/build.py` and commit. Until then the page links to where the site lives today.
- `tools/build.py`: writes `index.html`, `sitemap.xml` and `robots.txt` from `sites.json`, including the schema.org data
  for search engines. CI (`.github/workflows/check.yml`) fails if they're out of date.
- `theme.js`: the sun/moon button, switching between E_DX Rose (dark) and Rose Dawn (light); follows the browser until the
  visitor picks, and remembers the choice. `styles.css` holds both palettes.
- `styles.css`, `contact.js`, `fonts/` (Gelasio, Source Sans 3 and Anonymous Pro, SIL Open Font Licence): the page's
  own files. A strict Content-Security-Policy lets the page load nothing else.
- `tools/updates.py`: writes `updates.html` and an Atom feed, `updates.xml`, from every repository in `sites.json`. It
  runs in the Pages workflow; run it yourself with `python3 tools/updates.py` to see the page locally.
- `edx-load.css`, `edx-load.js`, `edx-logo.png`: the E_DX load screen, shown on the first page of a visit (never with
  reduced motion). It clears itself on a CSS timer, so it can't hold up the page.
- `worker/`: the Cloudflare Worker behind the contact form. Setup is in [`worker/README.md`](worker/README.md). The form
  stays hidden until you put the Worker's address in `CONTACT_ENDPOINT` at the top of `contact.js`.
- `404.html`: any other path is sent on to the portfolio, so old links like `etworks.xyz/wiki/edx-quill.html` still open
  `maddie.etworks.xyz/wiki/edx-quill.html`.
- `logo.png` and `favicon.png`: the E_DX blood-moon logo. `og.jpg` and `og-updates.jpg` are the 1200×630 link-preview
  images for the home page and the Updates page.

## DNS (Namecheap)

Four `A` records on `@` to 185.199.108.153, 185.199.109.153, 185.199.110.153 and 185.199.111.153, and a `CNAME` on
`www` to `edx-x11.github.io`. Each project subdomain is a `CNAME` to `edx-x11.github.io`, with the domain also set in that
repo's **Settings → Pages**.
