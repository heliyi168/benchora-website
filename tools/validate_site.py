#!/usr/bin/env python3
"""Benchora static-site release gate. Run: python tools/validate_site.py"""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json, re, sys, xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE = (ROOT / "site").resolve()
BASE = "https://benchora.dpdns.org/"
ERRORS = []
MODELS = ("bg-200", "wg-150", "ms-01")
FAQ_EXPECTED = [
    ("Which power configuration is available?", "Ask for a photo of the exact unit nameplate and written confirmation of voltage, frequency, current, plug, grounding and power cord. Ask separately about applicable certifications."),
    ("What is included?", "Request an itemized packing list with the machine, working accessories, consumables, guards, adapters, manual and any optional items clearly separated."),
    ("Can I get replacement consumables?", "Ask for the part numbers, exact dimensions, compatible alternatives, availability and ordering process for the consumables used by this model."),
]

class PageParser(HTMLParser):
    RESOURCE_ATTRS = {"img": ("src",), "script": ("src",), "iframe": ("src",), "source": ("src",),
        "video": ("src", "poster"), "audio": ("src",), "track": ("src",), "embed": ("src",),
        "input": ("src",), "object": ("data",)}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.resources, self.canonical, self.ld, self.images = [], [], [], [], []
        self._jsonld = None; self._style = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"): self.links.append(a["href"])
        if tag == "link" and a.get("href"):
            if "canonical" in (a.get("rel") or "").lower().split(): self.canonical.append(a["href"])
            self.resources.append(a["href"])
        for attr in self.RESOURCE_ATTRS.get(tag, ()):
            if a.get(attr): self.resources.append(a[attr])
        if tag in ("img", "source") and a.get("srcset"): self.resources.extend(parse_srcset(a["srcset"]))
        if tag == "img": self.images.append(a)
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json": self._jsonld = ""
        if tag == "style": self._style = ""
        if a.get("style"): self.resources.extend(css_urls(a["style"]))
    def handle_startendtag(self, tag, attrs): self.handle_starttag(tag, attrs); self.handle_endtag(tag)
    def handle_data(self, data):
        if self._jsonld is not None: self._jsonld += data
        if self._style is not None: self._style += data
    def handle_endtag(self, tag):
        if tag == "script" and self._jsonld is not None: self.ld.append(self._jsonld); self._jsonld = None
        if tag == "style" and self._style is not None: self.resources.extend(css_urls(self._style)); self._style = None

def parse_srcset(value):
    return [x.strip().split()[0] for x in value.split(",") if x.strip()]
def css_urls(value):
    return [unquote(x.strip().strip('"').strip("'")) for x in re.findall(r"url\(\s*['\"]?(.*?)['\"]?\s*\)", value, flags=re.I)]
def local_path(url, current_file):
    u = url.strip()
    if not u or u.startswith(("#", "data:", "mailto:", "tel:", "javascript:", "blob:", "//")): return None
    p = urlsplit(u)
    if p.scheme or p.netloc: return None
    path = unquote(p.path)
    if not path: return None
    return (SITE / path.lstrip("/")).resolve() if path.startswith("/") else (SITE / current_file.parent.relative_to(SITE) / path).resolve()
def check_local(url, current_file, context):
    target = local_path(url, current_file)
    if target is None: return
    try: target.relative_to(SITE)
    except ValueError: ERRORS.append(f"{current_file.relative_to(SITE)}: {context} escapes publish root: {url}"); return
    if not target.exists(): ERRORS.append(f"{current_file.relative_to(SITE)}: missing local {context}: {url}")

def parse_markdown_specs(md_path):
    specs = []
    for line in md_path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"- \*\*(.+?):\*\* (.+)$", line.strip())
        if m and "Listed specifications" in "\n".join(md_path.read_text(encoding="utf-8").splitlines()[:md_path.read_text(encoding="utf-8").splitlines().index(line)]):
            specs.append((m.group(1), m.group(2)))
    return specs

pages = sorted(SITE.glob("*.html")); parsed = {}
for f in pages:
    raw = f.read_text(encoding="utf-8"); parser = PageParser(); parser.feed(raw); parsed[f.name] = parser
    doctype_count = len(re.findall(r"<!doctype\s+html\s*>", raw, flags=re.I))
    if doctype_count != 1 or not raw.lstrip().lower().startswith("<!doctype html>"):
        ERRORS.append(f"{f.name}: expected exactly one leading HTML5 doctype, found {doctype_count}")
    if f.name == "404.html":
        for required in ('href="/assets/site.css"', 'href="/assets/apple-touch-icon.png"', 'href="/assets/favicon.png"'):
            if required not in raw: ERRORS.append(f"404.html: expected root-absolute asset reference {required}")
    else:
        want = BASE if f.name == "index.html" else BASE + f.name
        if parser.canonical != [want]: ERRORS.append(f"{f.name}: canonical must be exactly {want}; got {parser.canonical}")
    for href in parser.links: check_local(href, f, "link")
    for resource in parser.resources: check_local(resource, f, "resource")
    for im in parser.images:
        if "alt" not in im: ERRORS.append(f"{f.name}: image missing alt attribute")
    for raw_ld in parser.ld:
        try: json.loads(raw_ld)
        except Exception as exc: ERRORS.append(f"{f.name}: invalid JSON-LD: {exc}")
