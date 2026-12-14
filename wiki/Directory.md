# The directory

`sites.json` is the only file to edit. `tools/build.py` turns it into `index.html`, `sitemap.xml`, `robots.txt` and the schema.org data search engines read. CI fails if those are out of date, so run `python3 tools/build.py` and commit them together.

Each entry has:

| Field | Meaning |
|---|---|
| `host` | The subdomain: `seeds` becomes `seeds.etworks.xyz`. |
| `name`, `kind`, `summary` | What the card shows. `kind` picks the category (Minecraft, VRChat, Command line, Web app, Game...). |
| `live` | `true` once the subdomain works. Until then the card links to `now`. |
| `now` | Where the site lives today, usually `https://edx-x11.github.io/<repo>/`. |
| `repo` | The GitHub repository, used by the Updates page. |
| `pages` | Extra pages to list in the sitemap. |
