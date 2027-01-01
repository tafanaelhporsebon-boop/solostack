#!/usr/bin/env python3
"""Build static HTML site from markdown articles. Local only, no publish.
Run: python3 build.py  (from site/ directory)
Regenerates index.html, articles/*.html, about.html, privacy.html,
sitemap.xml and robots.txt from ../artigos/*.md

Protected items that MUST survive every build (trio audit 2026-12-13):
- Pinterest domain verification meta tag on index.html
- google*.html verification file (not generated here; never delete it)
"""
import re, html, json, pathlib
from datetime import date as _date

ROOT = pathlib.Path(__file__).parent
ARTIGOS = ROOT.parent / "artigos"
OUT = ROOT / "articles"
OUT.mkdir(parents=True, exist_ok=True)

BRAND = "SoloStack"
TAGLINE = "The right tools for a one-person business."
SITE_URL = "https://tafanaelhporsebon-boop.github.io/solostack"
UPDATED = "December 23, 2026"
UPDATED_ISO = "2026-12-23"
OG_IMAGE = f"{SITE_URL}/og.jpg"
PINTEREST_META = '<meta name="p:domain_verify" content="d975bdc504f5d284152ee2245f1cc3f3">'

def esc(s):
    return html.escape(s)

def head(title, desc, path, extra="", og_type="website", published="", prefix=""):
    url = f"{SITE_URL}/{path}" if path else f"{SITE_URL}/"
    article_times = ""
    if og_type == "article":
        if published:
            article_times += f'\n<meta property="article:published_time" content="{published}">'
        article_times += f'\n<meta property="article:modified_time" content="{UPDATED_ISO}">'
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{OG_IMAGE}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">{article_times}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{OG_IMAGE}">
{extra}"""

def json_ld(obj):
    return ('<script type="application/ld+json">'
            + json.dumps(obj, ensure_ascii=False) + "</script>")

ORG = {"@type": "Organization", "name": BRAND, "url": f"{SITE_URL}/",
       "logo": OG_IMAGE}

def article_schema(title, desc, slug, published):
    url = f"{SITE_URL}/articles/{slug}.html"
    article = {"@context": "https://schema.org", "@type": "Article",
               "headline": title, "description": desc, "url": url,
               "image": OG_IMAGE, "inLanguage": "en-US",
               "author": {"@type": "Organization", "name": f"{BRAND} editorial team"},
               "publisher": ORG, "dateModified": max(published, UPDATED_ISO) if published else UPDATED_ISO,
               "mainEntityOfPage": url}
    if published:
        article["datePublished"] = published
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList",
              "itemListElement": [
                  {"@type": "ListItem", "position": 1, "name": "Home",
                   "item": f"{SITE_URL}/"},
                  {"@type": "ListItem", "position": 2, "name": title,
                   "item": url}]}
    return json_ld(article) + "\n" + json_ld(crumbs)

def faq_schema(text):
    """FAQPage JSON-LD from the article's FAQ section (h3 questions)."""
    m = re.search(r"^## (?:Frequently asked questions|FAQ)\s*$(.*?)(?=^## |\Z)",
                  text, re.M | re.S)
    if not m:
        return ""
    items = []
    for q, a in re.findall(r"^### (.+?)\s*$\n(.*?)(?=^### |^## |\Z)",
                           m.group(1), re.M | re.S):
        answer = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", a)
        answer = re.sub(r"[*_`]", "", answer)
        answer = " ".join(answer.split())
        if q.strip() and answer:
            items.append({"@type": "Question", "name": q.strip(),
                          "acceptedAnswer": {"@type": "Answer",
                                             "text": answer}})
    if not items:
        return ""
    return "\n" + json_ld({"@context": "https://schema.org",
                           "@type": "FAQPage", "mainEntity": items})

def home_schema(desc):
    return json_ld({"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "name": BRAND, "url": f"{SITE_URL}/",
         "description": desc, "inLanguage": "en-US", "publisher": ORG},
        dict(ORG, **{"@context": "https://schema.org",
                     "description": TAGLINE})]})

def page_title(title):
    # Append the brand only while the full <title> stays within 60 chars.
    full = title + " — " + BRAND
    return full if len(full) <= 60 else title

def long_date(iso):
    try:
        return _date.fromisoformat(iso).strftime("%B %-d, %Y")
    except ValueError:
        return iso

def chrome(prefix):
    home = prefix if prefix else "./"
    return (f'<header><a class="brand" href="{home}">{BRAND}</a>\n'
            f'<p class="tagline">{TAGLINE}</p>\n'
            f'<nav><a href="{home}">Home</a> · '
            f'<a href="{home}#calculators">Calculators</a> · '
            f'<a href="{prefix}about.html">About</a> · '
            f'<a href="{prefix}privacy.html">Privacy</a></nav></header>')

def footer(prefix):
    return (f'<footer><p>{BRAND} — tools for a one-person business. '
            f'<a href="{prefix}about.html">About</a> · <a href="{prefix}privacy.html">Privacy</a></p></footer>')

