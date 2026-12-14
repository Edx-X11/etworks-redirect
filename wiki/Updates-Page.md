# The Updates page

`tools/updates.py` asks GitHub for the releases of every repository in `sites.json` and writes `updates.html` and an Atom feed, `updates.xml`. The Pages workflow runs it on every push and every hour, so a new release appears within the hour with nobody touching it.

Projects release on their own when a new version reaches `main`, so the chain is: merge a version bump, the project publishes a release, and it's listed here within the hour.
