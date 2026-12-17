#!/usr/bin/env python3
"""Builds index.html, sitemap.xml and robots.txt for etworks.xyz from sites.json.

    python3 tools/build.py          write the files
    python3 tools/build.py --check  fail if the committed files are out of date (used by CI)
"""
import datetime as dt
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HUB = "https://etworks.xyz/"
EMAIL = "matt@etworks.xyz"
GITHUB = "https://github.com/Edx-X11"
TOPICS = ["General / Collaboration", "EDX Quill", "VideoRBI / VRChat", "RBI Crate", "Screen Terminal Plus", "Other"]


def esc(s):
    return html.escape(s, quote=True)


def url_for(site):
    return f"https://{site['host']}.etworks.xyz/" if site["live"] else site["now"]


def shown_host(site):
    """The address a visitor will actually land on."""
    if site["live"]:
        return f"{site['host']}.etworks.xyz"
    u = site["now"].split("://", 1)[1].rstrip("/")
    return u


CATEGORY = {"Desktop app": "BusinessApplication", "VRChat": "MultimediaApplication", "VRChat and apps": "UtilitiesApplication",
            "Command line": "DeveloperApplication", "Minecraft": "GameApplication", "Theme": "DesignApplication",
            "File format": "UtilitiesApplication", "Discord bot": "CommunicationApplication", "Linux": "DeveloperApplication",
            "Web app": "UtilitiesApplication", "Game": "GameApplication", "Operating system": "OperatingSystem",
            "Desktop theme": "DesignApplication", "Package repository": "DeveloperApplication"}
OS = {"quill": "Windows, macOS, Linux", "videorbi": "VRChat (Unity)", "weather": "VRChat (Unity), Windows, Linux, Chrome, Firefox",
      "rbi": "Windows, macOS, Linux", "mc": "Windows, Linux, OpenBSD; Minecraft", "rose": "Windows, macOS, Linux",
      "rbicrate": "Windows, macOS, Linux", "script": "Linux, Windows, macOS (Java 21)", "mnh": "Linux (Docker)", "gromfetch": "Linux, Windows", "repo": "Arch Linux",
      "seeds": "Web, Java 21; VRChat (Unity)", "days": "Web, Python 3.10+; VRChat (Unity)",
      "guess": "Web, Python 3.10+; VRChat (Unity)", "arcade": "Web, Python 3.10+; VRChat (Unity)",
      "os": "x86-64 PCs and virtual machines (UEFI or BIOS)", "plane": "Linux with KDE Plasma 6",
      "term": "Linux, Windows", "files": "Linux, Windows", "packages": "Arch Linux, CachyOS"}


# One person record for every etworks.xyz site, defined on the portfolio's profile page, and one id per project app
# (https://<host>.etworks.xyz/#app) that the project's own site uses too, so search engines join it all up.
ME = "https://maddie.etworks.xyz/#me"


