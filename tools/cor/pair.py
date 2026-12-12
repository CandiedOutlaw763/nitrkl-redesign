"""Builds the two ANRF - PAIR SAHEE Consortium pages (/PAIR/Index.html/ and /PAIR/Conclave2026/index.html/) from the
official copies saved in tools/cor/official/, in the look shared with the Academic Centres pages. The official pages are
a stand-alone mini-site; the text, order, people, links and schedule are kept, while the layout is the site's own.
Not carried over: the countdown clock (nothing on the site moves by itself) and the embedded Google map (replaced by
plain map links). Run from the repo root: python tools/cor/pair.py"""
import html as H
import os
import re
import sys
from urllib.parse import quote_plus

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cdc"))
import cdc  # noqa: E402
from cdc import esc, initials, tracked, wrap  # noqa: E402

SITE = cdc.SITE
LIST = cdc.LIST
OFF = "https://www.nitrkl.ac.in"
MAIN = "/PAIR/Index.html/"
CONC = "/PAIR/Conclave2026/index.html/"
HERO = "/assets/images/gallery3-hd.webp"  # a campus photo (the mini-site has no photo banner)
CRUMB_MAIN = '<li>Academic</li><li>Centres of Research</li><li aria-current="page">ANRF - PAIR SAHEE Consortium</li>'
CRUMB_CONC = ('<li>Academic</li><li><a href="%s">ANRF - PAIR SAHEE Consortium</a></li>'
              '<li aria-current="page">Research Impact Conclave 2026</li>' % MAIN)
LABEL = r'class="(?:section-label|section-eyebrow|card-eyebrow)[^"]*"[^>]*>\s*(?:<span></span>)?(.*?)</span>'


def T(s):
    """Plain text of an html fragment, spaces collapsed."""
    s = re.sub(r"<br\s*/?>", " ", s or "")
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    s = re.sub(r"<(script|style)\b.*?</\1>", "", s, flags=re.S)
    return s[s.index("<main"):s.index("</main>")]


def section(s, mark):
    """The official <section> whose opening tag contains mark."""
    a = s.index(mark)
    a = s.rindex("<section", 0, a)
    b = s.find("<section", a + 8)
    return s[a:b if b > 0 else len(s)]


def blocks(s, cls):
    """The pieces of s that start at each element with this exact class list."""
    return re.split(r'<(?:article|div)\s+class="%s"' % re.escape(cls), s)[1:]


def first(pat, s, default=""):
    m = re.search(pat, s, flags=re.S)
    return T(m.group(1)) if m else default


def href(s):
    m = re.search(r'<a\s[^>]*?href="([^"]+)"', s, flags=re.S)
    return H.unescape(m.group(1)) if m else ""


def media(src, base):
    """Our copy of an official picture (the mini-site writes some paths with backslashes), or None."""
    if not src or src.startswith("http"):
        return None
    p = "/media" + base + src.replace("\\", "/") + ".webp"
    return p if os.path.exists(os.path.join(SITE, p.lstrip("/"))) else None


def img(s):
    m = re.search(r'<img\s[^>]*?src="([^"]+)"', s, flags=re.S)
    return m.group(1) if m else ""


# official file sizes (from the official server's response headers), shown with every download (GIGW 5.1.6)
SIZES = {"ANRF_Agriculture.pdf": "PDF, 48 KB", "ANRF_Health.pdf": "PDF, 48 KB", "ANRF_Energy.pdf": "PDF, 48 KB",
         "ANRF_Environment.pdf": "PDF, 48 KB", "PosterTemplateandGuidelines.pdf": "PDF, 832 KB", "schedule.jpg": "JPG, 7.7 MB"}


def ext(url, text, cls="pr-ext"):
    """A link to another site, shown with an icon and said so for screen readers. Links that leave the institute's
    own sites ask first, through the site-wide "outside-link" confirmation (GIGW 5.4.4)."""
    own = re.match(r"https?://([\w-]+\.)*nitrkl\.ac\.in(/|$)", url)
    return ('<a class="%s%s" href="%s" rel="noopener">%s<span class="cx-vh"> (external site)</span>'
            '<i class="bi bi-box-arrow-up-right" aria-hidden="true"></i></a>'
            % (cls, "" if own else " outside-link", esc(url), esc(text)))


