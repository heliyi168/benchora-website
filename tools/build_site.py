#!/usr/bin/env python3
"""Apply v1.2.4 transforms: bilingual annotation + P0/P1 fixes onto site/ HTML.
Run on a fresh copy of the v1.2.3 source."""
from pathlib import Path
import re, sys, json

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
GSC = '<meta content="uXV2bLZarPd9wNeJjNu3ZTSCOxbhoXsfhWqjxAhLIGE" name="google-site-verification"/>'
FONT_LINK = '<link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet"/>'
LANG_SWITCH = ('<div class="lang-switch" role="group" aria-label="Language">'
               '<button type="button" data-l="en" class="on">EN</button>'
               '<button type="button" data-l="zh">中文</button></div>')
report = []

def annotate(html, text, key):
    pat = re.compile(r'(<([a-z0-9]+)([^>]*)>)' + re.escape(text) + r'(</\2>)')
    def repl(m):
        if 'data-i18n=' in m.group(1): return m.group(0)
        return m.group(1)[:-1] + f' data-i18n="{key}">' + text + m.group(4)
    new, n = pat.subn(repl, html)
    if n == 0: report.append(f"MISS text: {key} :: {text[:60]}")
    return new

def annotate_ph(html, text, key):
    if f'placeholder="{text}"' in html:
        return html.replace(f'placeholder="{text}"', f'data-i18n-ph="{key}" placeholder="{text}"')
    report.append(f"MISS placeholder: {key}")
    return html

def _nav(html, href, text, key):
    p1 = re.compile(r'(<a class="[^"]*" href="' + re.escape(href) + r'")>' + re.escape(text) + r'</a>')
    p2 = re.compile(r'(<a href="' + re.escape(href) + r'\?[^"]*")>' + re.escape(text) + r'</a>')
    p3 = re.compile(r'(<a href="' + re.escape(href) + r'")>' + re.escape(text) + r'</a>')
    n = 0
    html, a = p1.subn(lambda m: m.group(1) + f' data-i18n="{key}">{text}</a>', html); n += a
    html, b = p2.subn(lambda m: m.group(1) + f' data-i18n="{key}">{text}</a>', html); n += b
    html, c = p3.subn(lambda m: m.group(1) + f' data-i18n="{key}">{text}</a>', html); n += c
    if not n: report.append(f"MISS nav {key}")
    return html

def _foot(html, href, text, key):
    pat = re.compile(r'(<a href="' + re.escape(href) + r'")>' + re.escape(text) + r'</a>')
    new, n = pat.subn(lambda m: m.group(1) + f' data-i18n="{key}">{text}</a>', html)
    if not n: report.append(f"MISS foot {key}")
    return new

def _cls(html, cls, href, text, key):
    """Plain-text anchor with a specific class."""
    pat = re.compile(r'(<a class="' + re.escape(cls) + r'" href="' + re.escape(href) + r'[^"]*")>' + re.escape(text) + r'</a>')
    new, n = pat.subn(lambda m: m.group(1) + f' data-i18n="{key}">{text}</a>', html)
    if not n: report.append(f"MISS cls {key}")
    return new

def _wrap(html, cls, href, key):
    """Anchor whose text is followed by an arrow <span>↗</span>; wrap text in span."""
    pat = re.compile(r'(<a class="' + re.escape(cls) + r'" href="' + re.escape(href) + r'[^"]*")>(.*?)</a>', re.S)
    def repl(m):
        inner = m.group(2)
        m2 = re.match(r'\s*(.*?)(<span[^>]*>↗</span>)\s*$', inner, re.S)
        if m2:
            inner = f'<span data-i18n="{key}">{m2.group(1).strip()}</span> {m2.group(2)}'
        return m.group(1) + '>' + inner + '</a>'
    new, n = pat.subn(repl, html)
    if not n: report.append(f"MISS wrap {key}")
    return new

def h1_split(html, old, t1, k1, t2, k2, em2=False):
    if old not in html:
        report.append(f"MISS h1: {k1}"); return html
    if em2:
        new = (f'<h1 class="display h1"><span data-i18n="{k1}">{t1}</span><br/>'
               f'<em data-i18n="{k2}">{t2}</em></h1>')
    else:
        new = (f'<h1 class="display h1"><span data-i18n="{k1}">{t1}</span><br/>'
               f'<span data-i18n="{k2}">{t2}</span></h1>')
    return html.replace(old, new)

