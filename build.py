#!/usr/bin/env python3
"""Builds tansytracker.com: src/pages/*.md -> <path>/index.html, plus sitemap.xml and robots.txt.

    python3 build.py            # writes the site into the repo root
    python3 build.py --check    # fails if the built files are not up to date

Each page is a small Markdown file with a header block:

    title: Hot flash tracker — Tansy
    description: ...
    path: hot-flash-tracker/
    kind: guide            # optional: guide | article (adds Article markup and a date line)
    updated: 2026-10-15    # optional, shown on guides and articles, used in the sitemap
    campaign: site-hot-flash       # optional, the App Store campaign name when the path is too long
    ---
    # Heading
    Paragraph with **bold** and [links](/privacy/).
    - list item

Only what the pages use is supported: #/## headings, paragraphs, "- " lists,
**bold**, [text](url). Everything else is escaped, never interpreted.
Links are root-relative: the site lives at the domain root.
"""
import datetime
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
PAGES = ROOT / "src" / "pages"
SITE_NAME = "Tansy"
SITE_URL = "https://tansytracker.com/"
APP_ID = "6822306882"
APP_STORE_URL = f"https://apps.apple.com/us/app/tansy-menopause-tracker/id{APP_ID}"
# App Store Connect campaign links: Analytics > Acquisition > Campaigns shows installs per `ct`.
# `pt` is the developer account's provider id. A campaign name is at most 30 characters.
CAMPAIGN_PROVIDER = "129329630"


def campaign(meta: dict) -> str:
    """One campaign per page, so App Analytics can tell which page sent the visitor."""
    name = meta.get("campaign") or "site-" + (meta["path"].strip("/") or "home")
    if len(name) > 30:
        raise ValueError(f"campaign name over 30 characters: {name}")
    # No mt=8: the App Store redirects to drop it and keeps pt and ct.
    return f"pt={CAMPAIGN_PROVIDER}&ct={name}"

NAV = [("Home", ""), ("Guides", "guides/"), ("About", "about/"), ("Privacy Policy", "privacy/"), ("Support", "support/")]

GUIDES = [
    ("A hot flash tracker that takes one tap", "hot-flash-tracker/",
     "A count for each day, nights kept apart, and the hours they gather around."),
    ("A perimenopause symptom diary for irregular months", "perimenopause-symptom-diary/",
     "A check-in that takes seconds, periods however they come, HRT and dose changes."),
    ("A menopause symptom checklist to take to your doctor", "menopause-symptom-checklist-for-doctor/",
     "The Greene Climacteric Scale, with a free printable copy."),
]


def app_store_button(extra: str = "") -> str:
    return f'<a class="button{extra}" href="{APP_STORE_URL}">Download on the App Store</a>'


def phone(name: str, alt: str, lazy: bool = True) -> str:
    return (f'<figure class="phone"><img src="/img/{name}.jpg" width="640" height="1391" '
            f'alt="{html.escape(alt)}"{" loading=" + chr(34) + "lazy" + chr(34) if lazy else ""}></figure>')


