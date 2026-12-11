"""Builds the Health Centre pages from the official content saved in tools/healthcentre/official/, in the look shared
with the Academic pages: About, Facilities, Specialist Doctors, Referral Hospitals/Services, OPD Timings,
Medical Advisory Committee, Our Team and Emergency Contacts.
Keeps the official order and wording. Adds what the official text already says in a form that is quicker to use:
the key numbers as facts, tap-to-call numbers, a week strip for the visiting specialists, an open-now line for the
OPD and the support staff as counts.
Run from the repo root: python tools/healthcentre/healthcentre.py"""
import os
import re
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "curriculum"))
sys.path.insert(0, os.path.join(HERE, "..", "academic"))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")
LIST = os.path.join(ROOT, "tools", "redesigned.txt")

from shell import esc, wrap  # noqa: E402
import academic  # noqa: E402
from academic import initials, related, tracked, words  # noqa: E402

OFF = "https://www.nitrkl.ac.in"
HC = "/HealthCentre/"
PHOTO = "/assets/images/hcbanner.webp"  # the official Health Centre banner
RELATED = [(HC, "About"), (HC + "Facilities/", "Facilities"), (HC + "Doctors/", "Specialist Doctors"),
           (HC + "Referral/", "Referral Hospitals/Services"), (HC + "OPD/", "OPD Timings"),
           (HC + "Medical/", "Medical Advisory Committee"), (HC + "OurTeam/", "Our Team"),
           (HC + "EmergencyContacts/", "Emergency Contacts")]
NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}
DAYS = [("1", "Monday"), ("2", "Tuesday"), ("3", "Wednesday"), ("4", "Thursday"), ("5", "Friday"), ("6", "Saturday"), ("0", "Sunday")]


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        return re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)


def paras(s):
    return [words(p) for p in re.findall(r"<p>(.*?)(?=</p>|<p>)", s, flags=re.S) if words(p)]


def tel(number):
    digits = re.sub(r"\D", "", number)
    if digits.startswith("91") and len(digits) == 12:
        return "+" + digits
    return "+91" + digits.lstrip("0")


def sec(id_, title, inner, cls=""):
    return ('<section class="cx-sec%s" aria-labelledby="%s"><h2 class="cx-h2" id="%s">%s</h2>%s</section>'
            % (cls, id_, id_, esc(title), inner))


def intro(text):
    return '<div class="cx-intro"><p>%s</p></div>' % esc(text)


def person(src, name, lines, have):
    """A card in the Academic Office look: photo (or initials), name, designations, then phone and email links."""
    local = "media" + src + ".webp"
    pic = ('<img class="cx-pp-p" src="/%s" alt="" width="88" height="88" loading="lazy"/>' % local
           if "blank" not in src and local in have else
           '<span class="cx-pp-p cx-pp-i" aria-hidden="true">%s</span>' % initials(name))
    out = ""
    for kind, v in lines:
        if kind == "d":
            out += '<span class="cx-pp-d">%s</span>' % esc(v)
        elif kind == "tel":
            out += '<a class="cx-pp-l" href="tel:%s"><span class="cx-vh">Phone </span>%s</a>' % (tel(v), esc(v))
        elif kind == "mail":
            out += '<a class="cx-pp-l" href="mailto:%s"><span class="cx-vh">Email </span>%s</a>' % (esc(v), esc(v))
    return '<li class="cx-pp">%s<div class="cx-pp-b"><b class="cx-pp-n">%s</b>%s</div></li>' % (pic, esc(name), out)


def testi(block):
    """Name, photo, designations, phone and email of one official testi-wrap card."""
    src = re.search(r'<img src="([^"]+)"', block)
    name = words(re.search(r'<div class="desc">(.*?)</div>', block, flags=re.S).group(1))
    lines = []
    for d in re.findall(r'<div class="designation">(.*?)</div>', block, flags=re.S):
        t = words(d)
        if "fa-phone" in d:
            lines.append(("tel", t))
        elif "fa-envelope" in d:
            if t.strip("- "):
                lines.append(("mail", t.replace("[at]", "@")))
        elif t:
            lines.append(("d", t))
    return (src.group(1) if src else None), name, lines