def li_wrap(html, num, text, key):
    old = f'<li><b>{num}</b> {text}</li>'
    new = f'<li><b>{num}</b> <span data-i18n="{key}">{text}</span></li>'
    if old not in html: report.append(f"MISS li: {key}")
    return html.replace(old, new)

# ---------- shared chrome ----------
def transform_shared(html):
    html = re.sub(r'(<meta content="(?:index,follow,max-image-preview:large|noindex,follow)" name="robots"/>)',
                  r'\1' + GSC, html, count=1)
    html = html.replace('<link href="assets/site.css" rel="stylesheet"/>',
                        '<link href="assets/site.css" rel="stylesheet"/>' + FONT_LINK)
    html = html.replace('<script defer="" src="assets/site.js"></script>',
                        '<script defer="" src="assets/site.js"></script><script defer="" src="assets/i18n.js"></script>')
    html = html.replace('<div class="navright">', '<div class="navright">' + LANG_SWITCH)
    html = annotate(html, "Compact machines. Thoughtful engineering. Built for the bench.", "topbar.tagline")
    html = _nav(html, "products.html", "Products", "nav.products")
    html = _nav(html, "applications.html", "Applications", "nav.applications")
    html = _nav(html, "engineering.html", "Engineering", "nav.engineering")
    html = _nav(html, "support.html", "Support", "nav.support")
    html = _nav(html, "about.html", "About", "nav.about")
    html = _nav(html, "contact.html", "Contact", "nav.contact")
    # nav CTA + mobile CTA
    html = re.sub(r'(<a class="navcta" href="[^"]*)">',
                  lambda m: m.group(1) + '" data-i18n="nav.cta">', html)
    html = re.sub(r'(<div class="mobile-cta"><a class="btn primary" href="[^"]*)">',
                  lambda m: m.group(1) + '" data-i18n="nav.cta">', html)
    # footer
    html = annotate(html, "Compact workshop machines for makers who care about the work, the setup and the space around it.", "footer.desc")
    for h4, key in [("Explore","footer.explore"),("Company","footer.company"),("Get in touch","footer.contact")]:
        html = annotate(html, h4, key)
    html = _foot(html, "products.html", "All machines", "footer.allmachines")
    html = _foot(html, "engineering.html", "Engineering approach", "footer.engineering")
    html = _foot(html, "about.html", "About Benchora", "footer.about")
    html = _foot(html, "support.html", "Support &amp; FAQs", "footer.support")
    html = annotate(html, "Email our team", "footer.email")
    html = html.replace('<p>Longgang District<br/>Shenzhen, China</p>',
                        '<p><span data-i18n="footer.location">Longgang District, Shenzhen, China</span></p>')
    html = annotate(html, "PRODUCT DETAILS AND CONFIGURATIONS SHOULD BE CONFIRMED IN WRITING BEFORE ORDERING.", "footer.note")
    # shared CTA band
    html = annotate(html, "Make room for better work.", "cta.title")
    html = annotate(html, "Tell us about your bench, materials and the work you need to do.", "cta.lead")
    html = _wrap(html, "btn", "contact.html", "cta.button")
    return html

