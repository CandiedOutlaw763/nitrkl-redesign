"""Builds the last three Technical Service Units from the official content saved in tools/tsu/official/, in the look
shared with the Health Centre and Lawn and Garden pages:
  Safety and Security      About, Members
  Planning and Development About Estate, Administration and Staffs, Archives, Projects
  Telephone Exchange       About, Our Team
Keeps the official order and wording. The official Administration and Staffs page shows a blocked-request notice instead
of its content, so that page says so and gives the Estate office contacts.
Run from the repo root: python tools/tsu/tsu.py"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("curriculum", "academic", "healthcentre", "lawngarden"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")
LIST = os.path.join(ROOT, "tools", "redesigned.txt")

from shell import esc, wrap  # noqa: E402
from academic import clean, related, tracked, words  # noqa: E402
from healthcentre import intro, person, sec, tel, testi  # noqa: E402
from lawngarden import in_git  # noqa: E402

OFF = "https://www.nitrkl.ac.in"
SS, PD, TE = "/SafetySecurity/", "/PlanningDevelopment/", "/TelephoneExchange/"
UNIT = {SS: "Safety and Security", PD: "Planning and Development", TE: "Telephone Exchange"}
SECURITY = "/assets/images/security-banner.webp"  # the official Safety and Security banner (security.webp on nitrkl.ac.in)
BANNER = "/assets/images/lawngarden-banner.webp"  # nitrkl.ac.in shows this photo (about-banner.jpg) on the PD and TE pages
RELATED = {
    SS: [(SS, "About"), (SS + "Members/", "Members")],
    TE: [(TE, "About"), (TE + "OurTeam/", "Our Team")],
    PD: [(PD + "About/", "About Estate"), (PD + "Administration/", "Administration and Staffs"), ("/Institute/BWC/", "Works Committee"),
         (PD + "Projects/", "Projects"), (PD + "Archives/", "Archives"), ("/Institute/CampusMap/", "NITR Campus Plan"),
         ("/PurchaseSection/Tenders/", "Tenders"), (OFF + PD + "CMS/", "Online Complaint Register"),
         (OFF + PD + "VendorRegistration/", "Online Vendor Registration")],
}


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        return re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)


def site_path(src):
    return re.sub(r"^https?://(www\.)?nitrkl\.ac\.in", "", src)


def blocks(html):
    """Cleaned official html (lists, bold, line breaks) as paragraphs and lists, whatever the official nesting was."""
    s = re.sub(r"</?p>", " ", html)
    out = []
    for part in re.split(r"(<[uo]l>.*?</[uo]l>)", s, flags=re.S):
        if part.startswith(("<ul>", "<ol>")):
            out.append(part.replace("<ul>", '<ul class="ss-list">', 1))
            continue
        for seg in re.split(r"<br>", part):
            seg = seg.strip()
            if words(seg):
                out.append("<p>%s</p>" % seg)
    return "".join(out)


def call(kind, label, value):
    if kind == "tel":
        return ('<li><a class="hc-call" href="tel:%s"><span class="hc-call-k">%s</span> <b class="hc-call-n">%s</b> '
                '<span class="hc-call-m">Tap to call</span></a></li>' % (tel(value), esc(label), esc(value)))
    return ('<li><a class="hc-call hc-call--mail" href="mailto:%s"><span class="hc-call-k">%s</span> <b class="hc-call-n">%s</b> '
            '<span class="hc-call-m">Write an email</span></a></li>' % (esc(value), esc(label), esc(value)))


def contacts(s, pre):
    """The official Head of Unit card and Office Address card, side by side."""
    cards = re.findall(r'<div class="testi-wrap.*?(?=<div class="testi-wrap|$)', s, flags=re.S)
    src, name, lines = testi(cards[0])
    oname, olines = testi(cards[1])[1:]
    addr = "<b>%s</b>" % esc(oname)
    for kind, v in olines:
        if kind == "d":
            addr += "<span>%s</span>" % esc(v)
        elif kind == "tel":
            addr += '<a href="tel:%s"><span class="cx-vh">Phone </span>%s</a>' % (tel(v), esc(v))
        else:
            addr += '<a href="mailto:%s"><span class="cx-vh">Email </span>%s</a>' % (esc(v), esc(v))
    return ('<div class="hc-two">'
            + sec(pre + "Head", "Head of Unit", '<ul class="cx-people cx-people--lead">%s</ul>'
                  % person(site_path(src), name, lines, tracked()))
            + sec(pre + "Addr", "Office Address", '<address class="hc-addr">%s</address>' % addr)
            + "</div>")


def team_cards(s):
    """Sections of an official 'testi-item1' team page: [(heading, [card html])]."""
    have = tracked()
    out = []
    for head, part in re.findall(r'<h4 class="heading">(.*?)</h4>(.*?)(?=<h4 class="heading">|$)', s, flags=re.S):
        cards = []
        for c in re.findall(r'<div class="testi-item1.*?(?=<div class="testi-item1|$)', part, flags=re.S):
            src = re.search(r'<img src="([^"]+)"', c).group(1)
            name = words(re.search(r'<span class="name">(.*?)</span>', c, flags=re.S).group(1))
            lines = []
            for d in re.findall(r'<(?:span|div) class="designation">(.*?)</(?:span|div)>', c, flags=re.S):
                t = words(d)
                if "fa-phone" in d:
                    lines.append(("tel", t))
                elif "fa-envelope" in d:
                    lines.append(("mail", t))
                elif t:
                    lines.append(("d", t))
            cards.append(person(site_path(src), name, lines, have))
        out.append((words(head), cards))
    return out


def facts(items, label):
    return ('<ul class="pd-facts" aria-label="%s">%s</ul>'
            % (esc(label), "".join('<li class="pd-fact"><b>%s</b> <span>%s</span></li>' % (esc(n), esc(t)) for n, t in items)))


# ================= Safety and Security =================
def ss_about():
    s = official("SafetySecurity")
    top, tail = s[:s.index("<h4")], s[s.index("<h4"):]
    parts = re.findall(r"<h5[^>]*>(.*?)</h5>(.*?)(?=<h5|$)", top, flags=re.S)
    assert len(parts) == 9, len(parts)
    out, grid = [], []
    duty = None
    for i, (h, raw) in enumerate(parts, 1):
        title, c = words(h), clean(raw)
        sid = "ss%d" % i
        if title.startswith("Identity"):
            pieces = re.split(r"<b>([^<]+)</b>\s*:?\s*(?=[A-Z]|<ul>)", re.sub(r"</?p>", " ", c))
            assert not words(pieces[0]), pieces[0]
            cards = "".join('<li class="ss-pass"><h3 class="ss-pass-t">%s</h3>%s</li>' % (esc(words(t)), blocks(body))
                            for t, body in zip(pieces[1::2], pieces[2::2]))
            out.append(sec(sid, title, '<ul class="ss-passes">%s</ul>' % cards))
        elif title.startswith("Campus Security Guidelines"):
            lead, ul = re.match(r"(.*?)(<ul>.*</ul>)", re.sub(r"</?p>", " ", c), flags=re.S).groups()
            rules = re.findall(r"<li><b>(.*?)</b>\s*(.*?)</li>", ul, flags=re.S)
            tiles = "".join('<li class="ss-rule"><h3 class="ss-rule-t">%s</h3><p>%s</p></li>'
                            % (esc(words(t).rstrip(":")), d.strip()) for t, d in rules)
            out.append(sec(sid, title, "<p>%s</p>" % lead.strip() + '<ul class="ss-rules">%s</ul>' % tiles))
        elif title.startswith("Emergency"):
            tiles = []
            for label, kind, value in re.findall(r'<li>\s*<b>(.*?)</b>\s*:\s*<i class="fa fa-(envelope|phone)"></i>\s*(.*?)</li>',
                                                 raw, flags=re.S):
                value = words(value).rstrip(".")
                tiles.append(call("tel" if kind == "phone" else "mail", words(label), value))
                if kind == "phone":
                    duty = (words(label), value)
            rest = re.sub(r"<ul.*?</ul>", " ", c, flags=re.S)
            out.append(sec(sid, title, '<ul class="hc-calls ss-calls">%s</ul>' % "".join(tiles)
                           + blocks(rest).replace("<p>", '<p class="ss-note">')))
        elif i == 1:
            out.append(sec(sid, title, '<div class="cx-intro">%s</div>' % blocks(c)))
        elif i == 2:
            out.append(sec(sid, title, blocks(c).replace("<p>", '<p class="ss-note">')))
        else:
            grid.append(sec(sid, title, blocks(c), " ss-card"))
            if len(grid) == 4:
                out.append('<div class="ss-grid">%s</div>' % "".join(grid))
    assert duty and len(grid) == 4
    sos = ('<div class="hc-sos ss-sos"><p class="hc-sos-k">Security Duty Room, open 24×7</p>'
           '<ul class="hc-calls">%s</ul></div>' % call("tel", duty[0], duty[1]))
    return sos + "".join(out) + contacts(tail, "ss")


def ss_members():
    (head, cards), = team_cards(official("SafetySecurity_Members"))
    return sec("ssStaff", head, '<ul class="cx-people">%s</ul>' % "".join(cards))


# ================= Planning and Development =================
def pd_about():
    s = official("PlanningDevelopment_About")
    main, tail = s[:s.index('id="myBtn"')], s[s.index('id="myBtn"'):]
    main = main[:main.rindex("<a ")]
    h4 = words(re.search(r"<h4[^>]*>(.*?)</h4>", main, flags=re.S).group(1))
    lead = main[:main.index("<h5")]
    ps = [words(p) for p in re.findall(r"<p>(.*?)</p>", lead, flags=re.S)]
    assert len(ps) == 3 and "two divisions" in ps[2], ps
    divs = re.search(r"two divisions: (\w+) and (\w+)\.", ps[2]).groups()
    elec_h, elec, scope_h, scope = re.search(r"<h5[^>]*>(.*?)</h5>(.*?)<h5[^>]*>(.*?)</h5>(.*)", main, flags=re.S).groups()
    chunks = [words(c) for c in re.split(r"<p>|</p>|<br\s*/?>", elec)]
    chunks = [c for c in chunks if c]
    text = " ".join(chunks)

    def grab(p):
        m = re.search(p, text)
        assert m, p
        return m.groups()
    mva, = grab(r"Transformer is ([\d.]+ MVA)")
    ss_n, ss_loc = grab(r"total of (\d+) Nos\. 33kV substation were located in (\d+) different locations")
    dg_n, dg = grab(r"of the (\d+) nos Strand by Diesel Generator .*?\) ([\d.]+ kVA)")
    solar, = grab(r"Solar Power installation .*? is ([\d.]+) ?kWP")
    demand, = grab(r"Permitted Maximum Demand is ([\d.]+ MVA)")
    units, = grab(r"consumption per day is (\d+) ?kWH")
    power = facts([(mva, "installed transformer capacity"), (ss_n, "33 kV substations in %s locations" % ss_loc),
                   (dg, "from %s standby diesel generators" % dg_n), (solar + " kWP", "rooftop solar on academic buildings"),
                   (demand, "permitted maximum demand"), (units + " kWH", "average use a day")], "The campus power supply in numbers")
    scope_li = "".join("<li>%s</li>" % esc(words(li)) for li in re.findall(r"<li>(.*?)</li>", scope, flags=re.S))
    return (sec("pdAbout", h4, '<div class="cx-intro"><p>%s</p></div><p>%s <a href="%sProjects/">See the projects</a></p>'
                % (esc(ps[0]), esc(ps[1]), PD)
                + '<p class="ss-note"><b>%s</b></p><ul class="pd-divs" aria-label="Divisions">%s</ul>'
                % (esc(ps[2]), "".join('<li class="pd-div">%s</li>' % d for d in divs)))
            + sec("pdElec", words(elec_h), "<p>%s</p>" % esc(chunks[0]) + power + "".join("<p>%s</p>" % esc(c) for c in chunks[1:]))
            + sec("pdScope", words(scope_h), '<ol class="pd-scope">%s</ol>' % scope_li)
            + contacts(tail, "pd"))


def estate_office():
    tail = official("PlanningDevelopment_About")
    src, name, lines = testi(re.findall(r'<div class="testi-wrap.*?(?=<div class="testi-wrap|$)', tail, flags=re.S)[0])
    office = testi(re.findall(r'<div class="testi-wrap.*?(?=<div class="testi-wrap|$)', tail, flags=re.S)[1])[2]
    phone = [v for k, v in office if k == "tel"][0]
    mail = [v for k, v in lines if k == "mail"][0]
    return name, [v for k, v in lines if k == "d"][0], phone, mail


def pd_admin():
    name, role, phone, mail = estate_office()
    return ('<section class="cx-sec" aria-labelledby="pdAdm1"><div class="cx-empty"><h2 class="cx-h2" id="pdAdm1">'
            'The staff list can’t be shown right now</h2>'
            '<p>The official Administration and Staffs page shows a security notice instead of its '
            'content, so there is nothing to copy here yet. For the Estate office, contact the Head of Unit, %s (%s), at '
            '<a href="mailto:%s">%s</a>, or call the office on <a href="tel:%s">%s</a>.</p>'
            '<p><a class="cx-btn cx-btn--solid" href="/Institute/BWC/">Members of the Works Committee</a> '
            '<a class="cx-btn" href="%sAbout/">About Estate</a></p></div></section>'
            % (esc(name), esc(role), esc(mail), esc(mail), tel(phone), esc(phone), PD))


def pd_archives():
    s = official("PlanningDevelopment_Archives")
    out = []
    for n, item in enumerate(re.split(r'<div class="accordion-item">', s)[1:], 1):
        name = words(re.search(r"<button[^>]*>(.*?)</button>", item, flags=re.S).group(1))
        tables, count = [], 0
        for sec_h, tab in re.findall(r'<h2 class="heading">(.*?)</h2>\s*<table.*?<tbody>(.*?)</tbody>', item, flags=re.S):
            sec_h = words(sec_h)
            rows = re.findall(r"<td>(.*?)</td>\s*<td[^>]*>\s*<a href=\"([^\"]+)\"", tab, flags=re.S)
            count += len(rows)
            trs = []
            for i, (label, href) in enumerate(rows, 1):
                label, kind = words(label), href.rsplit(".", 1)[-1].upper()
                verb = "Open" if kind in ("PDF", "JPG", "JPEG") else "Download"
                trs.append('<tr><td class="pd-i">%d</td><th scope="row">%s</th><td class="pd-k">%s</td>'
                           '<td><a class="pd-f" href="%s">%s<span class="cx-vh"> %s %d, %s, %s (%s)</span></a></td></tr>'
                           % (i, esc(label), esc(kind), esc(OFF + href), verb, esc(label), i, esc(sec_h), esc(name), esc(kind)))
            tables.append('<div class="cx-tw"><table class="cx-t cx-t--text pd-t"><caption><span class="cx-vh">%s: </span>%s</caption>'
                          '<thead><tr><th scope="col">No.</th><th scope="col">Document</th><th scope="col">Type</th>'
                          '<th scope="col">File</th></tr></thead><tbody>%s</tbody></table></div>' % (esc(name), esc(sec_h), "".join(trs)))
        out.append('<details class="pd-b" id="pdB%d"><summary class="pd-b-s"><span class="pd-b-n">%s</span> '
                   '<span class="pd-b-c">%d file%s</span></summary><div class="pd-b-in">%s</div></details>'
                   % (n, esc(name), count, "" if count == 1 else "s", "".join(tables)))
    head = words(re.search(r'<h2 class="heading">(.*?)</h2>', s, flags=re.S).group(1))
    note = ('<p class="ss-note">PDF and JPG files open in the browser. DWG files are AutoCAD drawings, EDB and $ET files are '
            'ETABS structural models and RAR files are compressed folders: these download, and need that software to open.</p>')
    return sec("pdArc", head, note + '<div class="pd-bs">%s</div>' % "".join(out))


def pd_projects():
    s = official("PlanningDevelopment_Projects")
    have = in_git()
    items = []
    for src, title in re.findall(r'<img src="([^"]+)"\s*/?>\s*<h6[^>]*>(.*?)</h6>', s, flags=re.S):
        local = "/media" + src + ".webp"
        assert local[1:] in have, local
        items.append('<li><figure class="pd-pj"><img class="pd-pj-p" src="%s" alt="" width="600" height="400" loading="lazy"/>'
                     '<figcaption>%s</figcaption></figure></li>' % (local, esc(words(title))))
    assert len(items) == 12, len(items)
    return sec("pdPj", "Buildings by the Estate Management", '<ul class="pd-pjs">%s</ul>' % "".join(items))


# ================= Telephone Exchange =================
def te_about():
    s = official("TelephoneExchange")
    ps = [words(p) for p in re.findall(r"<p>(.*?)</p>", s, flags=re.S)]
    assert len(ps) == 3
    lines, ip, analog = re.search(r"up to ([\d,]+) lines.*?supports ([\d,]+) IP and ([\d,]+) analog", ps[0]).groups()
    lim1 = re.search(r"LIM-1 serving as the (primary exchange supporting [^,]+, [^,]+, and select Residential areas)", ps[0]).group(1)
    lim2 = re.search(r"LIM-2, (located at the Estate Office), (primarily serves residential areas)", ps[0]).groups()
    direct = "".join(re.findall(r"\d", re.search(r"those starting with ([\d, and]+) being directly", ps[2]).group(1)))
    dial_in, dial_out = re.search(r"dial ([\d-]+)XXXX from within India or ([+\d-]+)XXXX from overseas", ps[2]).groups()
    lims = ('<ul class="te-lims">'
            '<li class="te-lim"><h3 class="te-lim-t">LIM-1</h3><p>%s</p></li>'
            '<li class="te-lim"><h3 class="te-lim-t">LIM-2</h3><p>%s</p></li></ul>'
            % (esc(lim1[0].upper() + lim1[1:]) + ".", esc(lim2[0][0].upper() + lim2[0][1:] + ", " + lim2[1]) + "."))
    dial = ('<form class="te-dial" id="teDial" data-direct="%s" data-in="%s" data-out="%s" hidden>'
            '<label for="teExt">Type a four-digit extension</label>'
            '<input id="teExt" inputmode="numeric" maxlength="4" pattern="[0-9]{4}" autocomplete="off" placeholder="2475"/>'
            '<p class="te-out" id="teOut" aria-live="polite"></p></form>' % (direct, esc(dial_in), esc(dial_out)))
    return (intro(ps[0])
            + facts([(lines, "lines the exchange can handle"), (ip, "IP extensions"), (analog, "analog extensions")],
                    "The exchange in numbers")
            + sec("teLim", "Two sections of the exchange", lims)
            + sec("teSvc", "Outside lines and support", "<p>%s</p>" % esc(ps[1]))
            + sec("teDialH", "Calling an extension from outside", "<p>%s</p>" % esc(ps[2]) + dial)
            + contacts(s[s.index("<h4"):], "te"))


def te_team():
    ids = {"Head of Unit": "teHead", "Officers": "teOff", "Technical Staffs": "teTech"}
    return "".join(sec(ids[h], h, '<ul class="cx-people%s">%s</ul>' % (" cx-people--lead" if h == "Head of Unit" else "", "".join(c)))
                   for h, c in team_cards(official("TelephoneExchange_OurTeam")))


PAGES = [
    # path, title, description, lede, body, header photo
    (SS, "Safety and Security",
     "Safety and Security at NIT Rourkela: the 24×7 duty room, identity cards and passes, campus rules, patrolling, "
     "lost and found, and emergency contacts.",
     "The Security Wing keeps the campus safe round the clock. Here are its rules, passes and the numbers to call.", ss_about, SECURITY),
    (SS + "Members/", "Members",
     "Office staff of the Safety and Security unit of NIT Rourkela.",
     "The people who run the Safety and Security office.", ss_members, SECURITY),
    (PD + "About/", "Planning and Development",
     "The Estate Management (Planning and Development) of NIT Rourkela: buildings, electricity, water, roads and "
     "maintenance on the 262 hectare campus.",
     "The Estate Management builds and maintains the campus: its buildings, power, water, roads and gardens.", pd_about, BANNER),
    (PD + "Administration/", "Administration and Staffs",
     "Administration and staff of the Estate Management (Planning and Development) of NIT Rourkela.",
     "Who runs the Estate office.", pd_admin, BANNER),
    (PD + "Archives/", "Archives",
     "Archived designs, drawings and documents of NIT Rourkela buildings kept by the Estate Management.",
     "Designs, drawings and documents of campus buildings. Open a building to see its files.", pd_archives, BANNER),
    (PD + "Projects/", "Projects",
     "Buildings and works completed by the Estate Management of NIT Rourkela, with photos.",
     "Buildings and plants the Estate Management has built on campus.", pd_projects, BANNER),
    (TE, "Telephone Exchange",
     "The NIT Rourkela Telephone Exchange: analog and IP telephony across the campus, and how to dial an extension "
     "from outside.",
     "Analog and IP phone lines across the campus, and how to reach an extension from outside.", te_about, BANNER),
    (TE + "OurTeam/", "Our Team",
     "Head of Unit, officers and technical staff of the NIT Rourkela Telephone Exchange.",
     "The people who run the Telephone Exchange.", te_team, BANNER),
]


def fix_admin(page):
    """The saved Administration page is a blocked-request notice, so it is built on the About shell: point that at itself."""
    page = page.replace('<link rel="canonical" href="%s%sAbout/"/>' % (OFF, PD),
                        '<link rel="canonical" href="%s%sAdministration/"/>' % (OFF, PD), 1)
    page = page.replace('<a href="%sAbout/" aria-current="page">' % PD, '<a href="%sAbout/">' % PD, 1)
    return page.replace('<a href="%sAdministration/">' % PD, '<a href="%sAdministration/" aria-current="page">' % PD, 1)


def all_pages():
    pages = {}
    for rel, title, desc, lede, build, photo in PAGES:
        u = next(x for x in (SS, PD, TE) if rel.startswith(x))
        admin = rel == PD + "Administration/"
        page = wrap(PD + "About/" if admin else rel, title, desc, lede, build() + related(RELATED[u], rel),
                    crumb='<li aria-current="page">%s</li>' % esc(title) if admin else None,
                    source=OFF + rel, photo=photo,
                    keywords="NIT Rourkela, Technical Service Units, %s, %s" % (UNIT[u], title))
        pages[rel] = fix_admin(page) if admin else page
    return pages


def main():
    pages = all_pages()
    for rel, page in pages.items():
        with open(os.path.join(SITE, rel.strip("/"), "index.html"), "w", encoding="utf8", newline="\n") as f:
            f.write(page)
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    new = [rel for rel in pages if rel not in have]
    if new:
        with open(LIST, "a", encoding="utf8", newline="\n") as f:
            f.write("".join(rel + "\n" for rel in new))
    print("%d pages, %d added to redesigned.txt" % (len(pages), len(new)))


if __name__ == "__main__":
    main()
