"""Builds the Career Development Centre pages (/CDC/...) from the official copies saved in tools/cdc/official/, in the
look shared with the Academic, Health Centre and department pages. Keeps the official order and wording.
Pages: About (/CDC/), To Our Recruiters, Administrative Staff, Placement Statistics (the year list), the yearly
Placement Statistics (/CDC/PlacementStatistics/?id=YYYY-YY: one page, the year picked by ?id) and Contact Us.
The Placement Brochure (/CDC/Brochure/) is Vabya's page and is not built here.
Run from the repo root: python tools/cdc/cdc.py"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "curriculum"))
sys.path.insert(0, os.path.join(HERE, "..", "academic"))
sys.path.insert(0, os.path.join(HERE, "..", "healthcentre"))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")
LIST = os.path.join(ROOT, "tools", "redesigned.txt")

from shell import esc, wrap  # noqa: E402
from academic import initials, tracked, words  # noqa: E402
from healthcentre import intro, sec, tel  # noqa: E402

OFF = "https://www.nitrkl.ac.in"
HERO = "/assets/images/gallery1-hd.webp"  # a campus photo (the official banner is the site-wide generic one)
KEYS = "NIT Rourkela, Career Development Centre, CDC, placement, recruiters, campus placement"


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    return s[s.index('<div class="item-left">'):s.index('<div class="item-right">')]


def site_path(u):
    return re.sub(r"^https?://(www\.)?nitrkl\.ac\.in", "", (u or "").strip())


def phone(text):
    """An official phone line. One staff line reads "0661 246 0661-2462300": a full number with a stray prefix in front;
    the full number in it is the one shown and dialled."""
    full = re.findall(r"0661[- ]?\d{3}[- ]?\d{4}(?![\d-])", text)
    return full[-1] if full else text


def card(block):
    """Photo, name, profile link and lines of one official person card (testi-wrap or testi-item1).
    Lines: ("d", text), ("tel", number), ("mob", number, whatsapp), ("fax", number), ("mail", address)."""
    src = re.search(r'<img src="([^"]+)"', block)
    nm = re.search(r'<div class="desc">(.*?)</div>', block, flags=re.S) or re.search(r'<span class="name">(.*?)</span>',
                                                                                      block, flags=re.S)
    href = re.search(r'href="([^"]+)"', nm.group(1))
    lines = []
    for _, d in re.findall(r'<(span|div) class="designation">(.*?)</\1>', block, flags=re.S):
        t = words(d).strip()
        if not t.strip("- "):
            continue
        if "<br" in d:  # an address written over several lines
            lines += [("d", words(x).strip()) for x in re.split(r"<br\s*/?>", d) if words(x).strip()]
        elif "fa-envelope" in d:
            lines.append(("mail", t.replace("[at]", "@")))
        elif "fa-fax" in d:
            lines.append(("fax", t))
        elif "fa-phone" in d:
            lines.append(("tel", phone(t)))
        elif re.fullmatch(r"[\d +-]{10,}", t):  # a mobile number (the official card marks it with a mobile icon)
            lines.append(("mob", t, "fa-whatsapp" in d))
        else:  # official cards also put the mobile icon in front of designations: those stay designations
            lines.append(("d", t))
    return (site_path(src.group(1)) if src else None), words(nm.group(1)).strip(), (site_path(href.group(1)) if href else None), lines


def profile(href):
    """Our copy of an official faculty profile (/XX/~name/), else the official address."""
    p = site_path(href or "")
    if p and os.path.exists(os.path.join(SITE, p.strip("/"), "index.html")):
        return "/" + p.strip("/") + "/"
    return href


def person(src, name, href, lines, have):
    """A card in the Academic Office look; the name links to the person's profile when the official card does."""
    local = "media" + (src or "") + ".webp"
    pic = ('<img class="cx-pp-p" src="/%s" alt="" width="88" height="88" loading="lazy"/>' % local
           if src and "blank" not in src and local in have else
           '<span class="cx-pp-p cx-pp-i" aria-hidden="true">%s</span>' % initials(name))
    out = ""
    for line in lines:
        kind, v = line[0], line[1]
        if kind == "d":
            out += '<span class="cx-pp-d">%s</span>' % esc(v)
        elif kind == "tel":
            out += '<a class="cx-pp-l" href="tel:%s"><span class="cx-vh">Phone </span>%s</a>' % (tel(v), esc(v))
        elif kind == "mob":
            out += ('<a class="cx-pp-l" href="tel:%s"><span class="cx-vh">Mobile </span>%s</a>%s'
                    % (tel(v), esc(v), '<span class="cdc-wa">Also on WhatsApp</span>' if line[2] else ""))
        elif kind == "fax":
            out += '<span class="cx-pp-d">Fax %s</span>' % esc(v)
        elif kind == "mail":
            out += '<a class="cx-pp-l" href="mailto:%s"><span class="cx-vh">Email </span>%s</a>' % (esc(v), esc(v))
    n = esc(name)
    if href:
        n = '<a href="%s">%s</a>' % (esc(profile(href)), n)
    return '<li class="cx-pp">%s<div class="cx-pp-b"><b class="cx-pp-n">%s</b>%s</div></li>' % (pic, n, out)