# ---------- pages ----------
def page_index(html):
    html = annotate(html, "Compact workshop machines · Bench-first design", "index.eyebrow")
    html = h1_split(html, '<h1 class="display h1">Serious work.<br/><em>Smaller footprint.</em></h1>',
                    "Serious work.", "index.title1", "Smaller footprint.", "index.title2", em2=True)
    html = annotate(html, "Thoughtful grinding, sharpening and modular bench tools for makers building in real spaces — from a corner of the garage to a dedicated workshop.", "index.lead")
    html = _wrap(html, "btn primary", "products.html", "index.cta1")
    html = _cls(html, "btn light", "applications.html", "Find your workflow", "index.cta2")
    html = annotate(html, "Machine families", "index.s1")
    html = annotate(html, "Bench-first idea", "index.s2")
    html = annotate(html, "Configuration check", "index.s3")
    html = annotate(html, "A better fit for the workbench you already have.", "index.medialabel")
    html = annotate(html, "The Benchora point of view", "index.introEyebrow")
    html = annotate(html, "A machine should earn the space it takes.", "index.introTitle")
    html = annotate(html, "Not every workshop has room for industrial equipment. Not every maker wants to compromise on control, stability or capability.", "index.introBig")
    html = annotate(html, "Benchora focuses on compact machine platforms and practical workshop equipment. The goal is straightforward: make it easier to choose a tool that fits the work, the available bench space and the way you build.", "index.introP1")
    html = annotate(html, "We believe the buying experience should be as clear as the machine itself — with specifications, compatibility and order details explained before you commit.", "index.introP2")
    html = annotate(html, "The lineup", "index.lineupEyebrow")
    html = h1_split(html, '<h2 class="display h2">Three ways to build<br/>your bench.</h2>',
                    "Three ways to build", "index.lineupTitle1", "your bench.", "index.lineupTitle2")
    html = annotate(html, "Start with the kind of work you do. Compare the machine families, then confirm the exact configuration and package contents with our team.", "index.lineupLead")
    html = annotate(html, "Belt platform", "index.c1tag")
    html = annotate(html, "01 / Surface work", "index.c1eyebrow")
    html = annotate(html, "A compact belt-grinding platform for shaping, deburring and refining workshop parts.", "index.c1desc")
    html = _wrap(html, "text-link", "bg-200.html", "index.c1link")
    html = annotate(html, "Water-cooled", "index.c2tag")
    html = annotate(html, "02 / Controlled edge care", "index.c2eyebrow")
    html = annotate(html, "A water-cooled wheel platform for workshop edge maintenance and controlled material finishing.", "index.c2desc")
    html = _wrap(html, "text-link", "wg-150.html", "index.c2link")
    html = annotate(html, "Modular base", "index.c3tag")
    html = annotate(html, "03 / Flexible setup", "index.c3eyebrow")
    html = annotate(html, "A modular bench station designed to support a configurable set of workshop attachments.", "index.c3desc")
    html = _wrap(html, "text-link", "ms-01.html", "index.c3link")
    html = _cls(html, "btn", "products.html", "Compare all machines ↗", "index.compare")
    html = annotate(html, "Designed around real spaces", "index.featureEyebrow")
    html = annotate(html, "The bench is the starting point.", "index.featureTitle")
    html = annotate(html, "Small shops have constraints: shared surfaces, limited storage, changing projects and noise-sensitive environments. Good equipment should respect those realities.", "index.featureP")
    html = li_wrap(html, "01", "Compact footprint and clear setup requirements", "index.featureL1")
    html = li_wrap(html, "02", "Product information that helps you compare before buying", "index.featureL2")
    html = li_wrap(html, "03", "Parts, manuals and configuration questions addressed upfront", "index.featureL3")
    html = _cls(html, "btn light", "engineering.html", "Our engineering approach ↗", "index.featureBtn")
    html = annotate(html, "Choose by workflow", "index.flowEyebrow")
    html = annotate(html, "What are you making?", "index.flowTitle")
    html = annotate(html, "Different materials and tasks call for different machine characteristics. Use these starting points to narrow the conversation.", "index.flowLead")
    html = annotate(html, "Workflow 01", "index.flow1tag")
    html = annotate(html, "Surface preparation", "index.flow1title")
    html = annotate(html, "Workflow 02", "index.flow2tag")
    html = annotate(html, "Workshop edge care", "index.flow2title")
    html = annotate(html, "Workflow 03", "index.flow3tag")
    html = annotate(html, "Flexible bench setups", "index.flow3title")
    html = annotate(html, "Before you order", "index.faqEyebrow")
    html = annotate(html, "Clear answers first.", "index.faqTitle")
    html = annotate(html, "For US buyers, the exact electrical configuration, package contents and delivery terms matter. We encourage written confirmation before purchase.", "index.faqLead")
    html = _cls(html, "btn", "support.html", "Visit support &amp; FAQs ↗", "index.faqBtn")
    for text, key in [
      ("Will the machine run on a US outlet?", "index.faqQ1"),
      ("Do not assume. Ask us to confirm the exact model's nameplate voltage and frequency, plug type, grounding, power cord and applicable certifications before ordering.", "index.faqA1"),
      ("What comes in the box?", "index.faqQ2"),
      ("Package contents can vary by model and order configuration. Request a dated packing list showing the machine, accessories, consumables, manuals and any adapters included.", "index.faqA2"),
      ("How do shipping, duties and returns work?", "index.faqQ3"),
      ("These depend on destination and order details. Request a written quote covering freight, estimated delivery, applicable import charges, return destination and return costs.", "index.faqA3"),
      ("Can I order replacement parts?", "index.faqQ4"),
      ("Ask for the current parts list, compatible consumable sizes, part numbers, availability and ordering process for the specific model.", "index.faqA4"),
    ]: html = annotate(html, text, key)
    # P1-3: LCP hero image must not be lazy
    html = html.replace('<img alt="Benchora compact workshop machine lineup arranged on a maker workbench" decoding="async" loading="lazy" src="assets/hero.jpg"/>',
                        '<img alt="Benchora compact workshop machine lineup arranged on a maker workbench" decoding="async" src="assets/hero.jpg"/>')
    return html

