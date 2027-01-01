#!/usr/bin/env python3
"""
Publish the full case study text as HTML inside public/case-study/index.html.

Source: source-material/case-study/when_tenant_becomes_landlord_paper.md (never modified)
Target: public/case-study/index.html, only between the GENERATED marker comments.
Needs:  pandoc on PATH. Run from anywhere: python3 scripts/build-case-study-web.py

Internal drafting notes in the source are left out of the web page; the build
stops if one of them can no longer be found, so it cannot slip through unseen.
"""
import html
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source-material/case-study/when_tenant_becomes_landlord_paper.md"
PAGE = ROOT / "public/case-study/index.html"

URL = "https://nosproject.org/case-study/"
PDF = URL + "case-study.pdf"
TITLE = "When the Tenant Becomes the Landlord"
SUBTITLE = "Value-Chain Inversion in the Post-2026 Productivity Stack"
FULL_TITLE = f"{TITLE}: {SUBTITLE}"
PUBLISHED = "2026-05-25"   # first published on nosproject.org
MODIFIED = "2027-01-01"    # update when the text or page changes
DESCRIPTION = (
    "Full text of a graduate strategy case by Jason Troxel on value-chain inversion in the "
    "post-2026 productivity stack: AI Productivity (AIP), AI Orchestration (AIO), and AI Agency (AIA)."
)

# Text equivalents of the exhibits, for readers and agents that cannot see the images.
ALTS = {
    "configuration-ladder": (
        "Exhibit 1. The Configuration Ladder, six levels. Level 0: traditional productivity stack. "
        "Level 1: LLM chat baseline. Level 2: AIP, AI Productivity, AI inside a host application; the user gives assignments. "
        "Level 3: AIO, AI Orchestration, AI coordinates across applications; the user gives tasks. "
        "Level 4: AIA, AI Agency, AI pursues goals across surfaces; the user gives goals and constraints. "
        "Level 5: beyond the case horizon, nOS. The paper's core terrain is Levels 2 to 4."
    ),
    "vendor-positioning-matrix": (
        "Exhibit 3. Vendor Positioning Matrix, architectural breadth against control of distribution. "
        "Cross-layer challengers: Anthropic, OpenAI, Perplexity. Integrated incumbents: Microsoft, Google. "
        "Focused entrants and adjacent players: Meta and xAI. Domain incumbents: Adobe, Salesforce, SAP, Oracle."
    ),
    "cost-to-value-migration": (
        "Exhibit 4. Cost-to-Value Migration. As the market moves from land-grab to consolidation to dependence, "
        "the unit cost of intelligence falls while the dependency-adjusted price rises, from a free or $20 assistant "
        "to a $200 research agent, a $500 to $1,000 specialist, and a $5,000-plus enterprise workflow agent."
    ),
    "microsoft-trifurcation": (
        "Exhibit 5. Microsoft Trifurcation. Office productivity: defensive, the $30-per-seat add-on protects AIP revenue. "
        "Developer tooling: competitive, a freemium funnel converts users to paid tiers. "
        "Enterprise AI infrastructure: dominant, cloud commitments flow regardless of which office-layer product wins."
    ),
}

FIREWORK = """<section class="firework-section" id="firework-chart">
<div class="firework-header">
<div class="firework-label">Exhibit 2</div>
<div class="firework-title">The Firework Chart: Interactive Vendor Map</div>
<div class="firework-desc">Explore the configuration positions of each major vendor. Click a vendor name to drill into its AIP, AIO, and AIA activity. Click <em>All Vendors</em> to return to the overview. <a href="/case-study/paper_assets/firework-interactive.html">Open the chart on its own page</a>.</div>
</div>
<div class="firework-embed"><iframe src="/case-study/paper_assets/firework-interactive.html" title="Exhibit 2. The Firework Chart: interactive vendor map" allowfullscreen loading="lazy"></iframe></div>
</section>"""


def cut(text, pattern, what, repl="", count=1):
    """Replace pattern exactly `count` times, or stop the build."""
    text, n = re.subn(pattern, lambda _: repl, text, flags=re.S | re.M)
    if n != count:
        raise SystemExit(f"Expected {count} match(es) for {what}, found {n}. Check the source.")
    return text


def pandoc(md):
    return subprocess.run(
        ["pandoc", "-f", "markdown-smart-implicit_figures", "-t", "html5", "--wrap=none", "--email-obfuscation=none"],
        input=md, capture_output=True, text=True, check=True,
    ).stdout


def figure(m):
    block = m.group(0)
    name = re.search(r'paper_assets/([\w-]+)\.png', block).group(1)
    caption = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", block, re.S).group(1)
    return (
        f'<figure id="{name}"><img src="/case-study/{name}.webp" width="1491" height="1055" loading="lazy" '
        f'alt="{html.escape(ALTS[name])}">\n<figcaption>{caption}</figcaption></figure>'
    )