def home() -> str:
    rows = "\n".join(
        f'    <li><a href="/{path}">{title}</a><span>{what}</span></li>' for title, path, what in GUIDES)
    hours = "".join(f'<i data-h="{h}" style="--n:{n}"></i>' for h, n in enumerate(HOURS))
    return f"""<section class="wrap hero">
  <div>
    <h1>A diary for perimenopause and menopause.</h1>
    <p class="lede">Tansy is an iPhone app: one tap per hot flash, periods and HRT dates on one calendar, and a printed summary to take to your next appointment.</p>
    <p class="act"><a class="button" href="{APP_STORE_URL}">Download on the App Store</a><span class="small">Free. No account, no sign-up.</span></p>
  </div>
  {phone("1-today", "Tansy's Today screen: overall wellbeing from 1 to 5, a Hot flash button with today's count, the period section and a list of symptoms", lazy=False)}
</section>

<section class="try" aria-labelledby="q">
  <div class="wrap">
    <div>
      <h2 id="q">One tap per hot flash</h2>
      <p class="intro">Press the button when one starts and Tansy notes the time. Try it here. Nothing you tap on this page is saved or sent.</p>
      <div class="tap">
        <button type="button" class="flash" id="flash">Hot flash</button>
        <p class="count" aria-hidden="true"><strong id="count">0</strong> today</p>
      </div>
      <p class="say" id="say" aria-live="polite">Tap the button to see what one entry looks like.</p>
    </div>
    <aside class="hours" aria-label="Example chart: hot flashes by hour of day">
      <h3>By hour of day <span>example</span></h3>
      <div class="bars" id="bars" aria-hidden="true">{hours}</div>
      <p class="axis" aria-hidden="true"><span>12 AM</span><span>6 AM</span><span>12 PM</span><span>6 PM</span></p>
      <p class="small">Tansy draws this from the times it noted. Your tap lands in the current hour.</p>
    </aside>
  </div>
</section>

<section class="wrap features" aria-labelledby="f-title">
  <h2 id="f-title">Keep the dates, see the hours, take paper to the appointment.</h2>

  <div class="row">
    {phone("4-calendar", "Tansy's Calendar screen: a month with wellbeing shades, hot flash dots, a period and markers for the HRT start and a dose change")}
    <div>
      <h3>Periods, hot flashes and HRT dates on one calendar</h3>
      <p>Mark a period whenever it arrives, however irregular. Record each HRT dose change on the day it happened. Tansy never asks for a last-period date and never predicts the next one.</p>
      <p class="tag">Free</p>
    </div>
  </div>

  <div class="row flip">
    {phone("5-hours", "Tansy's Trends screen: hot flashes per day split into day and night, with sleep hours drawn beside them, and a chart of hot flashes by hour of day")}
    <div>
      <h3>See when they come, next to how you slept</h3>
      <p>Hot flashes per day, with the night ones kept apart, and the hours they gather around. If you use Apple Health, sleep and heart-rate variability can be drawn next to them.</p>
      <p class="tag">Health values in charts: Pro</p>
    </div>
  </div>

  <div class="row">
    {phone("8-report-preview", "Tansy's Report screen: a preview of the printable report for a doctor")}
    <div>
      <h3>Paper for the appointment</h3>
      <p>A PDF made for a doctor: how many hot flashes, which symptoms and when, your HRT history, and the Greene Climacteric Scale. Tansy fills in that questionnaire from your diary, and you check every answer before it is printed.</p>
      <p class="tag">Pro</p>
    </div>
  </div>
</section>

<section class="price" aria-labelledby="p-title">
  <div class="wrap">
    <h2 id="p-title">Free to track. Pro when you need the report.</h2>
    <div class="plans">
      <div>
        <h3>Free</h3>
        <p class="soft">Free, and stays free.</p>
        <ul><li>Hot flash log and the daily check-in</li><li>Periods, HRT and dose changes</li><li>Calendar and 30-day charts</li><li>Apple Health connection</li><li>Export to CSV</li></ul>
      </div>
      <div>
        <h3>Tansy Pro</h3>
        <p class="soft">Monthly, yearly or a one-time purchase. Prices are shown in the App Store.</p>
        <ul><li>The doctor report with the Greene Climacteric Scale</li><li>90-day charts</li><li>Apple Health values in the charts</li></ul>
        <p class="small">Subscribing for a month before an appointment and cancelling afterwards is a perfectly good way to use it.</p>
      </div>
    </div>
  </div>
</section>

<section class="wrap cond" aria-labelledby="c-title">
  <h2 id="c-title">Guides</h2>
  <ul class="guide-list">
{rows}
  </ul>
</section>

<section class="wrap faq" aria-labelledby="q-title">
  <h2 id="q-title">Questions</h2>
  <details><summary>Do I need an account?</summary><p>No. There is nothing to sign up for. Your diary is kept on your iPhone and nowhere else.</p></details>
  <details><summary>What data does Tansy collect?</summary><p>None. The App Store privacy label reads "Data Not Collected".</p></details>
  <details><summary>What if I miss days?</summary><p>A day without an entry stays blank. It is never counted as "no symptoms", and past days can be filled in later. There are no streaks.</p></details>
  <details><summary>Does Tansy predict my next period?</summary><p>No. Tansy never asks for a last-period date and never predicts the next one. A long gap is shown as a fact.</p></details>
  <details><summary>Do I need Apple Health?</summary><p>No. The Health connection is optional and can be switched off at any time.</p></details>
  <details><summary>Does Tansy give medical advice?</summary><p>No. Tansy keeps a record of what you enter. It is not a medical device, and questions about your health and treatment belong with your clinician.</p></details>
  <details><summary>Which phones does it run on?</summary><p>iPhone with iOS 17 or later.</p></details>
</section>

<section class="close" aria-labelledby="e-title">
  <div class="wrap">
    <h2 id="e-title">Start with one tap.</h2>
    <a class="button" href="{APP_STORE_URL}">Download on the App Store</a>
  </div>
</section>
<script src="/home.js" defer></script>
"""