def page_products(html):
    html = annotate(html, "Benchora / Products", "prod.crumb")
    html = annotate(html, "Machine families", "prod.eyebrow")
    html = h1_split(html, '<h1 class="display h1">Choose the tool<br/>for the work.</h1>',
                    "Choose the tool", "prod.title1", "for the work.", "prod.title2")
    html = annotate(html, "A focused lineup of compact workshop machines. Compare the working format, footprint and listed specifications — then confirm the exact build and package.", "prod.lead")
    html = annotate(html, "Belt grinding", "prod.c1tag")
    html = annotate(html, "01 / BG series", "prod.c1eyebrow")
    html = annotate(html, "Compact belt platform for shaping, deburring and surface refinement in small workshops.", "prod.c1desc")
    html = _cls(html, "text-link", "bg-200.html", "View machine details ↗", "prod.c1link")
    html = annotate(html, "Water-cooled", "prod.c2tag")
    html = annotate(html, "02 / WG series", "prod.c2eyebrow")
    html = annotate(html, "Water-cooled wheel platform for workshop edge maintenance and controlled finishing.", "prod.c2desc")
    html = _cls(html, "text-link", "wg-150.html", "View machine details ↗", "prod.c2link")
    html = annotate(html, "Modular station", "prod.c3tag")
    html = annotate(html, "03 / MS series", "prod.c3eyebrow")
    html = annotate(html, "Modular base for a configurable bench setup using compatible attachments.", "prod.c3desc")
    html = _cls(html, "text-link", "ms-01.html", "View machine details ↗", "prod.c3link")
    html = annotate(html, "At a glance", "prod.glanceEyebrow")
    html = annotate(html, "Compare the formats.", "prod.glanceTitle")
    html = annotate(html, "Figures below reflect the current supplied product information and should be confirmed against the final model revision before publication or ordering.", "prod.glanceLead")
    html = annotate(html, "* These are the currently supplied listing descriptions, not universal compatibility approvals. Confirm the exact production revision, consumables, workpiece limits and package in the current manual and written quotation.", "prod.note")
    return html

