# readark — corporate website

Static site for **readark** (readark.eu), the trade name of Karaokur OÜ. Plain HTML + CSS + a few lines of JS. No build step, no framework. Deploys to any static host (GitHub Pages, Cloudflare Pages, Netlify, S3).

```
index.html                  Home: who we are, what we work on, principles, products, team, contact
products/annealx.html       Product summary → links to the AnnealX product site
products/battery-sentinel.html
products/juckbox.html
products/atlas.html         Atlas (served at atlas.readark.eu/, TR copy at atlas.readark.eu/tr/; readark.eu/products/atlas.html redirects there; links are root-relative /assets/ and absolute readark.eu): hero with the app window, a playable sample conversation, the day, devices, teams, trust, link to the pricing page `products/atlas-pricing.html` (early access, introductory price: Individual and Business, monthly, Atlas's own voice; prices excl. VAT written in the page, both languages, and must match the plans on sale in `PLANS` in the Atlas licensing service, `lisans_sunucu/hizmet.py`; phone calls are marked "Coming soon" on the product page). Sales are closed since 28 Dec 2026: both plan cards show "Coming soon" instead of a button and the "Buy Atlas" links say "Pricing". To open sales, revert the commit "Fiyatlar: satın alma kapalı"
assets/atlas-player.js      Atlas page: plays the sample conversation (assets/audio/atlas-ornek-*.m4a, fictional, Atlas voice) line by line
assets/img/atlas/           Atlas app screenshots (Mac window, phone), taken with sample data only
scripts/onizleme.py          Atlas page preview with all assets: python3 scripts/onizleme.py [OUTPUT_DIR] (default Atlas data folder onizleme/atlas-sade), then open atlas-*.html
privacy.html
tr/                         Turkish copies of the pages above (same names). Each page has an EN/TR switch in the nav and hreflang links
signature/index.html         Gmail signatures for both founders, with a Copy button (unlisted, noindex)
logo/readark-logo.png       Hosted logo for anything that wants a logo URL (invoices, directories): white wordmark on a black rounded tile, 2160×576
logo/readark-logo-transparent-white.png  Same canvas and placement, white wordmark on a transparent background
logo/readark-logo-transparent-black.png  Same canvas and placement, black wordmark on a transparent background (for white pages such as invoices)
assets/style.css            All styling. Palette is black + white only.
assets/site.js              Language (switch sets cookie atlas_lang=en|tr, shared with atlas.readark.eu via Domain=readark.eu; until it is set, a browser whose first language is Turkish is sent from English pages to Turkish ones, never TR→EN), nav state, mobile menu, scroll reveal
assets/img/                 Wordmarks (readark-white/black.png), logo mark (mark-white.png), favicon set (favicon-16/32, icon-192/512, apple-touch-icon), OG image (og.png, 1200×630 for LinkedIn), founder portraits, profile-1024.png (mail profile photo), mail-logo-tile.png (wordmark on a white rounded tile, used by the mail signature so it stays visible in dark mode)
```

## Placeholders to fill before launch

Company details (legal name Karaokur OÜ, registry code, address, LinkedIn links) and founder photos are in. Remaining items are marked with `PLACEHOLDER` comments in the HTML.

| Item | Where | Replace with |
|---|---|---|
| `https://annealx.readark.eu` | index.html contact, products/annealx.html | Final AnnealX product URL once readark.eu is switched to this site |
| Battery Sentinel / JuckBox CTAs | product pages | Point at their product sites when they exist |


## Editing content

- Every page exists twice: English at the root, Turkish under `tr/`. Change both. Whichever language is selected, the page is 100% in that language, not a single word in another (Ömer, 10 Dec 2026).
- `scripts/check_languages.py` enforces it and `scripts/deploy.sh` stops when it fails: missing copy, English words on a Turkish page or Turkish on an English one, or an English page whose text changed while its Turkish copy did not. After updating both, run `python3 scripts/check_languages.py --record` and commit `scripts/language-sync.json`.
- Product one-liners live in `index.html` under `#products`; longer summaries in each `products/*.html`.
- Section copy is plain HTML; the left column heading and the right column body are independent.
- Keep to black and white. Greys are `rgba(255,255,255,α)` tokens at the top of `style.css`.

## Deploy

**readark.eu** is served from the Contabo VPS (144.91.115.219), the same machine as JuckBox, in its own compartment:

- `/opt/readark` on the server: `docker-compose.yml` + `nginx.conf` (copies of `deploy/`), and `www/site/` with the files. Own compose project `readark`, container `readark-site`, own network `readark_default`, no published ports.
- `www/download/` next to `www/site/` holds the Atlas app downloads and update manifests (served at `/download/`). They are published from the Atlas repo, not from here; the site deploy never touches that folder.
- `/voice/` is proxied, and `/atlas/api/` (old address, installed apps and Paddle) is proxied to the Atlas voice and licensing containers on `readark_default` (see `deploy/nginx.conf`). Both are resolved per request, so the site still starts when they are down.
- JuckBox's Caddy container (owner of ports 80/443) is joined to `readark_default` and has a `readark.eu` block in `/opt/juckbox/Caddyfile`, plus the network in `/opt/juckbox/docker-compose.deploy.yml`. That is the only shared touch point; TLS comes from Caddy automatically.
- Ship a new version with `bash scripts/deploy.sh` (ships HEAD; pass a ref to ship something else). It uses `git archive`, so `.gitattributes` decides what goes: the signature page, its assets, README and deploy files stay out.
- DNS: `readark.eu` and `www.readark.eu` A records point at the VPS (Hostinger DNS, which also holds the Google Workspace MX records).

**GitHub Pages** (https://readarkou.github.io/readark-website/) still deploys on every push to `main` via `.github/workflows/pages.yml`. It hosts the full repo including `signature/`, which the mail signatures and the profile photo link to.

## Preview locally

```bash
python3 -m http.server 8080
```

Then open http://localhost:8080.