def json_ld(sites):
    person = {
        "@type": "Person", "@id": ME, "name": "Maddie/Matta",
        "alternateName": ["Maddie", "Matta", "E_DX", "Edx-X11"],
        "jobTitle": "Software developer", "email": "mailto:" + EMAIL, "url": "https://maddie.etworks.xyz/",
        "image": HUB + "logo.png",
        "description": "Maddie, also Matta and E_DX online, is a software developer in Glasgow who builds open-source desktop apps, command-line tools, VRChat world systems and Minecraft server software.",
        "homeLocation": {"@type": "Place", "name": "Glasgow, Scotland"},
        "knowsAbout": ["Linux", "Arch Linux", "VRChat", "UdonSharp", "Unity", "Minecraft modding", "Java", "C", "Python",
                       "JavaScript", "Node.js", "GitHub Actions", "open-source software"],
        "mainEntityOfPage": "https://maddie.etworks.xyz/wiki/about.html",
        "address": {"@type": "PostalAddress", "addressLocality": "Glasgow", "addressRegion": "Scotland", "addressCountry": "GB"},
        "sameAs": [GITHUB, HUB],
    }
    site = {
        "@type": "WebSite", "@id": HUB + "#site", "name": "etworks.xyz", "url": HUB,
        "description": "The software hub and directory of Maddie/Matta (E_DX), a developer in Glasgow.",
        "author": {"@id": ME}, "publisher": {"@id": ME}, "inLanguage": "en-GB",
    }
    page = {
        "@type": "WebPage", "@id": HUB + "#page", "url": HUB, "name": "etworks.xyz: software by Maddie/Matta (E_DX), Glasgow",
        "isPartOf": {"@id": HUB + "#site"}, "about": {"@id": ME}, "inLanguage": "en-GB",
        "primaryImageOfPage": {"@type": "ImageObject", "url": HUB + "og.jpg", "width": 1200, "height": 630},
        "mainEntity": {"@id": HUB + "#directory"},
    }
    items = {
        "@type": "ItemList", "@id": HUB + "#directory", "name": "Sites on etworks.xyz",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1,
             "item": ({"@type": "WebSite", **({"@id": "https://maddie.etworks.xyz/#site"} if s["host"] == "maddie" else {}), "name": s["name"], "description": s["summary"], "url": url_for(s),
                       "author": {"@id": ME}} if s["kind"] in ("Portfolio", "VCC listing") else
                      {"@type": "SoftwareApplication", **({"@id": f"https://{s['host']}.etworks.xyz/#app"} if s["live"] else {}), "name": s["name"], "description": s["summary"], "url": url_for(s),
                       "applicationCategory": CATEGORY.get(s["kind"], "DeveloperApplication"),
                       "operatingSystem": OS.get(s["host"], "Windows, macOS, Linux"),
                       "offers": {"@type": "Offer", "price": "0", "priceCurrency": "GBP"},
                       "author": {"@id": ME}, "sameAs": "https://github.com/" + s["repo"]})}
            for i, s in enumerate(sites)
        ],
    }
    return json.dumps({"@context": "https://schema.org", "@graph": [site, page, person, items]}, indent=1, ensure_ascii=False)


def directory(sites):
    rows = []
    for s in sites:
        here = url_for(s)
        host = shown_host(s)
        if s["live"]:
            addr = f'<span class="sub">{esc(s["host"])}</span><span class="apex">.etworks.xyz</span>'
        else:
            addr = f'<span class="elsewhere">{esc(host)}</span>'
        # Optional extra links shown beside Source, e.g. a live app: "links": [{"label": "Dashboard", "url": "https://..."}]
        extra = "".join(f'<a class="src" href="{esc(l["url"])}">{esc(l["label"])}</a>' for l in s.get("links", []))
        rows.append(f"""    <li class="row">
      <a class="addr" href="{esc(here)}">{addr}</a>
      <div class="what">
        <h3><a href="{esc(here)}">{esc(s["name"])}</a></h3>
        <p>{esc(s["summary"])}</p>
      </div>
      <div class="meta"><span class="kind">{esc(s["kind"])}</span>{extra}<a class="src" href="https://github.com/{esc(s["repo"])}">Source</a></div>
    </li>""")
    return "\n".join(rows)


