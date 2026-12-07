#!/usr/bin/env python3
"""Build static HTML site from markdown articles. Local only, no publish.
Run: python3 build.py  (from site/ directory)
Regenerates index.html and articles/*.html from ../artigos/*.md
"""
import re, html, pathlib

ROOT = pathlib.Path(__file__).parent
ARTIGOS = ROOT.parent / "artigos"
OUT = ROOT / "articles"
OUT.mkdir(parents=True, exist_ok=True)

BRAND = "SoloStack"  # Name approved by tafanael on 2026-12-07, see ../names.md
TAGLINE = "The right tools for a one-person business."

def esc(s):
    return html.escape(s)

def md_inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s

def md_to_html(text):
    # strip frontmatter
    if text.startswith("---"):
        parts = text.split("---", 2)
        text = parts[2] if len(parts) > 2 else text
    lines = text.splitlines()
    out, i, in_table = [], 0, False
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1; continue
        m = re.match(r"^(#{1,3})\s+(.*)", line)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{md_inline(m.group(1).strip() if False else m.group(2).strip())}</h{lvl}>")
            i += 1; continue
        if line.strip().startswith("|") and i + 1 < len(lines) and "---" in lines[i+1]:
            # table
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
        # paragraph, collect until blank / heading / list / table
        para = [line]
        i += 1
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

TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {brand}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="../style.css"></head>
<body><header><a class="brand" href="../index.html">{brand}</a>
<p class="tagline">{tagline}</p>
<nav><a href="../index.html">Home</a></nav></header>
<main><article>{body}</article>
<p class="note">Prices are from vendor pages in late 2026 and may have changed — check before you buy. No affiliate links yet.</p>
<p><a href="../index.html">&larr; Back to all guides</a></p></main>
<footer><p>{brand} — tools for a one-person business.</p></footer>
</body></html>"""

articles = []
for md_path in sorted(ARTIGOS.glob("[0-9]*.md")):
    text = md_path.read_text(encoding="utf-8")
    meta = parse_meta(text)
    body = md_to_html(text)
    slug = meta.get("slug", md_path.stem)
    title = meta.get("title", slug)
    desc = meta.get("meta_description", "")
    html_doc = TEMPLATE.format(title=esc(title), desc=esc(desc), brand=BRAND, tagline=TAGLINE, body=body)
    (OUT / f"{slug}.html").write_text(html_doc, encoding="utf-8")
    articles.append((title, slug, desc))

cards = "".join(
    f'<article class="card"><h2><a href="articles/{slug}.html">{esc(t)}</a></h2><p>{esc(d)}</p>'
    f'<p><a href="articles/{slug}.html">Read the guide &rarr;</a></p></article>\n'
    for t, slug, d in articles
)

index = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{BRAND} — The right tools for a one-person business</title>
<meta name="description" content="Honest, tested comparisons of the tools solo freelancers and creators actually use — project management, AI writing, email, invoicing and more.">
<link rel="stylesheet" href="style.css"></head>
<body><header><a class="brand" href="index.html">{BRAND}</a>
<p class="tagline">{TAGLINE}</p></header>
<main><h1>Tools for people who work alone</h1>
<p>No team, no IT department, no budget for five subscriptions that do the same job. Every guide here compares the tools solo freelancers and creators actually buy, with real prices and a clear pick at the end.</p>
<section class="grid">{cards}</section>
<section><h2>Free calculators</h2>
<p>No sign-up, no data leaves your browser — just the math.</p>
<div class="grid">
<article class="card"><h2><a href="calculators/hourly-rate-calculator.html">Freelance Hourly Rate Calculator</a></h2><p>Enter your target income, billable hours and expenses to find the hourly rate you should actually charge — plus a 20% buffer rate for taxes and slow weeks.</p>
<p><a href="calculators/hourly-rate-calculator.html">Calculate your rate &rarr;</a></p></article>
<article class="card"><h2><a href="calculators/tool-cost-calculator.html">Tool Cost Calculator</a></h2><p>Add up every tool subscription you pay for and see your real monthly and yearly total — with a tip when the stack gets expensive.</p>
<p><a href="calculators/tool-cost-calculator.html">Add up my tools &rarr;</a></p></article>
</div></section>
<section><h2>How we choose</h2>
<p>Decision first, features second. We test with real solo work, time the editing and setup, and only recommend paying when the free plan hits a limit you can name. Prices are checked against vendor pages and may change.</p></section>
</main>
<footer><p>{BRAND} — tools for a one-person business.</p></footer>
</body></html>"""
(ROOT / "index.html").write_text(index, encoding="utf-8")
print(f"Built {len(articles)} articles: {[a[1] for a in articles]}")