def md_inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s

def md_to_html(text):
    if text.startswith("---"):
        parts = text.split("---", 2)
        text = parts[2] if len(parts) > 2 else text
    lines = text.splitlines()
    out, i = [], 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1; continue
        m = re.match(r"^(#{1,3})\s+(.*)", line)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{md_inline(m.group(2).strip())}</h{lvl}>")
            i += 1; continue
        if line.strip().startswith("|") and i + 1 < len(lines) and "---" in lines[i+1]:
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cells); i += 1
            rows = [r for r in rows if not all(set(c) <= set("-: ") for c in r)]
            out.append("<div class='table-wrap'><table>")
            for ri, r in enumerate(rows):
                tag = "th" if ri == 0 else "td"
                out.append("<tr>" + "".join(f"<{tag}>{md_inline(c)}</{tag}>" for c in r) + "</tr>")
            out.append("</table></div>")
            continue
        if re.match(r"^\s*[-*]\s+", line):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*]\s+", "", lines[i])); i += 1
            out.append("<ul>" + "".join(f"<li>{md_inline(x)}</li>" for x in items) + "</ul>")
            continue
        if re.match(r"^\s*\d+\.\s+", line):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+\.\s+", "", lines[i])); i += 1
            out.append("<ol>" + "".join(f"<li>{md_inline(x)}</li>" for x in items) + "</ol>")
            continue
        para = [line]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,3}\s|[-*]\s|\d+\.\s|\|)", lines[i]):
            para.append(lines[i].strip()); i += 1
        out.append(f"<p>{md_inline(' '.join(para))}</p>")
    return "\n".join(out)

def parse_meta(text):
    meta = {}
    if text.startswith("---"):
        fm = text.split("---", 2)[1]
        for line in fm.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"')
    return meta

articles = []
for md_path in sorted(ARTIGOS.glob("[0-9]*.md")):
    text = md_path.read_text(encoding="utf-8")
    meta = parse_meta(text)
    body = md_to_html(text)
    slug = meta.get("slug", md_path.stem)
    title = meta.get("title", slug)
    desc = meta.get("meta_description", "")
    date = meta.get("date", "")
    modified_iso = max(date, UPDATED_ISO) if date else UPDATED_ISO
    modified = long_date(modified_iso)
    byline = (f'<p class="byline">By the {BRAND} editorial team'
              + (f' · Published <time datetime="{esc(date)}">{long_date(date)}</time>' if date else '')
              + f' · Updated <time datetime="{modified_iso}">{modified}</time>'
              + ' · <a href="../about.html">How we research</a></p>')
    doc = f"""<!DOCTYPE html>
<html lang="en-US"><head>{head(page_title(title), desc, f"articles/{slug}.html", article_schema(title, desc, slug, date) + faq_schema(text), og_type="article", published=date, prefix="../")}
<link rel="stylesheet" href="../style.css"></head>
<body>{chrome("../")}
<main><article>{byline}
{body}</article>
<p class="note">Prices are US list prices from vendor pages and may have changed — confirm on the official pricing page linked in Sources before you buy. No affiliate links.</p>
<p><a href="../">&larr; Back to all guides</a></p></main>
{footer("../")}
</body></html>"""
    (OUT / f"{slug}.html").write_text(doc, encoding="utf-8")
    articles.append((title, slug, desc))

cards = "".join(
    f'<article class="card"><h2><a href="articles/{slug}.html">{esc(t)}</a></h2><p>{esc(d)}</p>'
    f'<p><a href="articles/{slug}.html">Read the guide &rarr;</a></p></article>\n'
    for t, slug, d in articles
)

index_desc = "Research-based comparisons of tools solo freelancers and creators actually use — project management, AI writing, email and invoicing, with vendor prices."
index = f"""<!DOCTYPE html>
<html lang="en-US"><head>{head(BRAND + " — The right tools for a one-person business", index_desc, "", PINTEREST_META + "\n" + home_schema(index_desc))}
<link rel="stylesheet" href="style.css"></head>
<body>{chrome("")}
<main><h1>Tools for people who work alone</h1>
<p>No team, no IT department, no budget for five subscriptions that do the same job. Every guide here compares the tools solo freelancers and creators actually buy, with prices from the vendors' own pages and a clear pick at the end.</p>
<section class="grid">{cards}</section>
<section id="calculators"><h2>Free calculators</h2>
<p>No sign-up, no data leaves your browser — just the math.</p>
<div class="grid">
<article class="card"><h3><a href="calculators/hourly-rate-calculator.html">Freelance Hourly Rate Calculator</a></h3><p>Enter your target income, billable hours and expenses to find the hourly rate you should actually charge — plus a 20% buffer rate for taxes and slow weeks.</p>
<p><a href="calculators/hourly-rate-calculator.html">Calculate your rate &rarr;</a></p></article>
<article class="card"><h3><a href="calculators/tool-cost-calculator.html">Tool Cost Calculator</a></h3><p>Add up every tool subscription you pay for and see your real monthly and yearly total — with a tip when the stack gets expensive.</p>
<p><a href="calculators/tool-cost-calculator.html">Add up my tools &rarr;</a></p></article>
</div></section>
<section><h2>How we research</h2>
<p>Decision first, features second. We compare published plans, limits and prices from official vendor pages, link our sources in every guide, and only recommend paying when the free plan hits a limit you can name. We do not claim hands-on testing we have not documented. <a href="about.html">More about how SoloStack works</a>.</p></section>
</main>
{footer("")}
</body></html>"""
(ROOT / "index.html").write_text(index, encoding="utf-8")