for css in SITE.rglob("*.css"):
    for url in css_urls(css.read_text(encoding="utf-8")): check_local(url, css, "CSS url() resource")

try:
    from bs4 import BeautifulSoup
except ImportError:
    print("FAIL\nERROR: missing dependency beautifulsoup4; install with: python -m pip install -r requirements.txt"); sys.exit(1)

# Strict Product/FAQ parity across visible HTML, JSON-LD and model Markdown.
model_specs = {}
for slug in MODELS:
    html_path, md_path = SITE / f"{slug}.html", SITE / "ai" / f"{slug}.md"
    if not md_path.exists(): ERRORS.append(f"missing AI model summary: ai/{slug}.md"); continue
    soup = BeautifulSoup(html_path.read_text(encoding="utf-8"), "html.parser")
    schemas = []
    for tag in soup.select('script[type="application/ld+json"]'):
        try: schemas.append(json.loads(tag.string or tag.get_text()))
        except Exception as exc: ERRORS.append(f"{slug}.html: JSON-LD parse error: {exc}")
    product = next((x for x in schemas if x.get("@type") == "Product"), None)
    faq = next((x for x in schemas if x.get("@type") == "FAQPage"), None)
    if not product: ERRORS.append(f"{slug}.html: Product JSON-LD missing")
    if not faq: ERRORS.append(f"{slug}.html: FAQPage JSON-LD missing")
    breadcrumb = next((x for x in schemas if x.get("@type") == "BreadcrumbList"), None)
    if not breadcrumb: ERRORS.append(f"{slug}.html: BreadcrumbList JSON-LD missing")
    else:
        crumbs = breadcrumb.get("itemListElement", [])
        expected_crumb_urls = [BASE, BASE + "products.html", BASE + slug + ".html"]
        actual_crumb_urls = [x.get("item") for x in crumbs]
        if actual_crumb_urls != expected_crumb_urls or [x.get("position") for x in crumbs] != [1,2,3]:
            ERRORS.append(f"{slug}.html: BreadcrumbList hierarchy/URLs mismatch")
    visible = [(x.find("span").get_text(" ", strip=True), x.find("strong").get_text(" ", strip=True))
               for x in soup.select(".spec-item") if x.find("span") and x.find("strong")]
    schema = [(x.get("name"), x.get("value")) for x in (product or {}).get("additionalProperty", [])]
    if visible != schema: ERRORS.append(f"{slug}.html: Product additionalProperty differs from visible specifications")
    md_text = md_path.read_text(encoding="utf-8")
    md_specs = []
    in_specs = False
    for line in md_text.splitlines():
        if line.strip().lower() == "## listed specifications": in_specs = True; continue
        if in_specs and line.startswith("## "): in_specs = False
        if in_specs:
            m = re.match(r"- \*\*(.+?):\*\* (.+)$", line.strip())
            if m: md_specs.append((m.group(1), m.group(2)))
    if visible != md_specs: ERRORS.append(f"ai/{slug}.md: specifications differ from visible HTML/Product JSON-LD")
    model_specs[slug] = visible
    visible_faq = [(x.summary.get_text(" ", strip=True), x.find("p").get_text(" ", strip=True))
                   for x in soup.select(".faq-list details") if x.summary and x.find("p")]
    schema_faq = [(x.get("name"), x.get("acceptedAnswer", {}).get("text")) for x in (faq or {}).get("mainEntity", [])]
    if visible_faq != schema_faq: ERRORS.append(f"{slug}.html: FAQPage differs from visible FAQ content")
    md_faq = []; in_faq = False
    for line in md_text.splitlines():
        if line.strip().lower() == "## faq": in_faq = True; continue
        if in_faq and line.startswith("## "): in_faq = False
        if in_faq and line.startswith("Q: "):
            md_faq.append([line[3:].strip(), ""])
        elif in_faq and line.startswith("A: ") and md_faq:
            md_faq[-1][1] = line[3:].strip()
    if [tuple(x) for x in md_faq] != visible_faq: ERRORS.append(f"ai/{slug}.md: FAQ differs from visible HTML/FAQPage JSON-LD")
    if f"https://benchora.dpdns.org/{slug}.html" not in md_text: ERRORS.append(f"ai/{slug}.md: official product page link missing")

