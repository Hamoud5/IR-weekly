#!/usr/bin/env python3
"""Build the IR Weekly static site.

Usage:  python3 build.py
Reads   site.json, assets/, src/about.html, src/issues/YYYY-MM-DD.html
Writes  docs/  (GitHub Pages serves this folder)

Each issue file starts with one line of metadata:
<!--meta {"n": 1, "date": "2026-12-05", "week": "...", "headline": "...", "summary": "..."} -->
followed by the issue's HTML. Write %ROOT% before any link to a page of this site.
"""
import datetime
import email.utils
import html
import json
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT = ROOT / "docs"
CFG = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
BASE = CFG.get("url", "").rstrip("/")
FONTS = ("https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,500;6..72,650"
         "&family=Public+Sans:wght@400;600;700&display=swap")
NAV = [("latest", "index.html", "Latest issue"), ("archive", "archive.html", "Archive"),
       ("about", "about.html", "About"), ("rss", "feed.xml", "RSS")]
esc = html.escape


def load_issues():
    issues = []
    for f in sorted((SRC / "issues").glob("*.html")):
        text = f.read_text(encoding="utf-8")
        m = re.match(r"\s*<!--meta\s*(\{.*?\})\s*-->", text, re.S)
        if not m:
            raise SystemExit(f"{f.name}: first line must be <!--meta {{...}} -->")
        meta = json.loads(m.group(1))
        meta["slug"] = f.stem
        meta["body"] = text[m.end():].strip()
        meta["day"] = datetime.date.fromisoformat(meta["date"])
        issues.append(meta)
    issues.sort(key=lambda i: i["date"], reverse=True)
    return issues


def long_date(d):
    return f"{d.day} {d.strftime('%B %Y')}"


def page(path, title, desc, body, active=""):
    depth = path.count("/")
    r = "../" * depth
    nav = "".join(
        '<a href="{}{}"{}>{}</a>'.format(r, href, ' aria-current="page"' if key == active else "", name)
        for key, href, name in NAV)
    full_title = CFG["title"] if path == "index.html" else f"{title} | {CFG['title']}"
    canon = f'<link rel="canonical" href="{BASE}/{path}">\n<meta property="og:url" content="{BASE}/{path}">\n' if BASE else ""
    body = body.replace("%ROOT%", r)
    out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
{canon}<link rel="alternate" type="application/rss+xml" title="{esc(CFG['title'])}" href="{r}feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{FONTS}" rel="stylesheet">
<link href="{r}assets/site.css" rel="stylesheet">
</head>
<body>
<header class="mast band"><div class="wrap">
<div><a class="logo" href="{r}index.html">{esc(CFG['title'])}</a><span class="tagline">{esc(CFG['tagline'])}</span></div>
<nav aria-label="Site">{nav}</nav>
</div></header>
{body}
<footer class="band site-foot"><div class="wrap">
<p class="small"><b>For healthcare professionals.</b> IR Weekly summarises published reports, regulatory notices and conference presentations. It is not medical advice. Conference results are preliminary and not peer reviewed; check the primary source before changing practice.</p>
<p class="small">Compiled with AI assistance and reviewed by the editor before publication. <a href="{r}about.html">How each issue is made</a>, or follow by <a href="{r}feed.xml">RSS</a>.</p>
</div></footer>
</body>
</html>
"""
    dest = OUT / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out, encoding="utf-8")


def issue_rows(issues):
    return "".join(
        f'<a class="row" href="%ROOT%issues/{i["slug"]}.html"><span class="dt">{i["day"].day} {i["day"].strftime("%b")}'
        f'<small>{i["day"].year}</small></span><span class="tag evidence">Issue {i["n"]}</span>'
        f'<span class="hl">{esc(i["headline"])}<span class="sum">{esc(i["summary"])}</span></span></a>'
        for i in issues)


def build():
    issues = load_issues()
    if not issues:
        raise SystemExit("no issues in src/issues")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    if CFG.get("domain"):
        (OUT / "CNAME").write_text(CFG["domain"] + "\n", encoding="utf-8")

    for k, i in enumerate(issues):
        newer = issues[k - 1] if k > 0 else None
        older = issues[k + 1] if k + 1 < len(issues) else None
        pager = '<nav class="band" aria-label="Issues"><div class="wrap pager">'
        pager += f'<a href="%ROOT%issues/{older["slug"]}.html">Previous: issue {older["n"]}</a>' if older else "<span></span>"
        pager += '<a href="%ROOT%archive.html">All issues</a>'
        pager += f'<a href="%ROOT%issues/{newer["slug"]}.html">Next: issue {newer["n"]}</a>' if newer else "<span></span>"
        pager += "</div></nav>"
        body = f'<main id="issue-{i["slug"]}">\n{i["body"]}\n</main>\n{pager}'
        page(f"issues/{i['slug']}.html", f"Issue {i['n']}, {long_date(i['day'])}", i["summary"], body)

    latest, rest = issues[0], issues[1:]
    earlier = (f'<div class="glance">{issue_rows(rest[:8])}</div>' if rest
               else '<p class="small">This is the first issue. Every issue keeps its own page in the archive.</p>')
    home = (f'<main id="issue-{latest["slug"]}">\n{latest["body"]}\n</main>\n'
            '<section class="band" id="earlier"><div class="wrap sec"><header><h2>Earlier issues</h2>'
            '<p><a href="%ROOT%archive.html">Full archive</a> or <a href="%ROOT%feed.xml">RSS</a>.</p></header>'
            f'<div>{earlier}</div></div></section>')
    page("index.html", CFG["title"], CFG["description"], home, "latest")

    arch = ('<main><div class="band"><div class="wrap"><h1>Archive</h1>'
            f'<p class="lead">Every issue of {esc(CFG["title"])}, newest first. {len(issues)} so far.</p>'
            f'<div class="glance">{issue_rows(issues)}</div></div></div></main>')
    page("archive.html", "Archive", f"Every issue of {CFG['title']}.", arch, "archive")

    about = (SRC / "about.html").read_text(encoding="utf-8")
    page("about.html", "About", f"What {CFG['title']} covers and how each issue is made.", about, "about")

    link = (BASE + "/") if BASE else ""
    items = "".join(
        f"<item><title>{esc('Issue %d: %s' % (i['n'], i['headline']))}</title>"
        f"<link>{link}issues/{i['slug']}.html</link><guid>{link}issues/{i['slug']}.html</guid>"
        f"<pubDate>{email.utils.format_datetime(datetime.datetime(i['day'].year, i['day'].month, i['day'].day, 3, 45, tzinfo=datetime.timezone.utc))}</pubDate>"
        f"<description>{esc(i['summary'])}</description></item>\n"
        for i in issues[:30])
    feed = (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>\n'
            f"<title>{esc(CFG['title'])}</title><link>{link or './'}</link>"
            f"<description>{esc(CFG['description'])}</description><language>en</language>\n{items}</channel></rss>\n")
    (OUT / "feed.xml").write_text(feed, encoding="utf-8")

    if BASE:
        urls = ["index.html", "archive.html", "about.html"] + [f"issues/{i['slug']}.html" for i in issues]
        (OUT / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url><loc>{BASE}/{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")

    print(f"Built {len(issues)} issue(s) into {OUT}")


if __name__ == "__main__":
    build()