def page(sites):
    live = sum(1 for s in sites if s["live"])
    topics = "\n".join(f'          <option>{esc(t)}</option>' for t in TOPICS)
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; font-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self' https://*.workers.dev https://*.etworks.xyz; base-uri 'none'; form-action 'self' mailto:">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>etworks.xyz: software by Maddie/Matta (E_DX), Glasgow</title>
<meta name="description" content="etworks.xyz is the software hub and directory of Maddie/Matta (E_DX, Edx-X11), a developer in Glasgow: EDX Quill, VideoRBI, RBI Archive, EDX Live Weather, E_DX Rose and more.">
<meta name="author" content="Maddie/Matta (E_DX)">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1">
<meta name="theme-color" content="#160c12" media="(prefers-color-scheme: dark)">
<meta name="theme-color" content="#fbf4f5" media="(prefers-color-scheme: light)">
<link rel="canonical" href="{HUB}">
<link rel="me" href="{GITHUB}">
<link rel="author" href="https://maddie.etworks.xyz/wiki/about.html">
<link rel="icon" href="/favicon.png">
<link rel="stylesheet" href="/styles.css">
<link rel="preload" href="/fonts/Gelasio.woff" as="font" type="font/woff" crossorigin>
<meta property="og:type" content="website">
<meta property="og:site_name" content="etworks.xyz">
<meta property="og:title" content="etworks.xyz: software by Maddie/Matta (E_DX)">
<meta property="og:description" content="The software hub and directory of Maddie/Matta (E_DX), a developer in Glasgow.">
<meta property="og:url" content="{HUB}">
<meta property="og:locale" content="en_GB">
<meta property="og:image" content="{HUB}og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="etworks.xyz: software by Maddie/Matta (E_DX), Glasgow">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">
{json_ld(sites)}
</script>
<script src="/contact.js" defer></script>
<link rel="stylesheet" href="/edx-load.css">
<script src="/edx-load.js"></script>
<script src="/theme.js"></script>
<link rel="alternate" type="application/atom+xml" title="etworks.xyz updates" href="{HUB}updates.xml">
</head>
<body>
<div class="edx-load follow-scheme" aria-hidden="true"><img src="/edx-logo.png" width="112" height="112" alt=""><p>etworks.xyz<span>Maddie/Matta (E_DX)</span></p><b><i></i></b></div>
<button class="theme-toggle" type="button" hidden aria-label="Switch to the light theme"><svg class="moon" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg><svg class="sun" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></button>
<a class="skip" href="#directory">Skip to the directory</a>
<header class="hero">
  <img class="moon" src="/logo.png" width="96" height="96" alt="The E_DX logo: a blood moon">
  <div>
    <h1>etworks.xyz</h1>
    <p class="lede"><b>etworks.xyz</b> is the software hub and directory of <a href="https://maddie.etworks.xyz/">Maddie/Matta</a>
      (E_DX), a developer in Glasgow. Desktop apps, command-line tools and VRChat world systems, all themed in E_DX Rose.
      Every project has its own address below.</p>
    <nav class="quick" aria-label="On this page">
      <a href="#about">About me</a><a href="#directory">Directory</a><a href="/updates.html">Updates</a><a href="#contact">Contact</a><a href="{GITHUB}">GitHub</a>
    </nav>
  </div>
</header>

<main>
<section id="about" class="about" aria-labelledby="about-h">
  <div class="about-text">
    <h2 id="about-h">Hi, I'm Maddie</h2>
    <p class="about-lede">Also Matta, and E_DX online: a developer in Glasgow. I build open-source software around three things
      I use every day, <b>Linux, VRChat and Minecraft</b>: desktop apps, command-line tools, VRChat world systems, server
      software and the theme that ties them together.</p>
    <ul class="values">
      <li><b>Software that reaches people.</b> Installers for the systems people actually run, checksums for every download,
        and updates that arrive on their own.</li>
      <li><b>Tested where it runs.</b> Builds are installed and opened on real Windows, Mac and Linux machines, and the
        Minecraft mod in a real game, before anything is released.</li>
      <li><b>Written down.</b> Every project has a README for the person installing it, and the bigger ones have full wikis.</li>
    </ul>
  </div>
  <aside class="portfolio-card" aria-labelledby="pf-h">
    <p class="pf-addr"><span class="sub">maddie</span>.etworks.xyz</p>
    <h3 id="pf-h">My portfolio and wiki</h3>
    <p>Who I am, what I work with, a case study for every project, and how I build, test and ship them.</p>
    <p class="pf-links">
      <a class="btn" href="https://maddie.etworks.xyz/">Visit my portfolio</a>
      <a class="btn ghost" href="https://maddie.etworks.xyz/wiki/about.html">About me</a>
    </p>
    <p class="pf-more"><a href="https://maddie.etworks.xyz/wiki/index.html">Case studies</a><a href="https://maddie.etworks.xyz/wiki/shipping.html">How I ship software</a><a href="https://maddie.etworks.xyz/wiki/vrchat.html">Building for VRChat</a></p>
  </aside>
</section>

<section id="directory" class="directory" aria-labelledby="dir-h">
  <div class="head">
    <h2 id="dir-h">Directory</h2>
    <p>{len(sites)} projects, {live} on their own etworks.xyz address so far. The rest link to where they live today.</p>
  </div>
  <ol class="zone">
{directory(sites)}
  </ol>
</section>