# Example data for the home page chart, hours 0-23.
HOURS = [2, 7, 9, 9, 5, 1, 0, 7, 5, 5, 6, 5, 2, 6, 2, 4, 3, 5, 6, 6, 7, 3, 1, 6]


def related(meta: dict, pages: list[dict]) -> str:
    """The other guides, so no page is a dead end."""
    others = [m for m in pages if m.get("kind") and m["path"] != meta["path"]]
    if not others:
        return ""
    rows = "\n".join(f'<li><a href="/{m["path"]}">{html.escape(m["heading"])}</a></li>'
                     for m in sorted(others, key=lambda m: m["path"]))
    return (f'<nav class="related" aria-labelledby="related-title">\n'
            f'<h2 id="related-title">More reading</h2>\n<ul>\n{rows}\n</ul>\n</nav>')


def strip() -> str:
    """One line about the app, placed mid-article. The full block stays at the end."""
    return ('<aside class="strip" aria-label="About Tansy">'
            '<p>Tansy is a free iPhone diary for perimenopause and menopause. No account, and what you log stays on your phone.</p>'
            f'<a href="{APP_STORE_URL}">Get the app</a></aside>')


def cta(meta: dict) -> str:
    return f"""<aside class="cta" aria-label="Get Tansy">
<img src="/img/icon.png" width="64" height="64" alt="">
<div>
<p class="cta-title">Tansy: Menopause Tracker</p>
<p>One tap per hot flash. No account, and your diary stays on your iPhone.</p>
{app_store_button(" button-small")}
</div>
</aside>"""


def inline(text: str) -> str:
    escaped = html.escape(text, quote=False)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
                  lambda m: f'<a href="{html.escape(m.group(2))}">{m.group(1)}</a>', escaped)


def body(markdown: str) -> str:
    out, paragraph, items = [], [], []

    def flush():
        if paragraph:
            out.append(f"<p>{inline(' '.join(paragraph))}</p>")
            paragraph.clear()
        if items:
            out.append("<ul>\n" + "\n".join(f"<li>{inline(i)}</li>" for i in items) + "\n</ul>")
            items.clear()

    for line in markdown.splitlines():
        stripped = line.strip()
        if not stripped:
            flush()
        elif stripped.startswith("## "):
            flush(); out.append(f"<h2>{inline(stripped[3:])}</h2>")
        elif stripped.startswith("# "):
            flush(); out.append(f"<h1>{inline(stripped[2:])}</h1>")
        elif stripped.startswith("- "):
            if paragraph:
                flush()
            items.append(stripped[2:])
        else:
            if items:
                flush()
            paragraph.append(stripped)
    flush()
    return "\n".join(out)


def json_ld(data: dict) -> str:
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{text}\n</script>\n'


def structured_data(meta: dict, url: str) -> str:
    if meta["path"] == "":
        return json_ld({
            "@context": "https://schema.org", "@type": "MobileApplication",
            "name": "Tansy: Menopause Tracker", "operatingSystem": "iOS",
            "applicationCategory": "HealthApplication", "url": SITE_URL,
            "downloadUrl": APP_STORE_URL, "description": meta["description"],
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        })
    if meta.get("kind") in ("guide", "article"):
        return json_ld({
            "@context": "https://schema.org", "@type": "Article",
            "headline": meta["heading"], "description": meta["description"],
            "mainEntityOfPage": url, "dateModified": meta["updated"],
            "author": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL + "about/"},
            "publisher": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL},
        })
    return ""


def dateline(meta: dict) -> str:
    if meta.get("kind") not in ("guide", "article"):
        return ""
    day = datetime.date.fromisoformat(meta["updated"])
    return f'<p class="small">By <a href="/about/">{SITE_NAME}</a>. Updated <time datetime="{day.isoformat()}">{day:%B} {day.day}, {day.year}</time></p>\n'