def call_tiles(s):
    tiles = []
    for sub, num in re.findall(r'<h5 class="info-subtitle">(.*?)</h5>\s*<h4 class="info-title">(.*?)</h4>', s, flags=re.S):
        sub, num = words(sub), words(num)
        tiles.append('<li><a class="hc-call" href="tel:%s"><span class="hc-call-k">%s</span><b class="hc-call-n">%s</b>'
                     '<span class="hc-call-m">Tap to call</span></a></li>' % (tel(num), esc(sub), esc(num)))
    return '<ul class="hc-calls">%s</ul>' % "".join(tiles)


# ---------- About ----------
def about():
    s = official("index")
    text = paras(s)[0]
    staff = re.search(r"(\w+) numbers of full time allopathic doctors, (\w+) visiting specialist doctors", text)
    patients = re.search(r"Near about (\d+) patients are treated annually", text).group(1)
    assert "7 days a week for 365 days" in text
    facts = [("", "7", "days a week, 365 days a year"), ("", str(NUM[staff.group(1)]), "full-time doctors"),
             ("", str(NUM[staff.group(2)]), "visiting specialist doctors"), ("About", format(int(patients), ","), "patients a year")]
    fact_html = "".join('<li class="hc-fact">%s<b>%s</b> <span>%s</span></li>'
                        % ('<span class="hc-fact-a">%s</span> ' % a if a else "", esc(n), esc(t)) for a, n, t in facts)
    have = tracked()
    cards = re.findall(r'<div class="testi-wrap.*?(?=<div class="testi-wrap|<div class="col-md-6">|$)', s, flags=re.S)
    src, name, lines = testi(cards[0])
    office = cards[1]
    oname = words(re.search(r'<div class="desc">(.*?)</div>', office, flags=re.S).group(1))
    olines = [words(d) for d in re.findall(r'<div class="designation">(.*?)</div>', office, flags=re.S)]
    phone = olines.pop()
    addr = ('<address class="hc-addr"><b>%s</b>%s<a href="tel:%s"><span class="cx-vh">Phone </span>%s</a></address>'
            % (esc(oname), "".join("<span>%s</span>" % esc(x) for x in olines), tel(phone), esc(phone)))
    emergency = ('<div class="hc-sos"><p class="hc-sos-k">In an emergency, call at any hour</p>%s'
                 '<a class="hc-sos-more" href="%sEmergencyContacts/">All emergency contacts</a></div>'
                 % (call_tiles(official("EmergencyContacts")), HC))
    return (emergency + intro(text) + '<ul class="hc-facts" aria-label="The Health Centre in numbers">%s</ul>' % fact_html
            + '<div class="hc-two">'
            + sec("hcHead", "Head of Centre", '<ul class="cx-people cx-people--lead">%s</ul>' % person(src, name, lines, have))
            + sec("hcAddr", "Office Address", addr)
            + "</div>")


# ---------- Facilities ----------
def facilities():
    s = official("Facilities")
    items = re.findall(r"<h5[^>]*>(.*?)</h5>\s*<p>(.*?)</p>", s, flags=re.S)
    out = []
    for i, (h, p) in enumerate(items, 1):
        title = words(h).rstrip(":").strip()
        r24 = title.startswith("24-Hour")
        out.append('<li class="hc-fac%s"><span class="hc-fac-n" aria-hidden="true">%s</span>'
                   '<h3 class="hc-fac-t">%s</h3><p>%s</p></li>'
                   % (" hc-fac--24" if r24 else "", "24h" if r24 else "%02d" % i, esc(title), esc(words(p))))
    return sec("hcFac", "What the Health Centre offers", '<ul class="hc-facs">%s</ul>' % "".join(out))


# ---------- Specialist Doctors ----------
def doctors():
    s = official("Doctors")
    trs = re.findall(r"<tr>(.*?)</tr>", s, flags=re.S)
    head = [words(c) for c in re.findall(r"<th>(.*?)</th>", trs[0], flags=re.S)]
    body = [[words(c) for c in re.findall(r"<td>(.*?)</td>", r, flags=re.S)] for r in trs[1:]]
    table = ('<div class="cx-tw"><table class="cx-t cx-t--text cx-t--doc"><caption class="cx-vh">Visiting specialist doctors</caption>'
             '<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
             % ("".join('<th scope="col">%s</th>' % esc(h) for h in head),
                "".join("<tr>%s</tr>" % "".join('<td data-label="%s">%s</td>' % (esc(h), esc(c)) for h, c in zip(head, r))
                        for r in body)))
    by_day = {}
    for name, spec, day, time in body:
        by_day.setdefault(day, []).append((name, spec, time))
    strip = []
    for num, day in DAYS:
        visits = by_day.get(day, [])
        inner = '<span class="hc-day-d">%s</span>' % esc(day)
        inner += "".join('<span class="hc-day-v"><b>%s</b> %s</span>' % (esc(n), esc(t)) for n, sp, t in visits)
        if not visits:
            inner += '<span class="hc-day-x">No specialist</span>'
        strip.append('<li class="hc-day%s" data-day="%s">%s</li>' % (" hc-day--on" if visits else "", num, inner))
    return (intro(paras(s)[0])
            + sec("hcWeek", "Every week", '<ol class="hc-week">%s</ol>' % "".join(strip))
            + sec("hcSched", "Schedule", table))