def product_page(html, slug):
    k = {"bg":"bg","wg":"wg","ms":"ms"}[slug]
    full = {"bg":"BG-200","wg":"WG-150","ms":"MS-01"}[slug]
    titles = {"bg":"A compact platform for surface work.",
              "wg":"A water-cooled approach to controlled edge care.",
              "ms":"One base. A configurable bench setup."}
    leads = {"bg":"The BG-200 is a bench-scale belt-grinding platform intended for shaping, deburring and refining workshop parts. Evaluate belt format, speed range, work support and dust extraction compatibility against the material and finish you need.",
             "wg":"The WG-150 pairs a compact wheel format with a water tray for workshop edge maintenance and controlled finishing. Confirm compatible wheels, work supports and the intended materials before selecting a configuration.",
             "ms":"The MS-01 is presented as a modular bench base designed to support compatible workshop attachments. Its value depends on which modules are available, how they attach and what each configuration is designed to do."}
    eyebrows = {"bg":"Belt platform · Compact belt grinder",
                "wg":"Water-cooled · Water-cooled bench platform",
                "ms":"Modular system · Modular bench station"}
    ogimg = {"bg":"belt.webp", "wg":"wet.webp", "ms":"kit.webp"}[slug]
    html = html.replace('content="https://benchora.dpdns.org/assets/hero.webp" property="og:image"',
                        f'content="https://benchora.dpdns.org/assets/{ogimg}" property="og:image"')
    h3s = {"bg":"Keep the setup understandable.","wg":"Understand the complete working setup.","ms":"Compatibility is part of the product."}
    ps = {"bg":"A useful product page should make the working format, adjustment range, consumable size and extraction interface easy to verify. Ask for the current manual and a full package list before choosing belts, accessories or adapters.",
          "wg":"Wheel specification is only one part of the decision. Confirm wheel material and grade, shaft/interface dimensions, included supports, water management details, replacement availability and the operating manual for the exact revision.",
          "ms":"Before ordering, request a current compatibility matrix showing each module, required fasteners or adapters, supported work envelope, setup instructions and which items are included in the quoted package."}
    btn1 = {"bg":"Ask about BG-200 ↗","wg":"Ask about WG-150 ↗","ms":"Ask about MS-01 ↗"}[slug]
    html = annotate(html, f"Machine overview / {full}", f"{k}.overview")
    html = annotate(html, eyebrows[slug], f"{k}.eyebrow")
    html = annotate(html, titles[slug], f"{k}.title")
    html = annotate(html, leads[slug], f"{k}.lead")
    html = annotate(html, h3s[slug], f"{k}.h3")
    html = annotate(html, ps[slug], f"{k}.p")
    html = _cls(html, "btn primary", "contact.html", btn1, f"{k}.btn1")
    html = _cls(html, "btn", "products.html", "Compare machines", f"{k}.btn2")
    html = annotate(html, "Specification note: values shown are from the currently supplied website product information. Confirm them against the latest production revision, nameplate, test records and written quotation before relying on them.", f"{k}.disclaimer")
    html = annotate(html, "Before choosing", f"{k}.faqEyebrow")
    html = annotate(html, "Check the details that matter.", f"{k}.faqTitle")
    return html

def page_applications(html):
    html = annotate(html, "Benchora / Applications", "app.crumb")
    html = annotate(html, "Start with the work", "app.eyebrow")
    html = h1_split(html, '<h1 class="display h1">Choose by workflow,<br/>not by buzzword.</h1>',
                    "Choose by workflow,", "app.title1", "not by buzzword.", "app.title2")
    html = annotate(html, "The right machine depends on your material, finish, working envelope, available space and the accessories that make the setup complete.", "app.lead")
    html = annotate(html, "Workflow 01 / BG-200", "app.a1eyebrow")
    html = annotate(html, "Surface preparation &amp; deburring", "app.a1title")
    html = annotate(html, "For workshop parts that need edge cleanup, surface refinement or repeatable material preparation, compare belt width, belt length, speed range, work support and dust extraction connection.", "app.a1p1")
    html = annotate(html, "Before selecting a belt, match abrasive type and grit to the material and finish requirements, and confirm the machine's guards and operating guidance.", "app.a1p2")
    html = _cls(html, "text-link", "bg-200.html", "Explore BG-200 ↗", "app.a1link")
    html = annotate(html, "Workflow 02 / WG-150", "app.a2eyebrow")
    html = annotate(html, "Workshop edge maintenance", "app.a2title")
    html = annotate(html, "Water-cooled systems may suit selected edge-care and finishing workflows where managing heat and keeping the working area controlled are important considerations.", "app.a2p1")
    html = annotate(html, "Confirm wheel material, grade, dimensions, compatible supports and maintenance requirements for the material and tool type. Follow the manufacturer's manual.", "app.a2p2")
    html = _cls(html, "text-link", "wg-150.html", "Explore WG-150 ↗", "app.a2link")
    html = annotate(html, "Workflow 03 / MS-01", "app.a3eyebrow")
    html = annotate(html, "Flexible bench configurations", "app.a3title")
    html = annotate(html, "A modular base can help organize a small work area when compatible attachments share a common mounting platform.", "app.a3p1")
    html = annotate(html, "Ask for a module matrix, changeover details, footprint for each setup and a clear list of what is included versus optional.", "app.a3p2")
    html = _cls(html, "text-link", "ms-01.html", "Explore MS-01 ↗", "app.a3link")
    html = annotate(html, "Selection checklist", "app.a4eyebrow")
    html = annotate(html, "Five questions before you choose", "app.a4title")
    html = annotate(html, "What material are you working with? What finish do you need? How much bench space is available? Which accessories are essential? What electrical configuration is verified for your location?", "app.a4p1")
    html = annotate(html, "Send these details with your inquiry so the team can respond against a real use case rather than a generic product description.", "app.a4p2")
    html = _cls(html, "text-link", "contact.html", "Discuss your setup ↗", "app.a4link")
    return html