def page(meta: dict, markdown: str, pages: list[dict]) -> str:
    is_404 = meta["path"] == "404"
    is_home = meta["path"] == ""
    kind = meta.get("kind")
    url = SITE_URL + ("" if is_404 else meta["path"])
    if is_home:
        content = home()
    else:
        content = body(markdown)
        # The date line goes right under the page heading.
        content = re.sub(r"(</h1>\n)", lambda m: m.group(1) + dateline(meta), content, count=1)
        if kind:
            # Back to the index above the heading, the app line before the third section.
            content = '<p class="crumb"><a href="/guides/">Guides</a></p>\n' + content
            parts = content.split("<h2>")
            if len(parts) > 4:
                content = "<h2>".join(parts[:3]) + strip() + "\n<h2>" + "<h2>".join(parts[3:])
        content = f'<article class="prose">\n{content}\n</article>'
        if kind:
            content += "\n" + related(meta, pages) + "\n" + cta(meta)
    nav = "\n".join(f'<li><a href="/{p}">{name}</a></li>' for name, p in NAV)
    seo = "" if is_404 else (
        f'<link rel="canonical" href="{url}">\n'
        f'<meta property="og:type" content="{"article" if kind else "website"}">\n'
        f'<meta property="og:site_name" content="{SITE_NAME}">\n'
        f'<meta property="og:title" content="{html.escape(meta["title"])}">\n'
        f'<meta property="og:description" content="{html.escape(meta["description"])}">\n'
        f'<meta property="og:url" content="{url}">\n'
        f'<meta property="og:image" content="{SITE_URL}img/1-today.jpg">\n'
        f'<meta name="apple-itunes-app" content="app-id={APP_ID}, affiliate-data={html.escape(campaign(meta))}">\n'
        + structured_data(meta, url))
    robots = '<meta name="robots" content="noindex">\n' if is_404 else ""
    if not meta["path"]:
        # Google Search Console ownership; keep it, or the property stops being verified.
        robots += '<meta name="google-site-verification" content="Uw670MFKPaKQikjZ2Mo2IAdykJ02PhXR8Rcy3SjI5S0">\n'

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#FBF6EF" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1C1715" media="(prefers-color-scheme: dark)">
<meta name="description" content="{html.escape(meta['description'])}">
{robots}<title>{html.escape(meta['title'])}</title>
{seo}<link rel="icon" href="/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Next:wght@400;600;700&display=swap">
<link rel="stylesheet" href="/styles.css">
</head>
<body class="{'home' if is_home else 'inner' + (' post' if kind else '')}">
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
<a class="brand" href="/"><img src="/img/icon.png" width="36" height="36" alt="">Tansy</a>
<nav aria-label="Main"><a href="/guides/">Guides</a><a class="button button-small" href="{APP_STORE_URL}">Get the app</a></nav>
</header>
<main id="main">
{content}
</main>
<footer class="site-footer">
<nav aria-label="Site">
<ul>
{nav}
</ul>
</nav>
<p class="small">Tansy keeps a record of what you enter. It is not a medical device and does not give medical advice.</p>
</footer>
</body>
</html>
"""


def read_pages() -> list[dict]:
    pages = []
    for source in sorted(PAGES.glob("*.md")):
        header, _, markdown = source.read_text(encoding="utf-8").partition("\n---\n")
        meta = {key.strip(): value.strip() for key, _, value in
                (line.partition(":") for line in header.strip().splitlines())}
        heading = next((l.strip()[2:] for l in markdown.splitlines() if l.strip().startswith("# ")), meta["title"])
        meta["heading"] = heading
        meta["markdown"] = markdown
        pages.append(meta)
    return pages


def sitemap(pages: list[dict]) -> str:
    rows = []
    for meta in sorted(pages, key=lambda m: m["path"]):
        if meta["path"] == "404":
            continue
        lastmod = f"<lastmod>{meta['updated']}</lastmod>" if "updated" in meta else ""
        rows.append(f"<url><loc>{SITE_URL}{meta['path']}</loc>{lastmod}</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def build() -> dict[pathlib.Path, str]:
    pages = read_pages()
    files = {}
    for meta in pages:
        target = ROOT / "404.html" if meta["path"] == "404" else ROOT / meta["path"] / "index.html"
        # Every App Store link on the page carries that page's campaign.
        files[target] = page(meta, meta["markdown"], pages).replace(
            f'href="{APP_STORE_URL}"', f'href="{APP_STORE_URL}?{html.escape(campaign(meta))}"')
    files[ROOT / "sitemap.xml"] = sitemap(pages)
    files[ROOT / "robots.txt"] = f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n"
    return files


def main() -> int:
    files = build()
    if "--check" in sys.argv:
        stale = [str(p.relative_to(ROOT)) for p, text in files.items()
                 if not p.exists() or p.read_text(encoding="utf-8") != text]
        print("stale: " + ", ".join(stale) if stale else "up to date")
        return 1 if stale else 0
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
