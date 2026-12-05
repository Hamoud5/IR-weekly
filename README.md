# IR Weekly

A weekly brief in body and vascular interventional radiology, published as a static website.

## Adding an issue

1. Create `src/issues/YYYY-MM-DD.html` (the Saturday of issue). Its first line is the metadata:
   `<!--meta {"n": 2, "date": "2026-12-12", "week": "6 to 12 December 2026", "headline": "...", "summary": "..."} -->`
   The rest is the issue's HTML, in the same structure as the previous issue. Write `%ROOT%` before links to this site's own pages.
2. Run `python3 build.py`. It rebuilds `docs/`: home page (latest issue), one page per issue, archive, about, RSS feed.
3. Commit and push. GitHub Pages serves the `docs/` folder.

## Settings

`site.json` holds the title, tagline and description. Once the site has its own address:

- set `"url"` to the full address, e.g. `"https://irweekly.com"` (used for RSS links, sitemap and canonical links);
- set `"domain"` to the bare domain, e.g. `"irweekly.com"` (written to `docs/CNAME` for GitHub Pages).

## Files

- `src/issues/`: one file per issue, the source of truth
- `src/about.html`: the About page
- `assets/site.css`: all styling
- `build.py`: the generator, standard-library Python 3 only
- `docs/`: generated output; don't edit by hand