def page_engineering(html):
    html = annotate(html, "Benchora / Engineering", "eng.crumb")
    html = annotate(html, "Design principles", "eng.eyebrow")
    html = h1_split(html, '<h1 class="display h1">Less footprint.<br/>More considered detail.</h1>',
                    "Less footprint.", "eng.title1", "More considered detail.", "eng.title2")
    html = annotate(html, "A compact machine is not simply a large machine made smaller. Its structure, adjustment, interfaces and serviceability have to work together.", "eng.lead")
    html = annotate(html, "01 / Structure", "eng.e1eyebrow")
    html = annotate(html, "Stability starts with the base.", "eng.e1title")
    html = annotate(html, "The bench is part of the machine system.", "eng.e1big")
    html = annotate(html, "Footprint, mass, mounting points and work support all affect how a machine fits into a small workshop. Evaluate the complete setup — including workpiece clearance, access to controls and the surface it sits on.", "eng.e1p")
    html = annotate(html, "02 / Drive &amp; control", "eng.e2eyebrow")
    html = annotate(html, "Know what the numbers mean.", "eng.e2title")
    html = annotate(html, "Power and speed only matter in context.", "eng.e2big")
    html = annotate(html, "Motor rating, speed range, duty cycle, load behavior and thermal limits should be read together. Ask for the model-specific nameplate, manual and test conditions rather than relying on an isolated headline number.", "eng.e2p")
    html = annotate(html, "03 / Interfaces", "eng.e3eyebrow")
    html = annotate(html, "Accessories are part of the system.", "eng.e3title")
    html = annotate(html, "A useful platform makes compatibility clear.", "eng.e3big")
    html = annotate(html, "Belt dimensions, wheel interfaces, dust ports, work rests, adapters and modular attachments determine what can be used. Request part numbers and a compatibility list before buying consumables or optional accessories.", "eng.e3p")
    html = annotate(html, "Evidence over adjectives", "eng.evEyebrow")
    html = annotate(html, "Show the test behind the claim.", "eng.evTitle")
    html = annotate(html, "Performance statements should be backed by a defined method, a specific model revision and repeatable results.", "eng.evLead")
    html = annotate(html, "Documentation", "eng.t1tag")
    html = annotate(html, "Model-specific specifications", "eng.t1title")
    html = annotate(html, "Real-world fit", "eng.t2tag")
    html = annotate(html, "Setup and clearance", "eng.t2title")
    html = annotate(html, "Serviceability", "eng.t3tag")
    html = annotate(html, "Parts and compatibility", "eng.t3title")
    return html

SUPPORT_FAQ = [
  ("Electrical compatibility", "Request a photo of the unit nameplate and written confirmation of voltage, frequency, current, plug type, grounding, cord and applicable safety certifications. Never infer compatibility from a product-family name."),
  ("Package contents", "Request an itemized packing list that identifies standard accessories, optional accessories, consumables, guards, adapters and the manual revision."),
  ("Shipping, duties and returns", "Ask for the shipping method, freight cost, estimated delivery window, import/tax responsibility, return destination, return freight responsibility and refund conditions."),
  ("Warranty", "Request the current written warranty document. Confirm duration, covered components, exclusions, claim process, who pays shipping and whether the terms differ by destination."),
  ("Spare parts and consumables", "Ask for a parts diagram or list, part numbers, compatible belt or wheel specifications, current availability and the process for placing replacement orders."),
  ("Manuals and maintenance", "Request the manual for the exact model revision, including setup, maintenance, inspection and safety instructions."),
]

