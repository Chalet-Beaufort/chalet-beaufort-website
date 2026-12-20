#!/usr/bin/env python3
"""Builds the Chalet Beaufort site (English + French) from the master page.
Usage: python3 build_site.py MASTER_HTML OUTPUT_DIR
Master = the English page with photos embedded (chalet-beaufort.html)."""
import re, sys, os, json, base64, html as H
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fr_strings as F

DOMAIN = "https://stayat-chaletbeaufort.com/"
IMG = DOMAIN + "images/photo-01.jpg"

def extract_images(h, outdir):
    os.makedirs(os.path.join(outdir, "images"), exist_ok=True)
    c = [0]
    def rep(m):
        c[0] += 1; n = "photo-%02d.jpg" % c[0]
        open(os.path.join(outdir, "images", n), "wb").write(base64.b64decode(m.group(1)))
        return 'src="images/' + n + '"'
    return re.sub(r'src="data:image/jpeg;base64,([A-Za-z0-9+/=]+)"', rep, h), c[0]

def hreflang(h, lang):
    en, fr = DOMAIN, DOMAIN + "fr/"
    canon = fr if lang == "fr" else en
    h = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % canon, h, count=1)
    h = re.sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % canon, h, count=1)
    alt = ('<link rel="alternate" hreflang="en" href="%s">\n<link rel="alternate" hreflang="fr" href="%s">\n'
           '<link rel="alternate" hreflang="x-default" href="%s">\n') % (en, fr, en)
    return h.replace('<link rel="canonical"', alt + '<link rel="canonical"', 1)

SWITCH_CSS = (".lang{margin-left:26px;display:inline-flex;align-items:center;gap:12px}"
  ".lang a,.lang .cur{display:inline-flex;line-height:0;margin:0}nav .lang a{margin:0}"
  ".lang svg{display:block;width:28px;height:auto;border:1px solid var(--line);border-radius:2px}"
  ".lang a{opacity:.6}.lang a:hover{opacity:1}"
  ".lang .cur svg{outline:2px solid var(--accent);outline-offset:2px}\n")

UK = ('<svg viewBox="0 0 60 30" aria-hidden="true"><clipPath id="ukc"><path d="M30,15 h30 v15 z v15 h-30 z h-30 v-15 z v-15 h30 z"/></clipPath>'
      '<path d="M0,0 v30 h60 v-30 z" fill="#012169"/><path d="M0,0 L60,30 M60,0 L0,30" stroke="#fff" stroke-width="6"/>'
      '<path d="M0,0 L60,30 M60,0 L0,30" clip-path="url(#ukc)" stroke="#C8102E" stroke-width="4"/>'
      '<path d="M30,0 v30 M0,15 h60" stroke="#fff" stroke-width="10"/><path d="M30,0 v30 M0,15 h60" stroke="#C8102E" stroke-width="6"/></svg>')
FR = ('<svg viewBox="0 0 3 2" aria-hidden="true"><rect width="1" height="2" fill="#0055A4"/><rect x="1" width="1" height="2" fill="#fff"/>'
      '<rect x="2" width="1" height="2" fill="#EF4135"/></svg>')

def add_switcher(h, lang):
    if lang == "en":
        sw = ('<span class="lang"><span class="cur" role="img" aria-label="English" title="English">' + UK + '</span>'
              '<a href="fr/" hreflang="fr" lang="fr" aria-label="Fran\u00e7ais" title="Fran\u00e7ais">' + FR + '</a></span>')
    else:
        sw = ('<span class="lang"><a href="../" hreflang="en" lang="en" aria-label="English" title="English">' + UK + '</a>'
              '<span class="cur" role="img" aria-label="Fran\u00e7ais" title="Fran\u00e7ais">' + FR + '</span></span>')
    assert "</span></nav>" in h
    h = h.replace("</span></nav>", sw + "</span></nav>", 1)
    return h.replace("footer{padding", SWITCH_CSS + "footer{padding", 1)

def fix(s):
    s = re.sub(r"(?<=\S) ([:;?!»%€])", "\u00a0\\1", s)
    return s.replace("« ", "«\u00a0")