<section id="contact" class="contact" aria-labelledby="contact-h">
  <div class="intro">
    <h2 id="contact-h">Contact</h2>
    <p>Questions about a project, a bug report, or something you'd like to build together. I read everything and reply from
      <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
    <p class="direct">
      <a class="btn ghost" href="mailto:{EMAIL}">Email {EMAIL}</a>
      <button class="btn ghost" type="button" id="copy-email" hidden>Copy email address</button>
    </p>
    <p class="also">Also on Discord as <b>spano._</b> and on <a href="{GITHUB}">GitHub</a>.</p>
  </div>
  <form id="contact-form" class="card" method="post" hidden novalidate>
    <div id="form-status" class="status" role="status" aria-live="polite" hidden></div>
    <label>Name<input name="name" autocomplete="name" required maxlength="100"></label>
    <label><span>Your email <span class="hint">so I can reply</span></span><input name="email" type="email" autocomplete="email" required maxlength="254"></label>
    <label>Topic
      <select name="topic">
{topics}
      </select>
    </label>
    <label>Message<textarea name="message" rows="6" required minlength="10" maxlength="5000"></textarea></label>
    <div class="trap" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>
    <button class="btn" type="submit">Send message</button>
    <p class="small">Your message goes straight to my inbox. Nothing is stored on the way.</p>
  </form>
  <noscript><p class="small">The contact form needs JavaScript. Email <a href="mailto:{EMAIL}">{EMAIL}</a> instead.</p></noscript>
</section>
</main>

<footer class="foot">
  <p>etworks.xyz is run by Maddie/Matta (E_DX) in Glasgow, Scotland.</p>
  <p class="links"><a href="/updates.html">Updates</a><a href="mailto:{EMAIL}">{EMAIL}</a><a href="{GITHUB}">GitHub</a></p>
  <p class="copy">© 2026 <a href="https://maddie.etworks.xyz/">Maddie/Matta (E_DX)</a>. Each project's code is under the licence in its repository.</p>
</footer>
</body>
</html>
"""


def sitemap(sites):
    # Every page of every live site, so one sitemap covers the whole etworks.xyz Domain property in Search Console.
    # Only the Updates page gets a <lastmod>: it is rebuilt every hour, and Google ignores a lastmod that is
    # always "today" for pages that did not change. Other sites' extra pages come from "pages" in sites.json.
    today = dt.date.today().isoformat()
    urls = [(HUB, None), (HUB + "updates.html", today)]
    for s in sites:
        if s["live"]:
            base = f"https://{s['host']}.etworks.xyz/"
            urls += [(base, None)] + [(base + path, None) for path in s.get("pages", [])]
            # a project's other etworks.xyz sites (MNH's dashboard), with the pages listed on the link
            for link in s.get("links", []):
                if link.get("pages") is not None and link["url"].startswith("https://") and link["url"].split("/")[2].endswith(".etworks.xyz"):
                    urls += [(link["url"], None)] + [(link["url"] + path, None) for path in link["pages"]]
    body = "".join(f"  <url><loc>{u}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>\n" for u, d in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n'


ROBOTS = ("User-agent: *\nAllow: /\n\nSitemap: https://etworks.xyz/sitemap.xml\nSitemap: https://maddie.etworks.xyz/sitemap.xml\n"
          "Sitemap: https://dash.mnh.etworks.xyz/sitemap.xml\n")


def main():
    sites = json.loads((ROOT / "sites.json").read_text(encoding="utf-8"))["sites"]
    for s in sites:
        assert s["host"].isalnum() and s["now"].startswith("https://"), s
        assert all(not p.startswith("/") and "://" not in p for p in s.get("pages", [])), s
        assert all(not p.startswith("/") and "://" not in p for l in s.get("links", []) for p in l.get("pages", [])), s
    out = {"index.html": page(sites), "robots.txt": ROBOTS}
    check = "--check" in sys.argv
    stale = []
    for name, text in out.items():
        p = ROOT / name
        if check:
            if not p.exists() or p.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            p.write_text(text, encoding="utf-8")
    # the sitemap carries today's date, so CI only checks that it lists the right addresses
    sm = sitemap(sites)
    if check:
        def locs(t): return [l.split("<loc>")[1].split("</loc>")[0] for l in t.splitlines() if "<loc>" in l]
        if locs((ROOT / "sitemap.xml").read_text(encoding="utf-8")) != locs(sm):
            stale.append("sitemap.xml")
        if stale:
            sys.exit("Out of date, run python3 tools/build.py: " + ", ".join(stale))
        print("Up to date.")
    else:
        (ROOT / "sitemap.xml").write_text(sm, encoding="utf-8")
        print(f"Built index.html, sitemap.xml and robots.txt: {len(sites)} sites, {sum(s['live'] for s in sites)} live.")


if __name__ == "__main__":
    main()
