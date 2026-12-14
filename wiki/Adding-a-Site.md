# Adding a site

1. Give the project's repository a Pages workflow that publishes its site, with a `CNAME` file containing `name.etworks.xyz`.
2. In the repository's **Settings > Pages**, choose **GitHub Actions** as the source.
3. At Namecheap, add a **CNAME record**: host `name`, value `edx-x11.github.io.`.
4. Back in **Settings > Pages**, type `name.etworks.xyz` as the custom domain. Tick **Enforce HTTPS** once the certificate is ready, which can take up to an hour.
5. Add the entry to `sites.json` with `"live": false`. Merge it, check the address works, then set `"live": true`.

Exception: the weather script's site stays on `github.io` only, because VRChat only trusts that domain for the weather data.