# AI cross-model overview: check that each model and all its listed specs appear exactly.
products_md = SITE / "ai" / "products.md"
if not products_md.exists(): ERRORS.append("missing ai/products.md cross-model overview")
else:
    overview = products_md.read_text(encoding="utf-8")
    for slug, specs in model_specs.items():
        if f"{slug}.md" not in overview or f"/{slug}.html" not in overview:
            ERRORS.append(f"ai/products.md: missing cross-link for {slug}")
        for name, value in specs:
            if f"{name}: {value}" not in overview:
                ERRORS.append(f"ai/products.md: comparison row missing/mismatched {slug} spec {name}")

# Sitemap XML: unique, same host, HTML landing pages only; markdown discovery is via llms.txt.
try:
    sitemap = ET.parse(SITE / "sitemap.xml").getroot()
    locs = [(x.text or "").strip() for x in sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    if len(locs) != len(set(locs)): ERRORS.append("sitemap contains duplicate URLs")
    expected = {BASE if f.name == "index.html" else BASE + f.name for f in pages if f.name not in ("404.html", "thank-you.html")}
    if set(locs) != expected: ERRORS.append(f"sitemap coverage mismatch; missing={sorted(expected-set(locs))}, extra={sorted(set(locs)-expected)}")
    for u in locs:
        if not u.startswith(BASE): ERRORS.append(f"sitemap host/protocol mismatch: {u}"); continue
        rel = u[len(BASE):]
        if rel and not (SITE / unquote(rel)).exists(): ERRORS.append(f"sitemap target missing: {u}")
except Exception as exc: ERRORS.append(f"sitemap parse error: {exc}")

# robots.txt groups and explicit AI Markdown crawl permission.
robots = (SITE / "robots.txt").read_text(encoding="utf-8")
groups, current = [], None
for line in robots.splitlines():
    line = line.split("#", 1)[0].strip()
    if not line: continue
    if line.lower().startswith("user-agent:"):
        agent = line.split(":", 1)[1].strip()
        if current is None or current["rules"]: current = {"agents": [], "rules": []}; groups.append(current)
        current["agents"].append(agent)
    elif ":" in line and current is not None:
        k, v = [x.strip() for x in line.split(":", 1)]; current["rules"].append((k.lower(), v))
def has_rule(agent, directive, value):
    return any(agent in g["agents"] and (directive.lower(), value) in g["rules"] for g in groups)
for agent in ("*", "OAI-SearchBot", "Googlebot"):
    if not has_rule(agent, "allow", "/"): ERRORS.append(f"robots.txt: {agent} must explicitly Allow: /")
    if not has_rule(agent, "allow", "/ai/"): ERRORS.append(f"robots.txt: {agent} must explicitly Allow: /ai/")
for agent in ("GPTBot", "Google-Extended"):
    if not has_rule(agent, "disallow", "/"): ERRORS.append(f"robots.txt: {agent} must explicitly Disallow: /")
if "Sitemap: " + BASE + "sitemap.xml" not in robots: ERRORS.append("robots.txt: sitemap URL mismatch")

# llms.txt directory must explain the role of the index and per-model factsheets.
llms = (SITE / "llms.txt").read_text(encoding="utf-8")
for rel in ("ai/products.md", "ai/bg-200.md", "ai/wg-150.md", "ai/ms-01.md"):
    if f"https://benchora.dpdns.org/{rel}" not in llms: ERRORS.append(f"llms.txt: missing {rel}")
if "cross-model" not in llms.lower() or "single-model" not in llms.lower(): ERRORS.append("llms.txt: explain cross-model index vs single-model factsheets")
for rel in ("llms-full.txt", "ai/compatibility.md", "ai/faq.md"):
    if f"https://benchora.dpdns.org/{rel}" not in llms: ERRORS.append(f"llms.txt: missing scenario/full reference {rel}")
for rel in ("llms-full.txt", "ai/compatibility.md", "ai/faq.md"):
    if not (SITE / rel).is_file(): ERRORS.append(f"missing Agent reference: {rel}")

# Netlify deployment configuration consistency.
netlify = (ROOT / "netlify.toml").read_text(encoding="utf-8")
if not re.search(r'(?m)^\s*publish\s*=\s*"site"\s*$', netlify): ERRORS.append("netlify.toml: publish directory must be site")
if not re.search(r'(?m)^\s*command\s*=\s*"[^"\n]*python -m pip install -r requirements.txt[^"\n]*python tools/validate_site.py[^"\n]*python tools/release_diff.py[^"\n]*"\s*$', netlify): ERRORS.append("netlify.toml: build command must install requirements, run release gate and generate release diff")
if not re.search(r'from\s*=\s*"http://benchora\.dpdns\.org/\*"', netlify) or not re.search(r'to\s*=\s*"https://benchora\.dpdns\.org/:splat"', netlify): ERRORS.append("netlify.toml: HTTP-to-HTTPS redirect missing or changed")
headers = (SITE / "_headers").read_text(encoding="utf-8")
for header in ("X-Content-Type-Options", "Referrer-Policy", "X-Frame-Options", "Permissions-Policy"):
    if len(re.findall(rf"(?mi)^\s*{re.escape(header)}\s*:", headers)) != 1: ERRORS.append(f"_headers: expected exactly one {header} definition")
if "max-age=604800" not in headers: ERRORS.append("_headers: non-hashed assets should use 7-day cache")
if len(re.findall(r"(?m)^/ai/\*\s*$", headers)) != 1: ERRORS.append("_headers: /ai/* must have exactly one header block")
if len(re.findall(r"(?m)^/llms-full\.txt\s*$", headers)) != 1: ERRORS.append("_headers: llms-full.txt cache/content rule missing or duplicated")
if re.search(r'(?m)^\s*\[\[redirects\]\]', headers): ERRORS.append("_headers: redirects must not be declared here")
if (SITE / "404.html").exists() is False: ERRORS.append("site/404.html missing; Netlify 404 fallback unavailable")

# Release package hygiene and required workflow.
for forbidden in ("README.md", "netlify.toml", "requirements.txt", "tools", "project-docs", "source-assets"):
    if (SITE / forbidden).exists(): ERRORS.append(f"project-only path leaked into publish directory: {forbidden}")
if not (ROOT / ".github/workflows/site-ci.yml").exists(): ERRORS.append("GitHub Actions release-gate workflow missing")
if not (ROOT / "tools/release_diff.py").exists(): ERRORS.append("release diff generator missing")
if not (ROOT / "netlify/edge-functions/traffic-classifier.ts").exists(): ERRORS.append("Netlify edge traffic classifier missing")
if not re.search(r'(?s)\[\[edge_functions\]\].*?function\s*=\s*"traffic-classifier".*?path\s*=\s*"/\*"', netlify): ERRORS.append("netlify.toml: traffic-classifier edge function route missing")
contact_soup = BeautifulSoup((SITE / "contact.html").read_text(encoding="utf-8"), "html.parser")
contact_form = contact_soup.find("form", attrs={"name":"contact"})
for field in ("first_touch_source", "first_touch_landing_page", "last_touch_source", "attribution_channel", "attribution_referrer_host", "source_model", "current_page"):
    if not contact_form or not contact_form.find("input", attrs={"name":field}): ERRORS.append(f"contact form attribution field missing: {field}")
if not contact_form or contact_form.get("netlify-honeypot") != "bot-field": ERRORS.append("contact form Netlify honeypot missing")
site_js = (SITE / "assets/site.js").read_text(encoding="utf-8")
for token in ("ai_referral", "organic_search", "benchora_first_touch", "benchora_last_touch"):
    if token not in site_js: ERRORS.append(f"site.js: attribution classification/token missing: {token}")
# Required comparison dimensions must exist in both the visible HTML table and AI index.
products_soup = BeautifulSoup((SITE / "products.html").read_text(encoding="utf-8"), "html.parser")
comparison_text = products_soup.select_one("#product-comparison")
comparison_text = comparison_text.get_text(" ", strip=True).lower() if comparison_text else ""
products_index = (SITE / "ai/products.md").read_text(encoding="utf-8").lower()
for phrase in ("motor power", "abrasive / working format", "wet-grinding support", "typical workpiece"):
    if phrase not in comparison_text: ERRORS.append(f"products.html: comparison dimension missing: {phrase}")
    if phrase not in products_index: ERRORS.append(f"ai/products.md: comparison dimension missing: {phrase}")
for f in [*(SITE / "ai").glob("*.md"), SITE / "llms.txt", SITE / "llms-full.txt"]:
    for link in re.findall(r"https?://benchora\.dpdns\.org/[^\s)]+", f.read_text(encoding="utf-8")):
        # Local absolute site URLs in AI docs must resolve to a shipped file.
        rel = link.removeprefix(BASE)
        if rel and not (SITE / rel).exists(): ERRORS.append(f"{f.relative_to(SITE)}: linked site resource missing: {link}")

if ERRORS:
    print("FAIL")
    for e in ERRORS: print("ERROR: " + e)
else:
    print(f"PASS: {len(pages)} HTML pages; internal links/resources, canonical, doctypes, JSON-LD, "
          "HTML/Product/FAQ/Breadcrumb/Markdown parity, Agent references, attribution, release diff, edge classification, cross-model AI index, sitemap, robots, Netlify config, "
          "security headers, 404 fallback, publish hygiene and CI workflow checked.")
sys.exit(1 if ERRORS else 0)