def to_french(h, img_prefix="", avail_prefix="", used=None):
    blocks = []
    def stash(m):
        blocks.append(m.group(0)); return "@@B%d@@" % (len(blocks) - 1)
    h = re.sub(r"<script[^>]*>.*?</script>|<style[^>]*>.*?</style>", stash, h, flags=re.S)
    parts = re.split(r"(<!--.*?-->|<[^>]+>)", h, flags=re.S)
    out = []
    for p in parts:
        if p.startswith("<"):
            out.append(p); continue
        txt = " ".join(H.unescape(p).split())
        if txt in F.TEXT:
            if used is not None: used.add(txt)
            lead = re.match(r"\s*", p).group(0); trail = re.search(r"\s*$", p).group(0)
            out.append(lead + H.escape(fix(F.TEXT[txt]), quote=False) + trail)
        else:
            out.append(p)
    h = "".join(out)
    # attributes
    def alt(m):
        k = H.unescape(m.group(2))
        if k in F.TEXT:
            if used is not None: used.add(k)
            return '%s="%s"' % (m.group(1), H.escape(F.TEXT[k], quote=True))
        if k in F.ARIA: return '%s="%s"' % (m.group(1), F.ARIA[k])
        return m.group(0)
    h = re.sub(r'\b(alt|aria-label)="([^"]*)"', alt, h)
    h = h.replace('<html lang="en">', '<html lang="fr">', 1)
    h = h.replace("src=\"images/", 'src="' + img_prefix + 'images/')
    # head
    en_title = "Chalet Beaufort – Ski Chalet in Saint-Martin-de-Belleville"
    m = re.search(r'<meta name="description" content="([^"]*)">', h); en_desc = m.group(1)
    h = h.replace("<title>" + en_title + "</title>", "<title>" + F.TITLE + "</title>", 1)
    h = h.replace(en_desc, F.DESC)  # meta description, og:description, twitter:description
    h = h.replace('content="' + en_title + '"', 'content="' + F.TITLE + '"')
    h = h.replace('og:locale" content="en_GB"', 'og:locale" content="fr_FR"')
    # scripts
    def restore(m):
        b = blocks[int(m.group(1))]
        if "application/ld+json" in b:
            mm = re.match(r"(<script[^>]*>)(.*?)(</script>)", b, flags=re.S)
            d = json.loads(mm.group(2)); d["description"] = F.DESC; d["inLanguage"] = "fr"
            d["url"] = DOMAIN + "fr/"
            for a in d["containsPlace"]["amenityFeature"]: a["name"] = F.AMENITIES.get(a["name"], a["name"])
            return mm.group(1) + json.dumps(d, ensure_ascii=False) + mm.group(3)
        if "<script" in b[:8]:
            for en, fr in F.JS:
                if en in b:
                    b = b.replace(en, fr)
                    if used is not None: used.add(("JS", en))
            b = b.replace('fetch("availability.json?t=', 'fetch("' + avail_prefix + 'availability.json?t=')
        return b
    return re.sub(r"@@B(\d+)@@", restore, h)

def sitemap():
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
      + "".join('  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n    <xhtml:link rel="alternate" hreflang="en" href="%s"/>\n    <xhtml:link rel="alternate" hreflang="fr" href="%s"/>\n  </url>\n' % (u, "2026-12-19", DOMAIN, DOMAIN + "fr/") for u in (DOMAIN, DOMAIN + "fr/"))
      + "</urlset>\n")

def build(master, outdir):
    h = open(master, encoding="utf-8").read()
    # --- full site (images as files) ---
    s, n = extract_images(h, outdir)
    assert "var RELAY=false" in s
    s = s.replace("var RELAY=false", "var RELAY=true", 1)
    s = s.replace("<!--SEO_IMAGE-->", '<meta property="og:image" content="%s">\n<meta name="twitter:image" content="%s">' % (IMG, IMG), 1)
    m = re.search(r'(<script type="application/ld\+json">)(.*?)(</script>)', s, flags=re.S)
    d = json.loads(m.group(2)); d["image"] = IMG
    s = s[:m.start(2)] + json.dumps(d, ensure_ascii=False) + s[m.end(2):]
    en = add_switcher(hreflang(s, "en"), "en")
    used = set()
    fr = to_french(add_switcher(hreflang(s, "fr"), "fr"), "../", "../", used)
    fr = fr.replace('<link rel="alternate" hreflang="en" href="%s">' % DOMAIN, '<link rel="alternate" hreflang="en" href="%s">' % DOMAIN)
    os.makedirs(os.path.join(outdir, "fr"), exist_ok=True)
    open(os.path.join(outdir, "index.html"), "w", encoding="utf-8").write(en)
    open(os.path.join(outdir, "fr", "index.html"), "w", encoding="utf-8").write(fr)
    open(os.path.join(outdir, "sitemap.xml"), "w", encoding="utf-8").write(sitemap())
    unused = [k for k in F.TEXT if k not in used]
    unused_js = [en_ for en_, _ in F.JS if ("JS", en_) not in used]
    return n, unused, unused_js

if __name__ == "__main__":
    n, unused, ujs = build(sys.argv[1], sys.argv[2])
    print(n, "images; unused text keys:", unused, "; unused JS keys:", ujs)