# ---------- Referral ----------
def referral():
    s = official("Referral")
    ps = paras(s)
    blocks = re.findall(r"<h5[^>]*>(.*?)</h5>\s*<div[^>]*>\s*(<table.*?</table>)", s, flags=re.S)
    out = []
    for i, (h, t) in enumerate(blocks, 1):
        title = words(h).rstrip(":").strip()
        trs = re.findall(r"<tr>(.*?)</tr>", t, flags=re.S)
        head = [words(c) for c in re.findall(r"<th>(.*?)</th>", trs[0], flags=re.S)]
        rows = []
        for r in trs[1:]:
            name, med, credit = [words(c) for c in re.findall(r"<td>(.*?)</td>", r, flags=re.S)]
            cr = esc(credit) if credit == "Yes" else '<span class="hc-cash">%s</span>' % esc(credit)
            rows.append('<tr><th scope="row">%s</th><td data-label="%s">%s</td><td data-label="%s">%s</td></tr>'
                        % (esc(name), esc(head[1]), esc(med), esc(head[2]), cr))
        table = ('<div class="cx-tw"><table class="cx-t cx-t--text cx-t--ref"><caption>%s</caption><thead><tr>%s</tr></thead>'
                 '<tbody>%s</tbody></table></div>'
                 % (esc(title), "".join('<th scope="col">%s</th>' % esc(x) for x in head), "".join(rows)))
        out.append('<section class="cx-sec" aria-labelledby="hcRef%d"><h2 class="cx-h2" id="hcRef%d">%s '
                   '<span class="hc-count">%d hospitals</span></h2>%s</section>' % (i, i, esc(title), len(rows), table))
    notes = "".join("<li>%s</li>" % esc(p) for p in ps[1:])
    return (intro(ps[0]) + "".join(out)
            + sec("hcRefHow", "How referral works", '<ul class="hc-notes">%s</ul>' % notes))


# ---------- OPD Timings ----------
def holiday_dates():
    out = []
    for a, b in re.findall(r'data-date="([\d-]+)"(?: data-end="([\d-]+)")?', academic.holidays()):
        d, end = date.fromisoformat(a), date.fromisoformat(b or a)
        while d <= end:
            out.append(d.isoformat())
            d += timedelta(days=1)
    return out


def hours(text):
    m = re.search(r"(\d+):(\d\d) AM\s*–\s*(\d+):(\d\d) (PM|Noon)", text)
    h2 = int(m.group(3)) + (12 if m.group(5) == "PM" and int(m.group(3)) != 12 else 0)
    return "%02d:%s-%02d:%s" % (int(m.group(1)), m.group(2), h2, m.group(4))


def opd():
    s = official("OPD")
    items = [words(x) for x in re.findall(r"<li>(.*?)</li>", s, flags=re.S)]
    tiles = []
    for it in items:
        when, time = it.split(": ", 1)
        kind = "holiday" if "Sunday" in when else "week"
        tiles.append('<li class="hc-hrs" data-k="' + kind + '"><span class="hc-hrs-k">%s</span> <b class="hc-hrs-t">%s</b></li>' % (esc(when), esc(time)))
    status = ('<p class="hc-open" id="hcOpen" data-week="%s" data-holiday="%s" data-holidays="%s" hidden></p>'
              % (hours(items[0]), hours(items[1]), " ".join(holiday_dates())))
    return intro(paras(s)[0]) + sec("hcHrs", "Timings", status + '<ul class="hc-hours">%s</ul>' % "".join(tiles))