def address(name, lines):
    out = "<b>%s</b>" % esc(name)
    for line in lines:
        kind, v = line[0], line[1]
        if kind == "d":
            out += "<span>%s</span>" % esc(v)
        elif kind in ("tel", "mob"):
            out += '<a href="tel:%s"><span class="cx-vh">Phone </span>%s</a>' % (tel(v), esc(v))
        elif kind == "fax":
            out += "<span>Fax %s</span>" % esc(v)
        else:
            out += '<a href="mailto:%s"><span class="cx-vh">Email </span>%s</a>' % (esc(v), esc(v))
    return '<address class="hc-addr">%s</address>' % out


def heads(s):
    return [words(h) for h in re.findall(r'<h4 class="heading">(.*?)</h4>', s, flags=re.S)]


def cards_in(s, kind="testi-wrap"):
    return [card(c) for c in re.split(r'<div class="%s' % kind, s)[1:]]


# ---------- About (/CDC/) ----------

def about_body():
    s = official("index")
    text = words(re.search(r"<p>(.*?)</p>", s, flags=re.S).group(1))
    (src, name, href, lines), (_, oname, _, olines) = cards_in(s)
    h = heads(s)
    return (intro(text)
            + '<div class="hc-two cdc-two">'
            + sec("cdcHead", h[0], '<ul class="cx-people cx-people--lead">%s</ul>' % person(src, name, href, lines, tracked()))
            + sec("cdcAddr", h[1], address(oname, olines))
            + "</div>")


# ---------- To Our Recruiters (/CDC/Message/) ----------

PHOTO_ALT = {"NIT Rourkela Director Photo": "The Director, NIT Rourkela", "CDC HOD Photo": "The Head, Career Development Centre"}


