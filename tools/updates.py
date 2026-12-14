#!/usr/bin/env python3
# Builds etworks.xyz/updates.html and updates.xml: every release of every project, newest first.
"""python3 tools/updates.py [--from FILE] [--out DIR]

Asks GitHub for the releases of every repository in sites.json and writes updates.html (a page) and updates.xml
(an Atom feed people can subscribe to). The Pages workflow runs it every hour, so a new release appears within the
hour. Set GITHUB_TOKEN to avoid GitHub's rate limit. --from reads a saved JSON list of releases instead (for testing);
--save FILE writes what was fetched.

If GitHub can't be reached for a repository, the build stops, so a page with projects missing is never published:
the last good one stays up.
"""
import datetime as dt, html, json, os, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HUB = "https://etworks.xyz/"
PER_REPO = 30
SHOWN = 80


def esc(s):
    return html.escape(str(s), quote=True)


def fetch(repo):
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases?per_page={PER_REPO}",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "etworks.xyz updates"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


INSTALLISH = re.compile(r"download|install|unzip|double-click|sha256|checksum|licen[cs]e|full changelog|\.(jar|zip|exe|msi|dmg|deb|snap|flatpak|appimage|xpi|tgz|unitypackage)\b|java is included", re.I)
CHANGES = re.compile(r"new|change|fix|highlight|improve|added", re.I)