# ---------- Medical Advisory Committee ----------
def medical():
    s = official("Medical")
    src, name, lines = testi(re.search(r'<div class="testi-wrap.*', s, flags=re.S).group(0))
    title = words(re.search(r"<h4[^>]*>(.*?)</h4>", s, flags=re.S).group(1))
    return (intro(paras(s)[0])
            + sec("hcChair", title, '<ul class="cx-people cx-people--lead">%s</ul>' % person(src, name, lines, tracked())))


# ---------- Our Team ----------
def team():
    s = official("OurTeam")
    text = paras(s)[0]
    have = tracked()
    people = []
    for c in re.findall(r'<div class="testi-wrap.*?(?=<div class="col-md-6|<h4|$)', s, flags=re.S):
        src = re.search(r'<img src="([^"]+)"', c).group(1)
        name = words(re.search(r'<div class="desc">(.*?)</div>', c, flags=re.S).group(1))
        lines = []
        for d in re.findall(r'<div class="designation">(.*?)</div>', c, flags=re.S):
            t = words(d)
            if "fa-envelope" in d:
                if t.strip("- "):
                    lines.append(("mail", t))
            elif t:
                lines.append(("d", t))
        people.append(person(src, name, lines, have))
    support = re.search(r"They are supported by: (.*?)\.?$", text).group(1)
    staff = []
    for part in re.split(r",\s*|\s*&\s*", support):
        n, what = part.strip().split(" ", 1)
        staff.append('<li class="hc-staff"><b>%d</b><span>%s</span></li>' % (NUM[n.lower()], esc(what[0].upper() + what[1:])))
    heads = [words(h) for h in re.findall(r"<h4[^>]*>(.*?)</h4>", s, flags=re.S)]
    return (intro(text)
            + sec("hcDocs", heads[0], '<ul class="cx-people">%s</ul>' % "".join(people))
            + sec("hcStaff", "Support staff", '<ul class="hc-staffs">%s</ul>' % "".join(staff)))


# ---------- Emergency Contacts ----------
def emergency():
    return sec("hcSos", "Call at any hour", call_tiles(official("EmergencyContacts")), " hc-sos-sec")


PAGES = [
    # path, title, description, lede, body
    (HC, "Health Centre",
     "The NIT Rourkela Health Centre: outpatient care for employees, their dependants and students, seven days a week, "
     "with free medicines, visiting specialists, referral hospitals and a 24-hour ambulance.",
     "Outpatient care on campus every day of the year, with free medicines and a 24-hour ambulance.", about),
    (HC + "Facilities/", "Facilities",
     "Facilities at the NIT Rourkela Health Centre: 24-hour pharmacy, ambulance and medical helpline, sample collection, "
     "dressing room and observation rooms.",
     "A 24-hour pharmacy, ambulance and helpline, sample collection, a dressing room and observation rooms.", facilities),
    (HC + "Doctors/", "Specialist Doctors",
     "Visiting specialist doctors at the NIT Rourkela Health Centre, with their days and times.",
     "Visiting specialists, the day each one comes and the hours they see patients.", doctors),
    (HC + "Referral/", "Referral Hospitals/Services",
     "Tie-up hospitals of NIT Rourkela within and outside Rourkela, with medical and credit facility, and how referral works.",
     "Tie-up hospitals in Rourkela and beyond, and how patients are referred to them.", referral),
    (HC + "OPD/", "OPD Timings",
     "Outpatient (OPD) timings of the NIT Rourkela Health Centre on weekdays, Sundays and holidays.",
     "When the Institute dispensary sees outpatients, on weekdays, Sundays and holidays.", opd),
    (HC + "Medical/", "Medical Advisory Committee",
     "The Medical Advisory Committee of NIT Rourkela: what it does and who chairs it.",
     "The committee that guides health care at the Institute, and its chairman.", medical),
    (HC + "OurTeam/", "Our Team",
     "Doctors and support staff of the NIT Rourkela Health Centre, with email addresses.",
     "The doctors who run the Health Centre and the staff who support them.", team),
    (HC + "EmergencyContacts/", "Emergency Contacts",
     "24-hour emergency medical helpline and ambulance helpline numbers of NIT Rourkela.",
     "The 24-hour medical helpline and ambulance numbers. Tap a number to call.", emergency),
]


def all_pages():
    pages = {}
    for rel, title, desc, lede, build in PAGES:
        body = build() + related(RELATED, rel)
        pages[rel] = wrap(rel, title, desc, lede, body, source=OFF + rel, photo=PHOTO,
                          keywords="NIT Rourkela, Health Centre, %s, medical, hospital" % title)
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