def simple_page(fname, title, desc, body):
    schema = json_ld({"@context": "https://schema.org", "@type": "WebPage",
                      "name": title, "description": desc,
                      "url": f"{SITE_URL}/{fname}", "inLanguage": "en-US",
                      "publisher": ORG})
    doc = f"""<!DOCTYPE html>
<html lang="en-US"><head>{head(page_title(title), desc, fname, schema)}
<link rel="stylesheet" href="style.css"></head>
<body>{chrome("")}
<main><article>{body}</article>
<p><a href="./">&larr; Back to all guides</a></p></main>
{footer("")}
</body></html>"""
    (ROOT / fname).write_text(doc, encoding="utf-8")

simple_page("about.html", "About SoloStack",
  "What SoloStack is, how we research tool comparisons for solo freelancers and creators, where our prices come from, and what we do not claim.",
  f"""<h1>About SoloStack</h1>
<p class="byline">By the {BRAND} editorial team · Updated {UPDATED}</p>
<p>SoloStack is a small, independent guide to the tools people who work alone actually pay for: project management, AI writing, email marketing, invoicing, scheduling, time tracking and design. The reader we write for has no team, no IT department and no budget for five subscriptions that do the same job.</p>
<h2>How we research</h2>
<p>Our comparisons are research-based. For every guide we read the vendors' official pricing and feature pages, compare published plans and limits side by side, and link those official sources at the end of the article so you can verify every price yourself. We do not claim hands-on testing that we have not documented, and we do not publish benchmark numbers we cannot source.</p>
<h2>Prices</h2>
<p>Prices quoted are US list prices from vendor pages at the time of writing, with annual billing noted where it changes the monthly figure. Plans and prices change often — always confirm on the official pricing page before you buy.</p>
<h2>Recommendations</h2>
<p>Every guide ends with a clear pick and the condition that would change it. Our default advice is to start free and only pay when you hit a limit you can name. SoloStack currently has no affiliate links and accepts no payment for placement; if that ever changes, it will be disclosed here and on the affected guides.</p>
<h2>Corrections</h2>
<p>Tools change fast. When a price or plan changes, we update the guide and its updated date. If you spot an error, the official source linked in the guide is the fastest way to check the current figure.</p>""")

simple_page("privacy.html", "Privacy Policy",
  "SoloStack privacy policy: a static site with no accounts, no forms, no ad cookies of our own, and calculators that run entirely in your browser.",
  f"""<h1>Privacy Policy</h1>
<p class="byline">By the {BRAND} editorial team · Updated {UPDATED}</p>
<h2>The short version</h2>
<p>SoloStack is a static website. There are no accounts, no sign-ups, no comment forms and no newsletter forms on this site, so we do not collect names, email addresses or payment details from readers.</p>
<h2>Calculators</h2>
<p>Our calculators run entirely in your browser. The numbers you type are used only to compute the result on your screen; they are not sent to us or stored by us.</p>
<h2>Cookies and tracking</h2>
<p>We do not set advertising or analytics cookies of our own. The site is hosted on GitHub Pages; like most web hosts, GitHub may log standard technical data such as IP addresses in server logs under its own privacy policy. Pages may also be verified with services such as Google Search Console and Pinterest, which does not give us personal data about individual readers.</p>
<h2>External links</h2>
<p>Guides link to official vendor pages so you can verify prices. Those sites have their own privacy policies, which apply once you leave SoloStack.</p>
<h2>Changes</h2>
<p>If we ever add analytics, a newsletter or affiliate links, this policy will be updated first, with the change and its date stated here.</p>""")

urls = [""] + [f"articles/{slug}.html" for _, slug, _ in articles] + [
    "calculators/hourly-rate-calculator.html",
    "calculators/tool-cost-calculator.html",
    "about.html", "privacy.html"]
sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + "".join(f"  <url><loc>{SITE_URL}/{u}</loc>"
                     f"<lastmod>{UPDATED_ISO}</lastmod></url>\n" for u in urls)
           + "</urlset>\n")
(ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
(ROOT / "favicon.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="12" fill="#0a1f44"/>'
    '<text x="32" y="45" font-family="Georgia, serif" font-size="38" '
    'fill="#d4af37" text-anchor="middle">S</text></svg>\n', encoding="utf-8")
print(f"Built {len(articles)} articles + about + privacy + sitemap ({len(urls)} URLs)")