def thumb(src, size):
    """DBIM checklist 31: thumbnails under 100 KB. A photo over that gets a copy at twice its display size beside it."""
    path = os.path.join(SITE, src.lstrip("/"))
    if os.path.getsize(path) <= 100 * 1024:
        return src
    small = src[:-len(".webp")] + ".thumb.webp"
    out = os.path.join(SITE, small.lstrip("/"))
    if not os.path.exists(out):
        from PIL import Image
        im = Image.open(path).convert("RGB")
        im.thumbnail((size * 2, size * 2 * im.height // im.width or size * 2))
        im.save(out, "WEBP", quality=82, method=6)
    return small


def face(src, name, size=88, cls="pr-face"):
    if src:
        src = thumb(src, size)
        return '<img class="%s" src="%s" alt="" width="%d" height="%d" loading="lazy" decoding="async"/>' % (cls, src, size, size)
    return '<span class="%s pr-face-i" aria-hidden="true">%s</span>' % (cls, initials(name))


def figs(items):
    return '<ul class="pr-figs">%s</ul>' % "".join(
        '<li><b>%s</b><span>%s</span></li>' % (esc(n), esc(t)) for n, t in items)


def themes(cards, cls):
    out = []
    for i, (num, title, text, focus) in enumerate(cards):
        out.append('<li class="pr-theme pr-theme--%d"><span class="pr-theme-n" aria-hidden="true">%s</span>'
                   '<span class="pr-eyebrow">Research Theme</span>'
                   '<h3 class="pr-h3">%s</h3><p>%s</p><ul class="pr-tags">%s</ul></li>'
                   % (i + 1, esc(num), esc(title), esc(text), "".join("<li>%s</li>" % esc(f) for f in focus)))
    return '<ol class="pr-themes %s">%s</ol>' % (cls, "".join(out))


# ---------------------------------------------------------------- the consortium page

def main_parts():
    s = official("PAIR_Index")
    hero = section(s, 'class="hero-section"')
    p = [T(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", hero, flags=re.S)]
    stats = [(first(r"<strong>(.*?)</strong>", b), first(r"<span>(.*?)</span>", b))
             for b in blocks(section(s, 'class="stats-section"'), "stat-item reveal")]
    ov = section(s, 'id="overview"')
    about = {
        "eyebrow": first(LABEL, ov),
        "title": first(r"<h2[^>]*>(.*?)</h2>", ov),
        "sub": first(r'<h2[^>]*>.*?</h2>\s*<p[^>]*>(.*?)</p>', ov),
        "paras": [T(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", ov.split('class="overview-network"')[0], flags=re.S)][1:],
        "net": [(img(ov[ov.index('class="network-center"'):]), "", first(r'class="network-center".*?<strong>(.*?)</strong>', ov))]
               + [(img(b), first(r'alt="([^"]*)"', b), first(r"<(?:span|p|strong)[^>]*>(.*?)</(?:span|p|strong)>", b))
                  for b in blocks(ov, "partner-logo")],
        "net_label": first(r'class="card-eyebrow"[^>]*>(.*?)</span>', ov),
        "net_foot": [T(x) for x in re.findall(r"<span>(.*?)</span>", ov.split('class="overview-card-bottom"')[1], flags=re.S)],
    }
    cons = section(s, 'id="consortium"')
    theme_cards = [(first(r'class="theme-number"[^>]*>(.*?)</', b), first(r"<h3[^>]*>(.*?)</h3>", b),
                    first(r"<p[^>]*>(.*?)</p>", b),
                    [T(x) for x in re.findall(r"<span>(.*?)</span>", b.split('class="theme-focus"')[1], flags=re.S)])
                   for b in blocks(cons, "theme-card agriculture reveal") + blocks(cons, "theme-card health reveal")
                   + blocks(cons, "theme-card energy reveal") + blocks(cons, "theme-card environment reveal")]
    net = section(s, 'id="partners"')
    hub_html = net[:net.index('class="spoke-card"')]
    hub = (img(hub_html), first(r"<h3[^>]*>(.*?)</h3>", hub_html), first(r'class="institution-location"[^>]*>(.*?)</p>', hub_html)
           or first(r"<h3[^>]*>.*?</h3>\s*<p[^>]*>(.*?)</p>", hub_html), href(hub_html))
    spokes = [(first(r'class="spoke-number"[^>]*>(.*?)</', b), img(b), first(r"<h3[^>]*>(.*?)</h3>", b),
               first(r'class="institution-location"[^>]*>(.*?)</p>', b), href(b)) for b in blocks(net, "spoke-card")]
    lead = section(s, 'id="leadership"')
    top = lead[:lead.index('class="leadership-theme-card')]
    directors = [(img(b), first(r"<h3[^>]*>(.*?)</h3>", b), first(r'class="leadership-role"[^>]*>(.*?)</', b),
                  first(r"<h3[^>]*>.*?</h3>\s*<p[^>]*>(.*?)</p>", b), href(b))
                 for b in re.split(r'<div\s+class="(?:director|deputy)-card[^"]*"', top)[1:]]
    theme_leads = []
    for b in blocks(lead, "leadership-theme-card reveal"):
        people = [(img(x), first(r"<h4[^>]*>(.*?)</h4>", x), first(r'class="person-role"[^>]*>(.*?)</', x), href(x))
                  for x in re.split(r'<div\s+class="leadership-person', b)[1:]]
        theme_leads.append((first(r"<span>(.*?)</span>", b), first(r"<h3[^>]*>(.*?)</h3>", b), people))
    pis_html = section(s, 'id="spoke-leadership"')
    pis = [(first(r'class="spoke-pi-number"[^>]*>(.*?)</', b), img(b), first(r"<h3[^>]*>(.*?)</h3>", b),
            first(r'class="spoke-pi-institution"[^>]*>(.*?)</p>', b), first(r'class="spoke-pi-location"[^>]*>(.*?)</p>', b),
            href(b)) for b in blocks(pis_html, "spoke-pi-card reveal")]
    pis_head = (first(LABEL, pis_html), first(r"<h3[^>]*>(.*?)</h3>", pis_html),
                first(r"<h3[^>]*>.*?</h3>\s*<p[^>]*>(.*?)</p>", pis_html))
    ev = s[s.rindex("<section"):]
    event = (first(LABEL, ev) or first(r"<span[^>]*>(.*?)</span>", ev),
             first(r"<h2[^>]*>(.*?)</h2>", ev), first(r"<h3[^>]*>(.*?)</h3>", ev), first(r"<h3[^>]*>.*?</h3>\s*<p[^>]*>(.*?)</p>", ev),
             first(r"<a\s[^>]*>(.*?)</a>", ev))
    return dict(hero=p, stats=stats, about=about, cons=cons, theme_cards=theme_cards, hub=hub, spokes=spokes,
                lead=lead, directors=directors, theme_leads=theme_leads, pis=pis, pis_head=pis_head, event=event)


def sec(id_, title, inner):
    """A section; the mini-site's small label (from head()) goes above the heading, its summary stays below."""
    m = re.match(r'(<p class="pr-kicker">.*?</p>)?', inner)
    kicker = m.group(1) or ""
    return ('<section class="cx-sec pr-sec" aria-labelledby="%s">%s<h2 class="cx-h2" id="%s">%s</h2>%s</section>'
            % (id_, kicker, id_, esc(title), inner[len(kicker):]))


def head(eyebrow, sub):
    out = '<p class="pr-kicker">%s</p>' % esc(cap(eyebrow) if eyebrow.isupper() else eyebrow) if eyebrow else ""
    return out + ('<p class="pr-sub">%s</p>' % esc(sub) if sub else "")


def main_body():
    m = main_parts()
    have = tracked()
    out = []
    # the mini-site's opening: what the consortium is, and a way to the Conclave
    hero = m["hero"]
    out.append('<div class="pr-open"><p class="pr-open-k">%s</p><p class="pr-open-t">%s</p><p>%s</p>'
               '<p class="pr-btns"><a class="pr-btn" href="#prAbout">Explore Consortium</a>'
               '<a class="pr-btn pr-btn--soft" href="%s">View Conclave</a></p></div>'
               % ("ANRF - PAIR", esc(hero[0]), esc(hero[1]), CONC))
    out.append(figs(m["stats"]))
    a = m["about"]
    net = "".join('<li>%s<span>%s</span></li>' % (
        '<img src="%s" alt="" width="56" height="56" loading="lazy" decoding="async"/>' % media(src, "/PAIR/") if media(src, "/PAIR/")
        else '<span class="pr-logo-i" aria-hidden="true">%s</span>' % initials(name), esc(name)) for src, alt, name in a["net"])
    out.append(sec("prAbout", a["title"], head(a["eyebrow"], a["sub"]) +
                   '<div class="pr-about"><div class="cx-txt">%s<p><a class="pr-more" href="#prThemes">Explore Research Themes</a></p></div>'
                   '<figure class="pr-net"><figcaption>%s</figcaption><ul>%s</ul><p class="pr-net-f">%s</p></figure></div>'
                   % ("".join("<p>%s</p>" % esc(p) for p in a["paras"]), esc(cap(a["net_label"])), net,
                      " · ".join(map(esc, a["net_foot"])))))
    cons = m["cons"]
    out.append(sec("prThemes", first(r"<h2[^>]*>(.*?)</h2>", cons),
                   head(first(LABEL, cons), first(r"<h2[^>]*>.*?</h2>\s*<p[^>]*>(.*?)</p>", cons))
                   + themes(m["theme_cards"], "")))
    # one hub, seven spokes
    hsrc, hname, hloc, hurl = m["hub"]
    logo = lambda src: ('<img class="pr-inst-l" src="%s" alt="" width="64" height="64" loading="lazy" decoding="async"/>' % media(src, "/PAIR/")
                        if media(src, "/PAIR/") else '<span class="pr-inst-l pr-logo-i" aria-hidden="true">NIT</span>')
    insts = ['<li class="pr-inst pr-inst--hub">%s<div><span class="pr-eyebrow">Hub Institution</span><h3 class="pr-h3">%s</h3>'
             '<p>%s</p>%s</div></li>' % (logo(hsrc), esc(hname), esc(hloc), ext(hurl, "Visit Website"))]
    for num, src, name, loc, url in m["spokes"]:
        insts.append('<li class="pr-inst"><span class="pr-inst-n" aria-hidden="true">%s</span>%s<div><span class="pr-eyebrow">Spoke Institution</span>'
                     '<h3 class="pr-h3">%s</h3><p>%s</p>%s</div></li>' % (esc(num), logo(src), esc(name), esc(loc), ext(url, "Visit Website")))
    net_s = section(official("PAIR_Index"), 'id="partners"')
    out.append(sec("prNet", first(r"<h2[^>]*>(.*?)</h2>", net_s),
                   head(first(LABEL, net_s), first(r"<h2[^>]*>.*?</h2>\s*<p[^>]*>(.*?)</p>", net_s))
                   + '<ul class="pr-insts">%s</ul>' % "".join(insts)))
    # leadership
    lead = m["lead"]
    dirs = "".join('<li class="pr-lead">%s<div><span class="pr-eyebrow">%s</span><b class="pr-lead-n"><a href="%s">%s</a></b>'
                   '<span class="pr-lead-o">%s</span></div></li>'
                   % (face(media(src, "/PAIR/"), name, 96), esc(cap(role)), esc(cdc.profile(url)), esc(name), esc(org))
                   for src, name, role, org, url in m["directors"])
    tl = []
    for i, (num, title, people) in enumerate(m["theme_leads"]):
        ppl = "".join('<li class="pr-tp">%s<div><span class="pr-eyebrow">%s</span><b><a href="%s">%s</a></b></div></li>'
                      % (face(media(src, "/PAIR/"), name, 64), esc(cap(role)), esc(cdc.profile(url)), esc(name))
                      for src, name, role, url in people)
        tl.append('<li class="pr-tl pr-theme--%d"><div class="pr-tl-h"><b aria-hidden="true">%s</b><span>%s</span>'
                  '<h3 class="pr-h3">%s</h3></div><ul>%s</ul></li>'
                  % (i + 1, esc(num.split()[-1]), esc(cap(num)), esc(title), ppl))
    out.append(sec("prLead", first(r"<h2[^>]*>(.*?)</h2>", lead),
                   head(first(LABEL, lead), first(r"<h2[^>]*>.*?</h2>\s*<p[^>]*>(.*?)</p>", lead))
                   + '<ul class="pr-leads">%s</ul><ol class="pr-tls">%s</ol>' % (dirs, "".join(tl))))
    k, title, sub = m["pis_head"]
    pis = "".join('<li class="pr-pi"><span class="pr-inst-n" aria-hidden="true">%s</span>%s<div><span class="pr-eyebrow">Principal Investigator</span>'
                  '<b class="pr-lead-n">%s</b><span class="pr-lead-o">%s</span><span class="pr-pi-loc">%s</span>%s</div></li>'
                  % (esc(num), face(media(src, "/PAIR/"), name, 72), esc(name), esc(inst), esc(loc), ext(url, "View Profile"))
                  for num, src, name, inst, loc, url in m["pis"])
    out.append(sec("prPis", title, head(k, sub) + '<ol class="pr-pis">%s</ol>' % pis))
    ek, et, es, ep, ea = m["event"]
    out.append('<aside class="pr-event" aria-labelledby="prEvent"><span class="pr-eyebrow">%s</span><h2 class="cx-h2" id="prEvent">%s</h2>'
               '<p class="pr-event-s">%s</p><p>%s</p><a class="pr-btn" href="%s">%s</a></aside>'
               % (esc(ek), esc(et), esc(es), esc(ep), CONC, esc(ea)))
    return "".join(out)


# ---------------------------------------------------------------- the Conclave page

def conc_parts():
    s = official("PAIR_Conclave2026")
    hero = section(s, 'class="hero"')
    about = section(s, 'class="section about"')
    return s, hero, about


def cap(t):
    """Title case for the mini-site's all-capital labels, keeping acronyms and Roman numerals."""
    keep = {"ANRF", "NIT", "PAIR", "SAHEE", "PHD", "AI"}
    return " ".join(w if w in keep or re.fullmatch(r"[IVX]+", w) else "-".join(x.capitalize() for x in w.split("-"))
                    for w in t.split())


def sched_rows(day):
    """Each row of a day: time, session label, then its parts in the official order."""
    rows = []
    tok = re.compile(r'<h4[^>]*>(?P<h>.*?)</h4>|<(?:p|span) class="schedule-note"[^>]*>(?P<n>.*?)</(?:p|span)>'
                     r'|<li[^>]*>(?P<li>.*?)</li>|<p class="speaker"[^>]*>(?P<sp>.*?)</p>', re.S)
    for r in re.split(r'<div\s+class="schedule-row[^"]*"', day)[1:]:
        parts = []
        for m in tok.finditer(r):
            if m.group("li") is not None:
                li = m.group("li")
                parts.append(("item", T(re.sub(r'<p class="speaker".*?</p>', "", li, flags=re.S))))
                parts += [("sp", T(x)) for x in re.findall(r'<p class="speaker"[^>]*>(.*?)</p>', li, flags=re.S)]
            else:
                kind = [k for k in ("h", "n", "sp") if m.group(k) is not None][0]
                parts.append((kind, T(m.group(kind))))
        rows.append(dict(time=first(r'class="schedule-time"[^>]*>(.*?)</div>', r),
                         label=first(r'class="session-label"[^>]*>(.*?)</span>', r), parts=parts))
    return rows


def sched_table(day_html, n):
    date = first(r"<h3[^>]*>(.*?)</h3>", day_html)
    wd = first(r'class="day-weekday"[^>]*>(.*?)</span>', day_html)
    tags = {"h": "<b>%s</b>", "n": '<span class="pr-s-note">%s</span>', "item": '<span class="pr-s-item">%s</span>',
            "sp": '<span class="pr-s-sp">%s</span>'}
    body = []
    for r in sched_rows(day_html):
        what = "".join(tags[k] % esc(v) for k, v in r["parts"])
        body.append('<tr><th scope="row" class="cx-n">%s</th><td>%s</td><td>%s</td></tr>'
                    % (esc(r["time"]), esc(cap(r["label"])), what))
    return ('<h3 class="pr-h3 pr-day"><span>Day %02d</span> %s, %s</h3>' % (n, esc(date), esc(wd)) +
            '<div class="cx-tw"><table class="cx-t cx-t--text pr-sched"><caption>Day %d: %s, %s</caption><thead><tr>'
            '<th scope="col">Time</th><th scope="col">Session</th><th scope="col">Programme</th></tr></thead><tbody>%s</tbody>'
            '</table></div>' % (n, esc(date), esc(wd), "".join(body)))


def conc_body():
    s, hero, about = conc_parts()
    off = OFF + "/PAIR/Conclave2026/"
    form = href(section(s, 'class="section register"').split("REGISTRATION FORM")[-1])
    poster = media(re.search(r'poster="([^"]+)"', hero).group(1), "/PAIR/Conclave2026/")
    info = [T(x) for x in re.findall(r"<span>(.*?)</span>", hero.split('class="hero-info"')[1].split("</div>")[0], flags=re.S)]
    out = []
    # the event at a glance (the official page plays a looping video behind this; the site keeps still images only)
    out.append('<div class="pr-ev"><div class="pr-ev-t"><p class="pr-open-k">%s</p><p class="pr-open-t">%s</p><p>%s</p>'
               '<dl class="pr-ev-d"><div><dt>Dates</dt><dd>%s</dd></div><div><dt>Venue</dt><dd>%s</dd></div></dl>'
               '<p class="pr-btns"><a class="pr-btn" href="#prReg">Register Now</a><a class="pr-btn pr-btn--soft" href="#prProg">'
               'View Programme</a></p></div>%s</div>'
               % (esc(cap(first(r'class="eyebrow"[^>]*>(.*?)</div>', hero))), esc(first(r'class="script-title"[^>]*>(.*?)</div>', hero)),
                  esc(first(r'class="hero-subtitle"[^>]*>(.*?)</p>', hero)), esc(info[0]), esc(info[1]),
                  '<figure class="pr-poster"><img src="%s" alt="Research Impact Conclave 2026 poster" loading="lazy" decoding="async"/>'
                  '</figure>' % poster if poster else ""))
    # about, key segments, poster awards, values
    ap = [T(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", about.split('class="container segments"')[0], flags=re.S)]
    seg = about[about.index('class="container segments"'):]
    pills = [T(x) for x in re.findall(r"<span>(.*?)</span>", seg.split('class="pills"')[1].split("</div>")[0], flags=re.S)]
    aw = seg[seg.index('class="container awards"'):]
    aw_p = [T(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", aw, flags=re.S)]
    samples = re.findall(r'<a\s[^>]*?href="(assets/ANRF_[^"]+)"[^>]*>(.*?)</a>', aw, flags=re.S)
    guide = re.search(r'<a\s[^>]*?href="(assets/Poster[^"]+)"[^>]*>(.*?)</a>', aw, flags=re.S)
    vals = re.findall(r"<h3[^>]*>(.*?)</h3>\s*<p[^>]*>(.*?)</p>", aw.split('class="container values"')[-1], flags=re.S)
    vals = [(T(a), T(b)) for a, b in vals if T(a)]
    pdf = lambda u, t: ('<a class="pr-doc" href="%s"><i class="bi bi-file-earmark-pdf" aria-hidden="true"></i>%s'
                        ' <span class="pr-doc-m">(%s)</span></a>' % (esc(off + u), esc(t), SIZES[u.split("/")[-1]]))
    out.append(sec("prAbout", first(r"<h2[^>]*>(.*?)</h2>", about),
                   head(first(r'class="eyebrow[^"]*"[^>]*>(.*?)</', about), "") +
                   '<div class="cx-txt">%s</div><h3 class="pr-h3 pr-h3--gap">%s</h3><ul class="pr-tags pr-tags--lg">%s</ul>'
                   % ("".join("<p>%s</p>" % esc(p) for p in ap), esc(cap(first(r"<h3[^>]*>(.*?)</h3>", seg))),
                      "".join("<li>%s</li>" % esc(p) for p in pills))))
    out.append(sec("prAward", first(r"<h2[^>]*>(.*?)</h2>", aw),
                   '<div class="pr-award"><div class="cx-txt"><p>%s</p><p class="pr-award-k">Sample Posters:</p><ul class="pr-docs">%s</ul>'
                   '<p>%s</p><p>%s</p></div><ul class="pr-vals">%s</ul></div>'
                   % (esc(aw_p[0]), "".join("<li>%s</li>" % pdf(u, T(t)) for u, t in samples),
                      pdf(guide.group(1), T(guide.group(2)).lstrip("ⓘ ").strip()) if guide else "",
                      esc(first(r"<small>(.*?)</small>", aw)),
                      "".join('<li><b>%s</b><span>%s</span></li>' % (esc(cap(a)), esc(b)) for a, b in vals))))
    th = section(s, 'class="section themes"')
    cards = []
    for b in re.split(r'<article\s+class="theme-card [a-z]+"', th)[1:]:
        cards.append((first(r'class="theme-top"[^>]*>\s*<span>(.*?)</span>', b), first(r"<h3[^>]*>(.*?)</h3>", b),
                      first(r"<p[^>]*>(.*?)</p>", b), [T(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", b, flags=re.S)]))
    out.append(sec("prThemes", first(r"<h2[^>]*>(.*?)</h2>", th),
                   head(first(r'class="eyebrow[^"]*"[^>]*>(.*?)</', th), first(r"<h2[^>]*>.*?</h2>\s*<p[^>]*>(.*?)</p>", th))
                   + themes(cards, "pr-themes--four")))
    org = section(s, 'class="section organizers"')
    orgs = []
    for b in re.split(r'<div\s+class="org-logo"', org)[1:]:
        src = media(img(b), "/PAIR/Conclave2026/")
        orgs.append('<li class="pr-inst pr-org">%s<div><span class="pr-eyebrow">%s</span><h3 class="pr-h3">%s</h3><p>%s</p>%s</div></li>'
                    % ('<img class="pr-inst-l" src="%s" alt="" width="64" height="64" loading="lazy" decoding="async"/>' % src if src else "",
                       esc(cap(first(r"<label[^>]*>(.*?)</label>", b))), esc(first(r"<h3[^>]*>(.*?)</h3>", b)),
                       esc(first(r"<p[^>]*>(.*?)</p>", b)), ext(href(b), "Visit website")))
    out.append(sec("prOrg", first(r"<h2[^>]*>(.*?)</h2>", org), head(first(r'class="eyebrow[^"]*"[^>]*>(.*?)</', org), "")
                   + '<ul class="pr-insts pr-insts--two">%s</ul>' % "".join(orgs)))
    sp = section(s, 'class="section speakers"')
    speakers = []
    for b in re.split(r'<article\s+class="speaker-card"', sp)[1:]:
        name = first(r"<h3[^>]*>(.*?)</h3>", b)
        orgn = re.search(r'class="organization"[^>]*>(.*?)</div>', b, flags=re.S).group(1)
        orgl = [T(x) for x in re.split(r"<br\s*/?>", orgn) if T(x)]
        speakers.append('<li class="pr-sp">%s<div><b class="pr-lead-n">%s</b><span class="pr-lead-o">%s</span>%s'
                        '<dl><div><dt>Topic</dt><dd>%s</dd></div><div><dt>Time</dt><dd>%s</dd></div></dl></div></li>'
                        % (face(media(img(b), "/PAIR/Conclave2026/"), name, 96), esc(name),
                           esc(first(r'class="designation"[^>]*>(.*?)</div>', b)),
                           "".join('<span class="pr-lead-o">%s</span>' % esc(x) for x in orgl),
                           esc(first(r'class="topic-title"[^>]*>(.*?)</div>', b)), esc(first(r'class="time"[^>]*>(.*?)</div>', b))))
    out.append(sec("prSpeakers", first(r"<h2[^>]*>(.*?)</h2>", sp),
                   head(first(r'class="eyebrow[^"]*"[^>]*>(.*?)</', sp), first(r"<h2[^>]*>.*?</h2>\s*<p[^>]*>(.*?)</p>", sp))
                   + '<ul class="pr-sps">%s</ul>' % "".join(speakers)))
    pg = section(s, 'class="programme"') if 'class="programme"' in s else section(s, 'id="programme"')
    days = re.split(r'<div\s+class="programme-day[^"]*"', pg)[1:]
    sched = re.search(r'<a\s[^>]*?href="(assets/schedule[^"]+)"', pg, flags=re.S)
    out.append(sec("prProg", first(r"<h2[^>]*>(.*?)</h2>", pg),
                   head(first(r'class="eyebrow[^"]*"[^>]*>(.*?)</', pg),
                        " · ".join(x for x in [first(r'class="programme-subtitle"[^>]*>(.*?)</', pg),
                                               first(r'class="programme-date"[^>]*>(.*?)</', pg)] if x))
                   + "".join(sched_table(d, i + 1) for i, d in enumerate(days))
                   + ('<p><a class="pr-doc" href="%s"><i class="bi bi-file-earmark" aria-hidden="true"></i>Download Schedule'
                      ' <span class="pr-doc-m">(%s)</span></a></p>' % (esc(off + sched.group(1)), SIZES["schedule.jpg"])
                      if sched else "")))
    rg = section(s, 'class="section register"')
    who = [T(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", rg, flags=re.S)]
    rp = [T(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", rg, flags=re.S)]
    out.append(sec("prReg", first(r"<h2[^>]*>(.*?)</h2>", rg), head(first(r'class="eyebrow[^"]*"[^>]*>(.*?)</', rg), "")
                   + '<div class="pr-reg"><div class="cx-txt"><p>%s</p><h3 class="pr-h3">Who can participate?</h3><ul class="dp-list">%s</ul></div>'
                   '<div class="pr-reg-c"><span class="pr-eyebrow">Registration Form</span><h3 class="pr-h3">%s</h3>%s</div></div>'
                   % (esc(rp[0]), "".join("<li>%s</li>" % esc(w) for w in who), esc(first(r"<h3[^>]*>(.*?)</h3>", rg)),
                      ext(form, "Open Registration Form", "pr-btn"))))
    vn = section(s, 'class="section venue"')
    v_addr = first(r'class="venue-address"[^>]*>(.*?)</(?:p|div)>', vn)
    v_det = [T(x) for x in re.findall(r'class="detail-item"[^>]*>(.*?)</div>', vn, flags=re.S)]
    v_det = [re.sub(r"^[^\w]+", "", d).strip() for d in v_det]
    acc = vn[vn.index("ACCOMMODATION"):]
    acc_p = T(re.search(r"<p[^>]*>(.*?)</p>", acc, flags=re.S).group(1))
    gh = re.search(r'href="(https://guesthouse[^"]+)"', vn).group(1)
    maps = [("Main Venue (TIIR / FTBI)", "National Institute of Technology Rourkela")] + \
           [(T(t), H.unescape(q)) for q, t in re.findall(r'<button class="map-btn"[^>]*data-q="([^"]+)"[^>]*>(.*?)</button>', vn)]
    mapl = "".join("<li>%s</li>" % ext("https://www.google.com/maps/search/?api=1&query=" + quote_plus(q), t, "pr-doc")
                   for t, q in maps)
    out.append(sec("prVenue", first(r"<h2[^>]*>(.*?)</h2>", vn), head(first(r'class="eyebrow[^"]*"[^>]*>(.*?)</', vn), "")
                   + '<div class="hc-two pr-venue"><div class="hc-addr"><span class="pr-eyebrow">Venue</span><b>%s</b><p>%s</p>'
                   '<dl class="pr-ev-d">%s</dl></div><div class="hc-addr"><span class="pr-eyebrow">Accommodation</span><b>%s</b>'
                   '<p>%s</p><p>To book a room and view accommodation details, visit the %s.</p></div></div>'
                   '<h3 class="pr-h3 pr-h3--gap">Find it on the map</h3><ul class="pr-docs">%s</ul>'
                   % (esc(first(r"<h3[^>]*>(.*?)</h3>", vn)), esc(v_addr),
                      "".join('<div><dt>%s</dt><dd>%s</dd></div>' % tuple(map(esc, d.split(":", 1))) for d in v_det if ":" in d),
                      esc(first(r"<h3[^>]*>(.*?)</h3>", acc)), esc(acc_p),
                      ext(gh, "NIT Rourkela Guest House website", "pr-inl"), mapl)))
    fq = section(s, 'class="section faq"')
    qs = re.findall(r"<(?:summary|h3|button)[^>]*>(.*?)</(?:summary|h3|button)>\s*(?:<div[^>]*>\s*)?<p[^>]*>(.*?)</p>", fq, flags=re.S)
    out.append(sec("prFaq", first(r"<h2[^>]*>(.*?)</h2>", fq), head(first(r'class="eyebrow[^"]*"[^>]*>(.*?)</', fq), "")
                   + "".join('<details class="cx-tile pr-q"><summary>%s</summary><div class="cx-txt"><p>%s</p></div></details>'
                             % (esc(T(q)), esc(T(a))) for q, a in qs)))
    ct = section(s, 'class="section contact"')
    mail = re.search(r'mailto:([^"]+)"', ct).group(1)
    out.append(sec("prContact", first(r"<h2[^>]*>(.*?)</h2>", ct),
                   '<p class="cat-c-p">%s</p><ul class="hc-calls cat-calls"><li><a class="hc-call hc-call--mail" href="mailto:%s">'
                   '<span class="hc-call-k">ANRF - PAIR SAHEE Consortium</span> <b class="hc-call-n">%s</b> '
                   '<span class="hc-call-m">Write an email</span></a></li></ul>'
                   % (esc(" ".join(T(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", ct, flags=re.S) if "@" not in x)), esc(mail), esc(mail))))
    return "".join(out)


def pages():
    return {
        MAIN: wrap(MAIN, "ANRF - PAIR SAHEE Consortium",
                   "The ANRF PAIR SAHEE Consortium, led by NIT Rourkela as hub with seven partner institutions, works on "
                   "sustainable agriculture, health, energy and environment.",
                   "Partnerships for Accelerated Innovation and Research: an Anusandhan National Research Foundation initiative.",
                   main_body(), crumb=CRUMB_MAIN, source=OFF + "/PAIR/Index.html", photo=HERO,
                   keywords="NIT Rourkela, ANRF, PAIR, SAHEE Consortium, hub and spoke, sustainable agriculture, health, energy, environment"),
        CONC: wrap(CONC, "Research Impact Conclave 2026",
                   "The ANRF + NIT Rourkela Research Impact Conclave 2026 on sustainable agriculture, health, energy and "
                   "environment, 15 and 16 October 2026: programme, speakers, poster awards, venue and registration.",
                   "Synergy for Sustainability: on Sustainable Agriculture, Health, Energy and Environment.",
                   conc_body(), crumb=CRUMB_CONC, source=OFF + "/PAIR/Conclave2026/index.html", photo=HERO,
                   keywords="NIT Rourkela, ANRF, Research Impact Conclave 2026, SAHEE, conference, poster award"),
    }


def main():
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    for rel, html in pages().items():
        with open(os.path.join(SITE, rel.strip("/"), "index.html"), "w", encoding="utf8", newline="\n") as f:
            f.write(html)
        if rel not in have:
            with open(LIST, "a", encoding="utf8", newline="\n") as f:
                f.write(rel + "\n")
        print("wrote", rel)


if __name__ == "__main__":
    main()