def build():
    md = SRC.read_text(encoding="utf-8")

    abstract_md = re.search(r'<div class="abstract-block">(.*?)</div>', md, re.S).group(1)
    abstract_md = re.sub(r"<span[^>]*>.*?</span>", "", abstract_md).strip()
    body = md[md.index("> **Case decision frame**"):]

    # Drafting notes and print artifacts that are not part of the paper.
    body = cut(body, r'<div class="verification-block">.*?</div>', "verification note")
    body = cut(body, r'<div class="proposal">\s*<div class="proposal-tag">.*?</div>(.*?)</div>', "proposal tag",
               re.search(r'<div class="proposal">\s*<div class="proposal-tag">.*?</div>(.*?)</div>', body, re.S).group(1))
    body = cut(body, r"^When the Tenant Becomes the Landlord \\\| Jason Troxel \\\| Drafted May 2026$", "repeated byline", count=2)
    body = cut(body, r"^> \*\*Exhibit 2\. The Firework Chart\.\*\*.*?\n(?=\n)", "Exhibit 2 pointer", FIREWORK + "\n")

    # Sections 6 to 8 sit one heading level too deep in the source.
    body = re.sub(r"^### ([678]\. )", r"## \1", body, flags=re.M)
    body = re.sub(r"^#### ([67]\.\d)", r"### \1", body, flags=re.M)
    body = re.sub(r"^### Source Notes", "## Source Notes", body, flags=re.M)
    body = re.sub(r"<figure>.*?</figure>", figure, body, flags=re.S)
    body = re.sub(r'<span class="category-number">(\d+\.)</span>', r"\1 ", body)

    paper = pandoc(body)
    abstract = pandoc(abstract_md)
    abstract_text = html.unescape(re.sub(r"<[^>]+>", "", abstract)).strip()
    toc = "\n".join(
        f'<li><a href="#{i}">{t}</a></li>' for i, t in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', paper)
    )

    content = f"""<section class="paper-card" id="abstract" aria-labelledby="abstract-heading">
<h2 id="abstract-heading">Abstract</h2>
{abstract}</section>
<nav class="paper-card paper-toc" aria-labelledby="contents-heading">
<h2 id="contents-heading">Contents</h2>
<ul>
{toc}
<li><a href="#cite">Cite this paper</a></li>
</ul>
</nav>
<article class="paper-card paper" id="paper">
{paper}</article>
<section class="paper-card" id="cite" aria-labelledby="cite-heading">
<h2 id="cite-heading">Cite this paper</h2>
<p>Troxel, Jason. &ldquo;{FULL_TITLE}.&rdquo; nOS Manifesto, 2026. <a href="{URL}">{URL}</a></p>
<p>PDF version: <a href="{PDF}">{PDF}</a></p>
<p>License: <a href="https://creativecommons.org/licenses/by-sa/4.0/" rel="license">CC BY-SA 4.0</a></p>
</section>"""

    schema = {
        "@context": "https://schema.org",
        "@type": "ScholarlyArticle",
        "@id": URL + "#article",
        "headline": TITLE,
        "alternativeHeadline": SUBTITLE,
        "name": FULL_TITLE,
        "description": DESCRIPTION,
        "abstract": abstract_text,
        "url": URL,
        "mainEntityOfPage": URL,
        "inLanguage": "en",
        "articleSection": "Case Study",
        "genre": "Graduate strategy case",
        "dateCreated": "2026-04",
        "datePublished": PUBLISHED,
        "dateModified": MODIFIED,
        "wordCount": len(re.sub(r"<[^>]+>", " ", paper).split()),
        "isAccessibleForFree": True,
        "image": URL + "configuration-ladder.webp",
        "author": {"@type": "Person", "name": "Jason G. Troxel", "alternateName": "Jason Troxel",
                   "url": "https://nosproject.org/about/"},
        "publisher": {"@type": "Organization", "name": "nOS Manifesto", "url": "https://nosproject.org/"},
        "isPartOf": {"@type": "WebSite", "name": "nOS Manifesto", "url": "https://nosproject.org/"},
        "encoding": {"@type": "MediaObject", "contentUrl": PDF, "encodingFormat": "application/pdf"},
        "license": "https://creativecommons.org/licenses/by-sa/4.0/",
    }
    metas = [
        ("citation_title", FULL_TITLE),
        ("citation_author", "Troxel, Jason"),
        ("citation_publication_date", PUBLISHED.replace("-", "/")),
        ("citation_language", "en"),
        ("citation_abstract_html_url", URL),
        ("citation_fulltext_html_url", URL),
        ("citation_pdf_url", PDF),
        ("DC.title", FULL_TITLE),
        ("DC.creator", "Troxel, Jason"),
        ("DC.date", PUBLISHED),
        ("DC.identifier", URL),
        ("author", "Jason Troxel"),
    ]
    head = "\n".join(
        [f"<title>{FULL_TITLE}</title>", f'<meta name="description" content="{html.escape(DESCRIPTION)}">']
        + [f'<meta name="{n}" content="{html.escape(v)}">' for n, v in metas]
        + [f'<link rel="alternate" type="application/pdf" href="{PDF}" title="PDF version">',
           f'<script type="application/ld+json">\n{json.dumps(schema, indent=2, ensure_ascii=False)}\n</script>']
    )

    page = PAGE.read_text(encoding="utf-8")
    for name, value in (("HEAD", head), ("PAPER", content)):
        start, end = f"<!-- GENERATED {name} START -->", f"<!-- GENERATED {name} END -->"
        page = cut(page, re.escape(start) + ".*?" + re.escape(end), f"{name} markers", f"{start}\n{value}\n{end}")
    PAGE.write_text(page, encoding="utf-8")
    print(f"Wrote {PAGE.relative_to(ROOT)} ({schema['wordCount']} words of paper text)")


if __name__ == "__main__":
    build()