def clean(t):
    t = re.sub(r"\s+by @[\w-]+ in https?://\S+", "", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    return re.sub(r"[*_`]+", "", t).strip()


def summary(body):
    """A short plain-text summary of the release notes: what changed if the notes say, else their opening paragraph.
    Download tables and install instructions are skipped; if nothing is left, there's no summary."""
    sections, cur, in_code = [], {"head": "", "blocks": []}, False
    block = None
    for raw in (body or "").replace("\r", "").split("\n"):
        line = raw.strip()
        if line.startswith("```"):
            in_code = not in_code; block = None; continue
        if in_code:
            continue
        m = re.match(r"^#{1,6}\s+(.*)", line) or re.match(r"^\*\*([^*]+?):?\*\*:?$", line)
        if m:
            sections.append(cur); cur = {"head": m.group(1), "blocks": []}; block = None; continue
        if not line or line.startswith(("|", "<", ">", "!", "---", "***")):
            block = None; continue
        bullet = re.match(r"^([-*+]|\d+\.)\s+(.*)", line)
        kind = "list" if bullet else "para"
        text = bullet.group(2) if bullet else line
        if block is None or block["kind"] != kind:
            block = {"kind": kind, "lines": []}; cur["blocks"].append(block)
        block["lines"].append(text)
    sections.append(cur)
    usable = [s for s in sections if not INSTALLISH.search(s["head"])]
    ordered = [s for s in usable if CHANGES.search(s["head"])] + [s for s in usable if not CHANGES.search(s["head"])]
    for sec in ordered:
        blocks = sec["blocks"]
        for i, b in enumerate(blocks):
            if b["kind"] == "para":
                text = clean(" ".join(b["lines"]))
                if INSTALLISH.search(text) or len(text) < 12 or (text.endswith(":") and not (i + 1 < len(blocks) and blocks[i + 1]["kind"] == "list")):
                    continue
                if text.endswith(":") and i + 1 < len(blocks) and blocks[i + 1]["kind"] == "list":
                    text += " " + "; ".join(clean(x) for x in blocks[i + 1]["lines"][:3])
            else:
                items = [clean(x) for x in b["lines"] if not INSTALLISH.search(x)]
                items = [x for x in items if x and not x.endswith(":")][:3]
                if not items:
                    continue
                text = "; ".join(items)
            return text if len(text) <= 240 else text[:237].rsplit(" ", 1)[0] + "…"
    return ""


def collect(sites, raw):
    out = []
    for s in sites:
        for r in raw.get(s["repo"], []):
            if r.get("draft") or not r.get("published_at"):
                continue
            out.append({
                "project": s["name"], "host": s["host"], "live": s["live"], "home": f"https://{s['host']}.etworks.xyz/" if s["live"] else s["now"],
                "repo": s["repo"], "tag": r["tag_name"], "name": (r.get("name") or r["tag_name"]).strip(), "url": r["html_url"],
                "date": r["published_at"], "pre": bool(r.get("prerelease")), "summary": summary(r.get("body")),
            })
    out.sort(key=lambda x: x["date"], reverse=True)
    return out


def nice(d):
    t = dt.datetime.fromisoformat(d.replace("Z", "+00:00"))
    return f"{t.day} {t:%B %Y}", t


def title_of(r):
    """Project name and version, e.g. "EDX Quill 1.0.12" or "VideoRBI 1.0.0-Dreich"."""
    ver = re.compile(r"\d+(?:\.\d+)+(?:-[A-Za-z][\w.]*)?")
    m = ver.search(r["name"]) or ver.search(r["tag"])
    if m:
        return f"{r['project']} {m.group(0)}"
    return f"{r['project']}: {r['name']}"


def ld(rels):
    """Structured data: a collection page listing the releases, with breadcrumbs back to the hub."""
    items = [{"@type": "ListItem", "position": i + 1, "item": {k: v for k, v in {
        "@type": "SoftwareApplication", "name": r["project"], "softwareVersion": re.sub(r"^\D+", "", r["tag"]) or r["tag"],
        "datePublished": r["date"][:10], "url": r["url"], "applicationCategory": "DeveloperApplication",
        **({"releaseNotes": r["summary"]} if r["summary"] else {}),
        "isPartOf": {"@id": f"https://{r['host']}.etworks.xyz/#app"} if r["live"] and r["host"] not in ("maddie", "vpm") else None,
        "author": {"@id": "https://maddie.etworks.xyz/#me"}}.items() if v is not None}} for i, r in enumerate(rels[:30])]
    graph = [
        {"@type": "CollectionPage", "@id": HUB + "updates.html", "url": HUB + "updates.html", "name": "Updates: every release from etworks.xyz",
         "description": "Every release of every project by Maddie/Matta (E_DX), newest first.", "inLanguage": "en-GB",
         "isPartOf": {"@id": HUB + "#site"}, "dateModified": rels[0]["date"] if rels else None,
         "mainEntity": {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": items}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "etworks.xyz", "item": HUB},
            {"@type": "ListItem", "position": 2, "name": "Updates", "item": HUB + "updates.html"}]},
    ]
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")


def page(rels, n_projects):
    months, rows = {}, []
    for r in rels[:SHOWN]:
        day, t = nice(r["date"])
        months.setdefault(f"{t:%B %Y}", []).append((r, day, t))
    for month, items in months.items():
        rows.append(f'  <li class="month"><h2>{esc(month)}</h2>\n  <ol class="rel">')
        for r, day, t in items:
            pre = ' <span class="pre">Pre-release</span>' if r["pre"] else ""
            summ = f'<p>{esc(r["summary"])}</p>' if r["summary"] else ""
            rows.append(
                f'    <li><time datetime="{esc(r["date"])}">{esc(day)}</time>'
                f'<div><h3><a href="{esc(r["url"])}">{esc(title_of(r))}</a>{pre}</h3>{summ}'
                f'<p class="rel-links"><a href="{esc(r["home"])}">{esc(r["project"])}</a><a href="{esc(r["url"])}">Release notes and downloads</a></p></div></li>')
        rows.append("  </ol></li>")
    latest = {}
    for r in rels:
        latest.setdefault(r["project"], r)
    chips = "".join(f'<li><a href="{esc(r["url"])}"><b>{esc(p)}</b><span>{esc(r["tag"])}</span></a></li>' for p, r in latest.items())
    now = dt.datetime.now(dt.timezone.utc)
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; font-src 'self'; style-src 'self'; script-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Updates: every release from etworks.xyz</title>
<meta name="description" content="Every release of every project by Maddie/Matta (E_DX), newest first: EDX Quill, VideoRBI, RBI Archive, EDX Live Weather, E_DX Rose and more.">
<meta name="theme-color" content="#160c12" media="(prefers-color-scheme: dark)">
<meta name="theme-color" content="#fbf4f5" media="(prefers-color-scheme: light)">
<link rel="canonical" href="{HUB}updates.html">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<link rel="alternate" type="application/atom+xml" title="etworks.xyz updates" href="{HUB}updates.xml">
<link rel="icon" href="/favicon.png">
<link rel="stylesheet" href="/styles.css">
<link rel="stylesheet" href="/edx-load.css">
<script src="/edx-load.js"></script>
<script src="/theme.js"></script>
<meta property="og:type" content="website">
<meta property="og:site_name" content="etworks.xyz">
<meta property="og:title" content="Updates from etworks.xyz">
<meta property="og:description" content="Every release of every project by Maddie/Matta (E_DX), newest first.">
<meta property="og:url" content="{HUB}updates.html">
<meta property="og:locale" content="en_GB">
<meta property="og:image" content="{HUB}og-updates.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Updates from etworks.xyz: every release of every project">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">
{ld(rels)}
</script>
</head>
<body>
<div class="edx-load follow-scheme" aria-hidden="true"><img src="/edx-logo.png" width="112" height="112" alt=""><p>Updates<span>etworks.xyz</span></p><b><i></i></b></div>
<button class="theme-toggle" type="button" hidden aria-label="Switch to the light theme"><svg class="moon" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg><svg class="sun" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></button>
<a class="skip" href="#releases">Skip to the releases</a>
<header class="hero">
  <a href="/"><img class="moon" src="/logo.png" width="96" height="96" alt="etworks.xyz home"></a>
  <div>
    <h1>Updates</h1>
    <p class="lede">Every release of every project on <a href="/">etworks.xyz</a>, newest first. This page checks GitHub every hour,
      so a new release shows up here on its own.</p>
    <nav class="quick" aria-label="On this page">
      <a href="#releases">Releases</a><a href="/updates.xml">Subscribe (Atom feed)</a><a href="/">All projects</a>
    </nav>
  </div>
</header>

<main>
<section class="latest" aria-labelledby="latest-h">
  <h2 id="latest-h">Latest version of each</h2>
  <ul class="chips">{chips}</ul>
</section>

<section id="releases" class="updates" aria-label="Releases">
  <ol class="months">
{chr(10).join(rows)}
  </ol>
  <p class="small">{len(rels)} releases across {n_projects} projects{f", showing the newest {SHOWN}" if len(rels) > SHOWN else ""}.
    Checked <time datetime="{now:%Y-%m-%dT%H:%MZ}">{now.day} {now:%B %Y at %H:%M} UTC</time>.</p>
</section>
</main>

<footer class="foot">
  <p>etworks.xyz is run by Maddie/Matta (E_DX) in Glasgow, Scotland.</p>
  <p class="links"><a href="/">All projects</a><a href="/updates.xml">Atom feed</a><a href="mailto:matt@etworks.xyz">matt@etworks.xyz</a><a href="https://github.com/Edx-X11">GitHub</a></p>
  <p class="copy">© 2026 <a href="https://maddie.etworks.xyz/">Maddie/Matta (E_DX)</a>. Each project's code is under the licence in its repository.</p>
</footer>
</body>
</html>
"""


def feed(rels):
    def x(s):
        return html.escape(str(s), quote=False)
    updated = rels[0]["date"] if rels else dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entries = "".join(
        f"""  <entry>
    <title>{x(title_of(r))}</title>
    <link href="{x(r['url'])}"/>
    <id>{x(r['url'])}</id>
    <updated>{x(r['date'])}</updated>
    <summary>{x(r['summary'] or r['name'])}</summary>
    <category term="{x(r['project'])}"/>
  </entry>
""" for r in rels[:50])
    return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>etworks.xyz updates</title>
  <subtitle>Every release of every project by Maddie/Matta (E_DX).</subtitle>
  <link href="{HUB}updates.xml" rel="self"/>
  <link href="{HUB}updates.html"/>
  <id>{HUB}updates.xml</id>
  <updated>{updated}</updated>
  <author><name>Maddie/Matta (E_DX)</name><email>matt@etworks.xyz</email></author>
{entries}</feed>
"""


def main():
    sites = json.loads((ROOT / "sites.json").read_text(encoding="utf-8"))["sites"]
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT
    if "--from" in sys.argv:
        raw = json.loads(Path(sys.argv[sys.argv.index("--from") + 1]).read_text(encoding="utf-8"))
    else:
        raw = {}
        for s in sites:
            if s["repo"] not in raw:
                try:
                    raw[s["repo"]] = fetch(s["repo"])
                except Exception as e:
                    sys.exit(f"Couldn't read the releases of {s['repo']} ({e}): not publishing a page with it missing")
    if "--save" in sys.argv:
        Path(sys.argv[sys.argv.index("--save") + 1]).write_text(json.dumps(raw), encoding="utf-8")
    rels = collect(sites, raw)
    n = len({r["project"] for r in rels})
    out.mkdir(parents=True, exist_ok=True)
    (out / "updates.html").write_text(page(rels, n), encoding="utf-8")
    (out / "updates.xml").write_text(feed(rels), encoding="utf-8")
    print(f"Built updates.html and updates.xml: {len(rels)} releases from {n} projects.")


if __name__ == "__main__":
    main()