def page_support(html):
    html = annotate(html, "Benchora / Support", "sup.crumb")
    html = annotate(html, "Before and after purchase", "sup.heroEyebrow")
    html = h1_split(html, '<h1 class="display h1">Support should be<br/>part of the product.</h1>',
                    "Support should be", "sup.title1", "part of the product.", "sup.title2")
    html = annotate(html, "Get the information needed to evaluate a machine, prepare your workshop and understand the parts and documentation available for your model.", "sup.heroLead")
    html = annotate(html, "US buyer checklist", "sup.checkEyebrow")
    html = annotate(html, "Confirm the complete order.", "sup.checkTitle")
    html = annotate(html, "Ask for one written response covering the exact model revision, electrical configuration, included package and delivery terms.", "sup.checkLead")
    html = annotate(html, "Need model-specific help?", "sup.contactEyebrow")
    html = annotate(html, "Send us the details.", "sup.contactTitle")
    html = annotate(html, "Include your country, intended application, model of interest and any configuration questions.", "sup.contactLead")
    html = _cls(html, "btn primary", "contact.html", "Contact Benchora ↗", "sup.contactBtn")
    # P1-5: FAQPage schema matching the six visible support FAQs
    faq_schema = {
      "@context": "https://schema.org", "@type": "FAQPage",
      "mainEntity": [{"@type": "Question", "name": q,
        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in SUPPORT_FAQ]
    }
    ld = '<script type="application/ld+json">' + json.dumps(faq_schema, ensure_ascii=False) + '</script>'
    html = html.replace('</head>', ld + '</head>')
    return html

def page_about(html):
    html = annotate(html, "Benchora / About", "about.crumb")
    html = annotate(html, "A focused tool brand", "about.eyebrow")
    html = h1_split(html, '<h1 class="display h1">Built around the<br/>space makers have.</h1>',
                    "Built around the", "about.title1", "space makers have.", "about.title2")
    html = annotate(html, "Benchora is developing a focused range of compact workshop machines for people who make, repair and refine things in real working spaces.", "about.lead")
    html = annotate(html, "Our point of view", "about.povEyebrow")
    html = annotate(html, "Useful beats complicated.", "about.povTitle")
    html = annotate(html, "A small workshop deserves equipment designed with the same care as a large one.", "about.povBig")
    html = annotate(html, "Benchora's direction is to keep the machine range focused and make the details easier to understand: working format, accessories, electrical configuration, documentation and service path.", "about.p1")
    html = annotate(html, "We are based in Shenzhen, China, and work with customers and partners who value practical equipment and clear product information.", "about.p2")
    html = annotate(html, "A note on our story:", "about.notice")
    return html

def page_contact(html):
    html = annotate(html, "Benchora / Contact", "contact.crumb")
    html = annotate(html, "Start a conversation", "contact.eyebrow")
    html = h1_split(html, '<h1 class="display h1">Tell us about<br/>your workbench.</h1>',
                    "Tell us about", "contact.title1", "your workbench.", "contact.title2")
    html = annotate(html, "Share the material, workflow, available space and model you are considering. We can help clarify specifications and the configuration questions to resolve before ordering.", "contact.lead")
    html = annotate(html, "Benchora team", "contact.cardEyebrow")
    html = annotate(html, "Let's get specific.", "contact.cardTitle")
    html = annotate(html, "Email", "contact.emailLabel")
    html = annotate(html, "Location", "contact.locationLabel")
    html = html.replace('<p>Longgang District<br/>Shenzhen, China</p>',
                        '<p><span data-i18n="footer.location">Longgang District, Shenzhen, China</span></p>')
    html = annotate(html, "For US orders", "contact.usLabel")
    html = annotate(html, "Ask us to confirm the exact electrical configuration, package contents, shipping terms and written warranty before payment.", "contact.usP")
    html = annotate(html, "Name *", "contact.name")
    html = annotate(html, "Email *", "contact.email")
    html = annotate(html, "Country / region", "contact.country")
    html = annotate_ph(html, "e.g. United States", "contact.countryPh")
    html = annotate(html, "Machine of interest", "contact.model")
    html = annotate(html, "Select a machine", "contact.modelEmpty")
    html = annotate(html, "Not sure yet", "contact.model4")
    html = annotate(html, "OEM / distribution", "contact.model5")
    html = annotate(html, "What are you making or working on?", "contact.workLabel")
    html = annotate_ph(html, "Materials, workflow, available bench space, finish requirements...", "contact.workPh")
    html = annotate(html, "Questions to confirm", "contact.questionsLabel")
    html = annotate_ph(html, "Power configuration, package contents, accessories, shipping, warranty, parts...", "contact.questionsPh")
    html = html.replace('<button class="btn primary" type="submit">Send inquiry <span class="arrow">↗</span></button>',
                        '<button class="btn primary" type="submit"><span data-i18n="contact.send">Send inquiry</span> <span class="arrow">↗</span></button>')
    html = annotate(html, "When enabled, Netlify Forms stores your inquiry. The submission may also include limited source-attribution metadata such as campaign tags, referring site and pages visited during this session. Do not include sensitive personal information.", "contact.note")
    # P0-2: keep legacy Netlify form name so the existing email notification survives
    html = html.replace('name="benchora-inquiry"', 'name="contact"')
    html = html.replace('value="benchora-inquiry"', 'value="contact"')
    return html

def page_thankyou(html):
    html = annotate(html, "Message submitted", "ty.eyebrow")
    html = h1_split(html, '<h1 class="display h1">Thank you.<br/>We have your inquiry.</h1>',
                    "Thank you.", "ty.title1", "We have your inquiry.", "ty.title2")
    html = annotate(html, "Your browser has submitted the form. Netlify Forms must be enabled for this site to store the inquiry; the team can then review the message and its available source-attribution fields. You can return to the product pages or email the team directly.", "ty.lead")
    html = _cls(html, "btn primary", "index.html", "Back to Benchora ↗", "ty.btn")
    # P1-1: thin conversion page must not be indexed
    html = html.replace('<meta content="index,follow,max-image-preview:large" name="robots"/>',
                        '<meta content="noindex,follow" name="robots"/>')
    return html

def page_404(html):
    html = annotate(html, "This page is off the bench.", "e404.title")
    html = annotate(html, "The page may have moved, or the address may be incorrect.", "e404.lead")
    html = annotate(html, "Return to the homepage ↗", "e404.btn")
    return html

PAGES = {
  "index.html": (page_index, True),
  "products.html": (page_products, True),
  "bg-200.html": (lambda h: product_page(h, "bg"), True),
  "wg-150.html": (lambda h: product_page(h, "wg"), True),
  "ms-01.html": (lambda h: product_page(h, "ms"), True),
  "applications.html": (page_applications, True),
  "engineering.html": (page_engineering, True),
  "support.html": (page_support, True),
  "about.html": (page_about, True),
  "contact.html": (page_contact, True),
  "thank-you.html": (page_thankyou, True),
  "404.html": (page_404, False),
}

for fname, (fn, shared) in PAGES.items():
    f = SITE / fname
    html = f.read_text(encoding="utf-8")
    if shared: html = transform_shared(html)
    html = fn(html)
    f.write_text(html, encoding="utf-8")
    print(f"processed {fname}")

# P0-2: legacy Netlify form name 'contact' (existing email notification bound to it)
jsf = SITE / "assets" / "site.js"
js = jsf.read_text(encoding="utf-8")
js = js.replace('form[name="benchora-inquiry"]', 'form[name="contact"]')
jsf.write_text(js, encoding="utf-8")

# P1-4: CSS font @import removed; fonts loaded via <link> in HTML head
cssf = SITE / "assets" / "site.css"
css = cssf.read_text(encoding="utf-8")
css = re.sub(r'@import\s+url\([^)]*\);?\n?', '', css)
css += ("\n.lang-switch{display:flex;gap:2px;border:1px solid var(--line);border-radius:999px;padding:2px}"
        ".lang-switch button{border:0;background:transparent;font:600 10px var(--mono);letter-spacing:.08em;padding:5px 10px;cursor:pointer;color:var(--muted);border-radius:999px}"
        ".lang-switch button.on{background:var(--ink);color:#fff}")
cssf.write_text(css, encoding="utf-8")

# P1-7: add HSTS + relaxed CSP to the /* header block
hf = SITE / "_headers"
h = hf.read_text(encoding="utf-8")
if "Strict-Transport-Security" not in h:
    h = h.replace("  Permissions-Policy: camera=(), microphone=(), geolocation=()",
                  "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
                  "  Strict-Transport-Security: max-age=31536000; includeSubDomains\n"
                  "  Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; script-src 'self'; connect-src 'self'")
hf.write_text(h, encoding="utf-8")

if report:
    print("\n--- MISS REPORT ---")
    for r in report: print(r)
sys.exit(1 if report else 0)