def message_body():
    s = official("Message")
    parts = re.split(r'<h4 class="heading">(.*?)</h4>', s, flags=re.S)
    out = []
    for i in range(1, len(parts), 2):
        head, html = words(parts[i]), parts[i + 1]
        paras = "".join("<p>%s</p>" % esc(words(p)) for p in re.findall(r"<p>(.*?)</p>", html, flags=re.S))
        img = re.search(r'<img src="([^"]+)" alt="([^"]*)"', html)
        sid = "cdcM%d" % (i // 2)
        if img:
            src = "/media" + site_path(img.group(1)) + ".webp"
            assert os.path.exists(os.path.join(SITE, src.lstrip("/"))), src
            out.append(sec(sid, head, '<div class="cdc-msg"><img class="cdc-msg-p" src="%s" alt="%s" width="160" height="160" '
                                      'loading="lazy"/><div class="cx-txt cdc-msg-t">%s</div></div>'
                           % (src, esc(PHOTO_ALT.get(img.group(2), "")), paras)))
        else:
            out.append(sec(sid, head, '<div class="cx-txt cdc-fac">%s</div>' % paras))
    return "".join(out)


# ---------- Administrative Staff ----------

def staff_body():
    s = official("AdministrativeStaff")
    have = tracked()
    return sec("cdcStaff", heads(s)[0], '<ul class="cx-people">%s</ul>'
               % "".join(person(*c, have) for c in cards_in(s, "testi-item1")))


# ---------- Contact Us ----------

def contact_body():
    s = official("ContactUs")
    h = heads(s)
    cards = cards_in(s)
    have = tracked()
    out = [sec("cdcCHead", h[0], '<ul class="cx-people cx-people--lead">%s</ul>' % person(*cards[0], have)),
           sec("cdcCFac", h[1], '<ul class="cx-people">%s</ul>' % "".join(person(*c, have) for c in cards[1:]))]
    table = s[s.index(h[2]):]
    cols = [words(c) for c in re.findall(r"<th>(.*?)</th>", table, flags=re.S)]
    rows = re.findall(r"<tr>(.*?)</tr>", table[table.index("<tbody>"):], flags=re.S)
    assert not rows, "the official placement co-ordinator table now has rows: build them"
    out.append(sec("cdcCCo", h[2], '<div class="cx-none"><p>The official page lists no placement co-ordinators at present '
                                   '(its table has the columns %s, and no rows).</p></div>' % esc(", ".join(cols))))
    return "".join(out)


# ---------- Placement statistics ----------

# the official yearly banner is a picture of figures: its text alternative, read from the picture
BANNER_ALT = {"2024-25": "Placement highlights 2024-25: highest CTC 62.44 LPA, above 30 LPA for 85+ students; average CTC "
                         "B.Tech 14.10, M.Tech 13.48, M.Sc and Integrated M.Sc 6.10, Dual Degree 9.55 LPA; 1274 total offers, "
                         "373 companies visited, 82.2% of B.Tech students placed, 48.36% new companies; highest CTC by "
                         "department and sector, sector-wise placements and top recruiters."}


def num(t):
    return int(words(t).strip())


def year_stats(year):
    """One official year: {"year", "banner", "programmes": [(name, students, offers, [(dept, students, offers)])],
    "total", "sectors": [(sector, students, offers)], "sector_total"}."""
    s = official("PS-" + year)
    banner = re.search(r'<img src="([^"]+)"', s)
    progs = []
    for item in re.split(r'<div class="accordion-item">', s)[1:]:
        head = re.search(r'<td class="text-start"[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>', item, flags=re.S)
        depts = [(words(a).strip(), num(b), num(c)) for a, b, c in
                 re.findall(r'<td class="text-left"[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>', item, flags=re.S)]
        progs.append((words(head.group(1)).strip(), num(head.group(2)), num(head.group(3)), depts))
    totals = [int(t) for t in re.findall(r"Total Job Offers\s*::\s*(\d+)", s)]
    sector_part = s[s.index("Sectorwise"):]
    sectors = [(words(a).strip(), num(b), num(c)) for a, b, c in
               re.findall(r'<td class="text-start"[^>]*>(.*?)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>', sector_part, flags=re.S)]
    return {"year": year, "banner": site_path(banner.group(1)) if banner else None, "programmes": progs,
            "total": totals[0], "sectors": sectors, "sector_total": totals[1]}


def years():
    """The years the official list page offers, newest first, as it lists them."""
    s = official("Statistics")
    ys = re.findall(r'<span class="sub-text">(.*?)</span>', s)
    have = sorted(os.path.basename(f)[3:-5] for f in glob.glob(os.path.join(HERE, "official", "PS-*.html")))
    assert sorted(ys) == have, (ys, have)
    return ys


def bar(v, top):
    return '<span class="dp-bar" aria-hidden="true"><span style="width:%d%%"></span></span>' % round(100 * v / max(top, 1))


def stat_table(caption, first, rows, total=None):
    top = max([r[2] for r in rows] + [1])
    body = "".join('<tr><th scope="row">%s</th><td class="cx-n">%d</td><td class="cx-n">%d%s</td></tr>'
                   % (esc(n), a, b, bar(b, top)) for n, a, b, *_ in rows)
    foot = ('<tfoot><tr><th scope="row" colspan="2">Total Job Offers</th><td class="cx-n">%d</td></tr></tfoot>' % total
            if total is not None else "")
    return ('<div class="cx-tw"><table class="cx-t cx-t--text cdc-t"><caption>%s</caption><thead><tr><th scope="col">%s</th>'
            '<th scope="col">Students</th><th scope="col">Job Offers</th></tr></thead><tbody>%s</tbody>%s</table></div>'
            % (esc(caption), esc(first), body, foot))


def year_panel(st, i):
    y = st["year"]
    out = '<h2 class="cx-h2" id="cdcY%d">Placement Statistics : %s</h2>' % (i, esc(y))
    if st["banner"]:
        src = "/media" + st["banner"] + ".webp"
        assert os.path.exists(os.path.join(SITE, src.lstrip("/"))), src
        out += ('<figure class="cdc-banner"><img src="%s" alt="%s" width="1280" height="709" loading="lazy"/></figure>'
                % (src, esc(BANNER_ALT[y])))
    out += stat_table("Students and job offers by programme, %s" % y, "Programme", st["programmes"], st["total"])
    out += '<h3 class="cdc-h3">By department</h3><div class="cdc-depts">'
    for name, a, b, depts in st["programmes"]:
        out += ('<details class="cx-tile cdc-dept"><summary><span class="cx-tile-t">%s</span><span class="cdc-sum">%d students, '
                '%d job offers</span></summary><div class="cx-tile-b">%s</div></details>'
                % (esc(name), a, b, stat_table("%s by department, %s" % (name, y), "Department", depts)))
    out += "</div>"
    out += '<h3 class="cdc-h3">Sectorwise Placement Statistics</h3>'
    out += stat_table("Students and job offers by industry or sector, %s" % y, "Industry / Sector", st["sectors"],
                      st["sector_total"])
    return '<section class="cdc-year" id="cdcYear%d" aria-labelledby="cdcY%d"%s>%s</section>' % (
        i, i, "" if i == 0 else " hidden", out)


def placement_body():
    ys = years()
    stats = [year_stats(y) for y in ys]
    tabs = "".join('<li><button type="button" class="dp-yb" aria-controls="cdcYear%d" aria-pressed="%s" data-year="%s">%s'
                   '</button></li>' % (i, "true" if i == 0 else "false", esc(y), esc(y)) for i, y in enumerate(ys))
    return ('<div class="dp-yrs cdc-yrs" data-dp-years data-dp-query="id"><p class="dp-k" id="cdcYK">Academic year</p>'
            '<ul aria-labelledby="cdcYK">%s</ul></div>%s'
            '<p class="dp-hint">Figures from the official placement statistics. Open a programme under “By department” for its '
            'departments.</p>' % (tabs, "".join(year_panel(st, i) for i, st in enumerate(stats))))


def statistics_body():
    ys = years()
    tiles = "".join('<li><a href="/CDC/PlacementStatistics/?id=%s"><span class="cx-pl-l">Academic year</span>'
                    '<span class="cx-pl-n">%s</span><span class="cx-pl-d">%d job offers</span></a></li>'
                    % (esc(y), esc(y), year_stats(y)["total"]) for y in ys)
    return sec("cdcYears", "Placement Statistics by Year", '<ul class="cx-tiles cdc-years">%s</ul>' % tiles)


# ---------- pages ----------

PAGES = [
    ("/CDC/", "Career Development Centre",
     "The Career Development Centre of NIT Rourkela manages placements and keeps liaison with industry and research "
     "organisations, from pre-placement talks to interviews.",
     "Placements for the graduating students of every department.", about_body),
    ("/CDC/Message/", "To Our Recruiters",
     "Messages to recruiters from the Director of NIT Rourkela and the Head of the Career Development Centre, and the "
     "facilities the centre extends for campus selection.",
     "An invitation to recruit on campus, and the facilities we extend.", message_body),
    ("/CDC/AdministrativeStaff/", "Administrative Staff",
     "Administrative staff of the Career Development Centre, NIT Rourkela.",
     "The office of the Career Development Centre.", staff_body),
    ("/CDC/Statistics/", "Placement Statistics",
     "Placement statistics of NIT Rourkela by academic year, from the Career Development Centre.",
     "Students placed and job offers, year by year.", statistics_body),
    ("/CDC/PlacementStatistics/", "Placement Statistics",
     "Placement statistics of NIT Rourkela for each academic year: students and job offers by programme, department and "
     "sector.", "Students and job offers by programme, department and sector.", placement_body),
    ("/CDC/ContactUs/", "Contact Us",
     "Contacts of the Career Development Centre, NIT Rourkela: the Head of Centre and the faculty coordinators.",
     "The Head of Centre and the faculty coordinators.", contact_body),
]


def page(rel):
    for r, title, desc, lede, body in PAGES:
        if r == rel:
            # the yearly page's old copy has no Academic / Career Development Centre steps: the same as its siblings
            crumb = ('<li>Academic</li><li>Career Development Centre</li><li aria-current="page">%s</li>' % esc(title)
                     if r == "/CDC/PlacementStatistics/" else None)
            return wrap(r, title, desc, lede, body(), crumb=crumb, source=OFF + r, photo=HERO, keywords=KEYS)
    raise KeyError(rel)


def main():
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    for rel, *_ in PAGES:
        with open(os.path.join(SITE, rel.strip("/"), "index.html"), "w", encoding="utf8", newline="\n") as f:
            f.write(page(rel))
        if rel not in have:
            with open(LIST, "a", encoding="utf8", newline="\n") as f:
                f.write(rel + "\n")
        print("wrote", rel)


if __name__ == "__main__":
    main()
