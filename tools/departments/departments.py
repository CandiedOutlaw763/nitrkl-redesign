"""Builds the Engineering hub (/Academic/Engineering/) and the 21 pages of each of its 14 departments from the official
pages saved in tools/departments/official/<DEPT>/ by fetch.py, in the look of our other redesigned sections.

Per department: home, About, Academic Programmes, Curricula and Syllabi (plus the bare Curriculum and Syllabus
addresses, which forward ?id= links to our curriculum pages), Laboratories, Research Groups, Running and Closed
Sponsored Projects, Upcoming and Completed Continuing Education, Conferences, Workshops and Seminars, Faculty,
Officers and Staff, Research Scholars, and the Seminar Details viewer.
Keeps the official order and wording, and every entry (official duplicates included).
Run from the repo root: python tools/departments/departments.py [DEPT ...]"""
import html as H
import json
import os
import re
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("curriculum", "academic", "healthcentre", "lawngarden"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")
LIST = os.path.join(ROOT, "tools", "redesigned.txt")

from shell import base_page, esc, wrap  # noqa: E402
from academic import finder, initials, words  # noqa: E402
from healthcentre import sec, tel  # noqa: E402
from lawngarden import in_git  # noqa: E402

OFF = "https://www.nitrkl.ac.in"
DEPTS = [("BM", "Biotechnology and Medical Engineering"), ("CE", "Civil Engineering"), ("CH", "Chemical Engineering"),
         ("CR", "Ceramic Engineering"), ("CS", "Computer Science and Engineering"),
         ("EC", "Electronics and Communication Engineering"), ("EE", "Electrical Engineering"),
         ("FP", "Food Process Engineering"), ("ID", "Industrial Design"), ("MA", "Mathematics"),
         ("ME", "Mechanical Engineering"), ("MM", "Metallurgical and Materials Engineering"), ("MN", "Mining Engineering"),
         ("PH", "Physics and Astronomy")]
SCIENCE = [("CY", "Chemistry"), ("ER", "Earth and Atmospheric Sciences"), ("LS", "Life Science")]  # MA and PH are in DEPTS
OTHER = [("PA", "Planning and Architecture"), ("HS", "Humanities and Social Sciences"), ("SM", "School of Management")]  # its own entry in the Departments menu, not part of the Engineering hub
ALL = DEPTS + SCIENCE + OTHER
NAME = dict(ALL)
PHOTO = {"PA": "ar"}
# pages whose old copy is not a usable shell (the old crawl saved PA About as a "503 Error" page): built on the department home's shell
SHELL_FROM = {("PA", "About"): "/PA/", ("HS", "About"): "/HS/", ("SM", "About"): "/SM/"}  # the old crawl has no HS or SM About page at all  # the official header photos of Planning and Architecture are named ar-N
CLOSE_CEPS = {"BM": "CloseCEPs", "CE": "CloseCEPs"}  # the other twelve call it ClosedCEPs

# (page, title, lede, side-menu group, side-menu label). Closed lists sit under their running list in the menu.
PAGES = [
    ("", None, None, None, None),
    ("About", "About the Department", "What the department works on, its vision and its mission.", "About Us", "About the Department"),
    ("AcademicProgram", "Academic Programmes", "Every programme the department offers, how long it runs and how to get in.",
     "Academics", "Academic Programmes"),
    ("CuricullaSyllabi", "Curricula and Syllabi", "The courses of each programme, semester by semester, with their syllabi.",
     "Academics", "Curricula and Syllabi"),
    ("Laboratory", "Laboratories and Facilities", "The department's laboratories, who runs them and the equipment in each.",
     "Academics", "Laboratories and Facilities"),
    ("ResearchGroup", "Academic Research Groups", "The research groups of the department and the faculty in each.",
     "Research", "Academic Research Groups"),
    ("Projects", "Running Sponsored Projects", "Research projects funded by outside agencies that are running now.",
     "Research", "Sponsored Projects"),
    ("ClosedProjects", "Closed Sponsored Projects", "Sponsored research projects the department has completed.", "Research", "Projects"),
    ("CEPs", "Upcoming Continuing Education", "Short courses for working professionals that are coming up.",
     "Research", "Continuing Education"),
    ("CloseCEPs", "Completed Continuing Education", "Short courses for working professionals the department has run.",
     "Research", "CEPs"),
    ("Conferences", "Upcoming Conferences", "Conferences the department is organising.", "Research", "Conferences"),
    ("ClosedConferences", "Completed Conferences", "Conferences the department has organised.", "Research", "Conferences"),
    ("Workshops", "Upcoming Workshops", "Workshops the department is organising.", "Research", "Workshops"),
    ("ClosedWorkshops", "Completed Workshops", "Workshops the department has organised.", "Research", "Workshops"),
    ("Seminars", "Upcoming Seminars", "Seminars and research talks coming up in the department.", "Research", "Seminars"),
    ("ClosedSeminars", "Completed Seminars", "Seminars and research talks held in the department.", "Research", "Seminars"),
    ("Faculty", "Faculty", "The faculty members of the department, with a link to each profile.", "People", "Faculty"),
    ("Staffs", "Officers and Staff", "The officers and staff who run the department's offices and laboratories.",
     "People", "Officers and Staff"),
    ("ResearchScholars", "Research Scholars", "The department's research scholars and their supervisors.",
     "People", "Research Scholars"),
    ("Curriculum", "Curriculum", "Pick a programme to see its curriculum.", None, None),
    ("Syllabus", "Syllabus", "Pick a programme to see its courses and their syllabi.", None, None),
    ("ViewSeminar", "Seminar Details", "One seminar: speaker, venue, time and abstract.", None, None),
]
MENU = [("About Us", ["About"]), ("Academics", ["AcademicProgram", "CuricullaSyllabi", "Laboratory"]),
        ("Research", ["ResearchGroup", "Projects", "CEPs", "Conferences", "Workshops", "Seminars"]),
        ("People", ["Faculty", "Staffs", "ResearchScholars"])]
PARENT = {"ClosedProjects": "Projects", "CloseCEPs": "CEPs", "ClosedConferences": "Conferences",
          "ClosedWorkshops": "Workshops", "ClosedSeminars": "Seminars", "Curriculum": "CuricullaSyllabi",
          "Syllabus": "CuricullaSyllabi", "ViewSeminar": "Seminars"}
INFO = {p[0]: p for p in PAGES}
HAVE = None


def _read(path):
    with open(path, encoding="utf8") as f:
        return f.read()


def have():
    global HAVE
    if HAVE is None:
        HAVE = in_git()
    return HAVE


def page_name(d, p):
    """The page's folder name in this department (CloseCEPs is ClosedCEPs in twelve of them)."""
    return CLOSE_CEPS.get(d, "ClosedCEPs") if p == "CloseCEPs" else p


def url(d, p=""):
    return "/%s/%s" % (d, page_name(d, p) + "/" if p else "")


def official(d, p):
    """The saved official page; '' when the official site has no such page (404)."""
    with open(os.path.join(HERE, "official", d, (page_name(d, p) or "index") + ".html"), encoding="utf8") as f:
        s = f.read()
    if s.startswith("<!--HTTP"):
        return ""
    return re.sub(r"<!--.*?-->", "", s, flags=re.S)


def left(s):
    """The official main column (without the Related Links column)."""
    a = s.find('<div class="item-left">')
    b = s.find('<div class="item-right">')
    return s[a:b if b > a else len(s)] if a >= 0 else s


def all_pages(d, p):
    """The official page and its continuation pages (?pageNumber=2 ...) in order."""
    out = [official(d, p)]
    n = 2
    while True:
        f = os.path.join(HERE, "official", d, "%s-p%d.html" % (page_name(d, p), n))
        if not os.path.exists(f):
            return out
        out.append(re.sub(r"<!--.*?-->", "", _read(f), flags=re.S))
        n += 1


def site_path(u):
    return re.sub(r"^https?://(www\.)?nitrkl\.ac\.in", "", (u or "").strip())


def pic(src):
    """Our copy of an official picture (/media/...webp) or None."""
    p = site_path(src)
    if not p.startswith("/"):
        return None
    local = "media" + p + ".webp"
    return "/" + local if local in have() else None


def doc(href):
    """A link to an official document: our copy when we have it, else the official address."""
    p = site_path(H.unescape(href))
    if p.startswith("/"):
        for cand in ("media" + p, p.lstrip("/")):
            if cand in have() or os.path.exists(os.path.join(SITE, cand)):
                return "/" + cand
        return OFF + p
    return p


def profile(href):
    """A faculty profile address on our site (/CE/~name/), else the official one."""
    p = site_path(href)
    if re.match(r"^/[A-Za-z]+/~[^/]+/?$", p):
        p = p if p.endswith("/") else p + "/"
        return p if os.path.exists(os.path.join(SITE, p.strip("/"), "index.html")) else OFF + p
    return None


def plural(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def dept_photo(d, n):
    for k in (n, 1, 2, 3):
        p = "media/assets/images/slides/DepartmentSlides/%s-%d.jpg.webp" % (PHOTO.get(d, d.lower()), k)
        if p in have():
            return "/" + p
    return None


# ---------------- side menu, explore band ----------------
def side_menu(d, p):
    cur = PARENT.get(p, p)

    def li(q):
        lab = INFO[q][4]
        if q == p:
            return '<li><a href="%s" aria-current="page">%s</a></li>' % (url(d, q), esc(lab))
        if q == cur:
            return '<li><a class="dp-here" href="%s">%s<span class="cx-vh"> (this section)</span></a></li>' % (url(d, q), esc(lab))
        return '<li><a href="%s">%s</a></li>' % (url(d, q), esc(lab))

    home = ('<li><a href="%s" aria-current="page">Department home</a></li>' % url(d) if p == ""
            else '<li><a href="%s">Department home</a></li>' % url(d))
    groups = "".join('<p class="ip-side-h">%s</p><ul>%s</ul>' % (esc(g), "".join(li(q) for q in qs)) for g, qs in MENU)
    return ('<details class="ip-sec" open><summary class="ip-side-title" id="ipSecH">%s</summary>'
            '<nav aria-labelledby="ipSecH"><ul>%s</ul>%s</nav></details>' % (esc(NAME[d]), home, groups))


def explore(d, p, picks):
    """'More from the department' band at the foot of a page."""
    icons = {"About": "building", "AcademicProgram": "mortarboard", "CuricullaSyllabi": "book",
             "Laboratory": "cpu", "ResearchGroup": "bullseye", "Projects": "briefcase", "CEPs": "award",
             "Conferences": "globe", "Workshops": "lightning-charge", "Seminars": "quote", "Faculty": "person",
             "Staffs": "people", "ResearchScholars": "star"}
    lis = "".join('<li><a href="%s"><span class="ix-flow-n" aria-hidden="true">%02d</span>'
                  '<span class="ix-flow-t"><i class="bi bi-%s" aria-hidden="true"></i>%s</span>'
                  '<span class="ix-flow-d">%s</span><span class="ix-flow-go">Open <i class="bi bi-arrow-right" aria-hidden="true">'
                  '</i></span></a></li>' % (url(d, q), i, icons.get(q, "arrow-right"), esc(INFO[q][4]), esc(INFO[q][2]))
                  for i, q in enumerate([q for q in picks if q != p][:4], 1))
    return ('<section class="cx-sec dp-more" aria-labelledby="dpMoreH"><h2 class="cx-h2" id="dpMoreH">More from %s</h2>'
            '<ul class="dp-flow">%s</ul></section>' % (esc(NAME[d]), lis))


# ---------------- people ----------------
def person_card(name, desig, src, href, extra=""):
    """A small card: photo (or initials), name (linked to the profile), designation and extra lines."""
    p = pic(src) if src and "blank" not in src.lower() and "user" not in src.lower().rsplit("/", 1)[-1] else None
    face = ('<img class="dp-pc-p" src="%s" alt="" width="72" height="72" loading="lazy" decoding="async"/>' % p if p else
            '<span class="dp-pc-p dp-pc-i" aria-hidden="true">%s</span>' % esc(initials(name) if name else "?"))
    nm = ('<a class="dp-pc-n" href="%s">%s</a>' % (esc(href), esc(name)) if href else '<b class="dp-pc-n">%s</b>' % esc(name))
    return ('<li class="dp-pc">%s<div class="dp-pc-b">%s%s%s</div></li>'
            % (face, nm, '<span class="dp-pc-d">%s</span>' % esc(desig) if desig else "", extra))


def mail_line(email):
    email = email.replace("[at]", "@").replace(" ", "").strip()
    if not email:
        return ""
    return '<a class="dp-pc-l" href="mailto:%s"><span class="cx-vh">Email </span>%s</a>' % (esc(email), esc(email))


# ---------------- text ----------------
from academic import clean  # noqa: E402


def rich(html):
    """Official rich text as clean paragraphs and lists (links become plain addresses, linked)."""
    s = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S)
    s = clean(s)
    s = re.sub(r"</?p>", "\n\n", s)
    out = []
    for part in re.split(r"(<[uo]l>.*?</[uo]l>)", s, flags=re.S):
        if part.startswith(("<ul>", "<ol>")):
            items = [i.strip() for i in re.findall(r"<li>(.*?)(?=</li>|<li>|</[uo]l>)", part, flags=re.S) if words(i)]
            tag = part[1:3]
            out.append('<%s class="dp-list">%s</%s>' % (tag, "".join("<li>%s</li>" % i for i in items), tag))
            continue
        for seg in re.split(r"<br>|\n\n", part):
            seg = re.sub(r"\s+", " ", seg).strip()
            seg = re.sub(r"^(</?[bi]>\s*)+$", "", seg)
            if words(seg):
                out.append("<p>%s</p>" % seg)
    return "".join(out)


def h_title(h):
    """An official h2 like '<small>About the</small> Department' or '<img> Vision' as plain words."""
    return words(re.sub(r"<img[^>]*>", "", h))


def about_parts(d):
    """[(title, html)] of the official About page: About the Department, Vision, Mission (in the official order)."""
    s = official(d, "About")
    if about_broken(d):  # the official About page answers with the site's error page: use the department home's About, Vision, Mission
        h = home_parts(d)
        return [(t, b) for t, b in (("About the Department", h["about"]), ("Vision", h["vision"]), ("Mission", h["mission"])) if b]
    out = []
    for blk in re.findall(r'<div class="item-desc">(.*?)</div>\s*(?:<div class="item-img">|</div>)', s, flags=re.S):
        heads = list(re.finditer(r"<h2[^>]*>(.*?)</h2>", blk, flags=re.S))
        for i, m in enumerate(heads):
            body = blk[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(blk)]
            out.append((h_title(m.group(1)), rich(body)))
    return out


def about_broken(d):
    return "An error occurred while processing your request" in official(d, "About")


def about_photo(d):
    if about_broken(d):
        return home_parts(d)["photo"]
    m = re.search(r'<div class="item-img">\s*<img src="([^"]+)"', official(d, "About"))
    return pic(m.group(1)) if m else None


def about_page(d):
    parts = about_parts(d)
    photo = about_photo(d)
    secs = []
    for i, (t, body) in enumerate(parts):
        sid = {"Vision": "vision", "Mission": "mission"}.get(t, "dpAbout%d" % i)
        if t in ("Vision", "Mission"):
            continue
        fig = ('<figure class="dp-fig"><img src="%s" alt="" width="640" height="420" loading="lazy" decoding="async"/></figure>'
               % photo if photo and i == 0 else "")
        secs.append('<section class="cx-sec dp-about" aria-labelledby="%s"><h2 class="cx-h2" id="%s">%s</h2>'
                    '<div class="dp-about-g"><div class="cx-txt dp-txt">%s</div>%s</div></section>' % (sid, sid, esc(t), body, fig))
    vm = [(t, b) for t, b in parts if t in ("Vision", "Mission")]
    if vm:
        secs.append('<div class="dp-vm">%s</div>' % "".join(
            '<section class="dp-vm-c" aria-labelledby="%s"><h2 class="cx-h2" id="%s"><i class="bi bi-%s" aria-hidden="true"></i>'
            '%s</h2><div class="cx-txt">%s</div></section>'
            % (t.lower(), t.lower(), "eye" if t == "Vision" else "bullseye", esc(t), b) for t, b in vm))
    note = ('<p class="dp-note">The official About page of this department currently shows an error, so this text is taken from the '
            '<a href="%s">department home page</a> of the official website.</p>' % (OFF + url(d))) if about_broken(d) else ""
    return "".join(secs) + note + explore(d, "About", ["AcademicProgram", "Laboratory", "ResearchGroup", "Faculty"])


# ---------------- academics ----------------
def programmes_index():
    with open(os.path.join(SITE, "_q", "curriculum", "programmes.json"), encoding="utf8") as f:
        return {p[0]: {"id": p[0], "slug": p[1], "name": p[2], "level": p[3], "years": p[4], "dept": p[5]} for p in json.load(f)}


def curricula(d):
    """[(label, official id, our programme or None)] from the official Curricula and Syllabi page, in its order."""
    progs = programmes_index()
    out = []
    for label, pid in re.findall(r"<td>(.*?)</td>\s*<td>\s*<a href=\"/%s/Curriculum/\?id=(\d+)\"" % d,
                                 left(official(d, "CuricullaSyllabi")), flags=re.S):
        out.append((words(label), int(pid), progs.get(int(pid))))
    return out


def cur_href(prog):
    return "/Academic/Curriculum/%s/" % prog["slug"]


def academic_programmes(d):
    s = left(official(d, "AcademicProgram"))
    head = [words(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", s, flags=re.S)]
    rows = [[words(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
            for r in re.findall(r"<tr>(.*?)</tr>", s.split("<tbody>", 1)[1] if "<tbody>" in s else "", flags=re.S)]
    return head, [r for r in rows if r]


def programme_link(d, programme, spec):
    """Our curriculum page for an Academic Programmes row (same department, level and specialisation), if any."""
    lv = programme.replace(" ", "").lower().rstrip(".")
    for label, pid, prog in curricula(d):
        if not prog:
            continue
        if prog["name"].lower() == spec.lower() and prog["level"].replace(" ", "").lower().rstrip(".") == lv:
            return cur_href(prog)
    return None


def programmes_page(d):
    head, rows = academic_programmes(d)
    if not rows:
        return empty_box("No programmes are listed", "The official Academic Programmes page lists no programmes right now.",
                         d) + explore(d, "AcademicProgram", ["CuricullaSyllabi", "Laboratory", "Faculty", "About"])
    body = []
    for r in rows:
        r = (r + [""] * 5)[:5]
        link = programme_link(d, r[0], r[2])
        spec = ('<a href="%s">%s<span class="cx-vh">: curriculum</span></a>' % (link, esc(r[2])) if link else esc(r[2]))
        body.append('<tr><th scope="row"><span class="dp-lv">%s</span></th><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                    % (esc(r[0]), esc(r[1] if r[1] != "-" else "–") if r[1] else "–", spec, esc(r[3]) or "–", esc(r[4]) or "–"))
    levels = []
    for r in rows:
        if r[0] not in levels:
            levels.append(r[0])
    chips = "".join('<li><b>%d</b> <span>%s</span></li>' % (sum(1 for r in rows if r[0] == lv), esc(lv)) for lv in levels)
    table = ('<div class="cx-tw"><table class="cx-t cx-t--text dp-t"><caption class="cx-vh">Academic programmes of %s</caption>'
             '<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
             % (esc(NAME[d]), "".join('<th scope="col">%s</th>' % esc(h) for h in head[:5]), "".join(body)))
    return (sec("dpProgH", "Programmes at a glance", '<ul class="dp-chips" aria-label="Programmes by degree">%s</ul>' % chips)
            + sec("dpProgT", "All programmes", '<p class="dp-hint">A specialisation in a link opens its curriculum.</p>' + table)
            + admissions_note()
            + explore(d, "AcademicProgram", ["CuricullaSyllabi", "Laboratory", "Faculty", "About"]))


def admissions_note():
    return ('<aside class="cx-note dp-note"><p><b>How to apply.</b> Admission to B.Tech. is through JoSAA and CSAB, to M.Tech. '
            'through CCMT, to M.Sc. through CCMN, and to Ph.D. and M.Tech. (Research) through the Institute\'s own selection. '
            '<a href="/Academic/Admission/">See Admissions</a></p></aside>')


def curricula_cards(d):
    items = curricula(d)
    groups = []
    for label, pid, prog in items:
        lv = prog["level"] if prog else (re.search(r"\(([^)]*?) - ", label).group(1) if re.search(r"\(([^)]*?) - ", label) else "Other")
        if lv not in [g[0] for g in groups]:
            groups.append((lv, []))
        dict(groups)[lv].append((label, pid, prog))
    out = []
    for lv, its in groups:
        cards = []
        for label, pid, prog in its:
            m = re.match(r"(.*?)\s*\((.*)\)\s*$", label)
            name, tail = (m.group(1), m.group(2)) if m else (label, "")
            href = cur_href(prog) if prog else OFF + "/%s/Curriculum/?id=%d" % (d, pid)
            cards.append('<li><a class="dp-cur" href="%s"><span class="dp-cur-k">%s</span><b class="dp-cur-n">%s</b>'
                         '<span class="dp-cur-go">%s <i class="bi bi-arrow-right" aria-hidden="true"></i></span></a></li>'
                         % (esc(href), esc(tail), esc(name), "Courses and syllabi" if prog else "Open on www.nitrkl.ac.in"))
        out.append('<section class="cx-sec" aria-labelledby="dpCur%s"><h2 class="cx-h2" id="dpCur%s">%s</h2><ul class="dp-curs">%s</ul></section>'
                   % (re.sub(r"\W", "", lv), re.sub(r"\W", "", lv), esc(lv), "".join(cards)))
    return out


def curricula_page(d):
    out = curricula_cards(d)
    if not out:
        return empty_box("No curricula are listed", "The official Curricula and Syllabi page lists no programmes right now.", d)
    return "".join(out) + explore(d, "CuricullaSyllabi", ["AcademicProgram", "Laboratory", "Faculty", "About"])


def forward_page(d, kind):
    """The bare /XX/Curriculum/ and /XX/Syllabus/ addresses: forward an official ?id= link to our page, else list the curricula."""
    m = {str(pid): cur_href(prog) for _, pid, prog in curricula(d) if prog}
    note = ('<div class="cx-empty dp-fwd" id="dpFwd" data-kind="%s" data-map="%s"><h2 class="cx-h2">Choose a programme</h2>'
            '<p>The %s of each programme is on its own page now. Pick one below.</p></div>'
            % (kind, esc(json.dumps(m, separators=(",", ":"))), "curriculum" if kind == "curriculum" else "syllabus"))
    return note + "".join(curricula_cards(d))


def empty_box(title, text, d, links=()):
    btns = "".join('<a class="cx-btn %s" href="%s">%s</a>' % ("cx-btn--solid" if i == 0 else "cx-btn--line", h, esc(t))
                   for i, (h, t) in enumerate(links))
    return ('<div class="cx-empty dp-empty"><h2 class="cx-h2">%s</h2><p>%s</p>%s</div>'
            % (esc(title), esc(text), '<p class="dp-btns">%s</p>' % btns if btns else ""))


# ---------------- research lists ----------------
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def iso(day):
    """'10 Dec 2026' as 2026-12-10, or ''."""
    m = re.match(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})", day or "")
    if not m or m.group(2).title() not in MONTHS:
        return ""
    return "%s-%02d-%02d" % (m.group(3), MONTHS[m.group(2).title()], int(m.group(1)))


def no_records(s):
    return "No Records Found" in s


def projects(d, p):
    """[{title, agency, dept, people: [(name, role)], period}] in official order, every page."""
    out = []
    for s in all_pages(d, p):
        for b in re.findall(r'<div class="continuing-education-list">\s*<blockquote>(.*?)</blockquote>', left(s), flags=re.S):
            if no_records(b):
                continue
            h5 = re.search(r"<h5>(.*?)</h5>", b, flags=re.S).group(1)
            smalls = [words(x) for x in re.findall(r"<small>(.*?)</small>", h5, flags=re.S)]
            title = words(re.sub(r"<small>.*?</small>", "", h5, flags=re.S))
            it = {"title": title, "agency": "", "dept": "", "people": [], "period": ""}
            for x in smalls:
                if x.startswith("Sponsoring Agency:"):
                    it["agency"] = x.split(":", 1)[1].strip()
                elif x.startswith("Department:"):
                    it["dept"] = x.split(":", 1)[1].strip()
            for li in re.findall(r"<li>(.*?)</li>", b, flags=re.S):
                t = words(li)
                if "bi-calendar" in li:
                    it["period"] = t
                elif "bi-person" in li:
                    m = re.match(r"(.*?)\s*\(([^()]*)\)\s*$", t)
                    name, role = (m.group(1).strip(), m.group(2)) if m else (t, "")
                    if name:
                        it["people"].append((name, role))
            out.append(it)
    return out


def events(d, p):
    """Continuing education, conferences and workshops: [{title, people, dates, start, brochure}] in official order."""
    out = []
    for s in all_pages(d, p):
        for b in re.findall(r'<div class="continuing-education-list">\s*<blockquote>(.*?)</blockquote>', left(s), flags=re.S):
            if no_records(b):
                continue
            title = words(re.search(r"<h5>(.*?)</h5>", b, flags=re.S).group(1))
            person = re.search(r'<i class="bi bi-person"></i>(.*?)</div>', b, flags=re.S)
            dates = re.search(r'<i class="bi bi-calendar2-week"></i>(.*?)</div>', b, flags=re.S)
            bro = re.search(r'<a href="([^"]+)"[^>]*>\s*<i class="bi bi-download"></i>\s*([^<]*)</a>', b, flags=re.S)
            dates = words(dates.group(1)) if dates else ""
            out.append({"title": title, "people": words(person.group(1)) if person else "", "dates": dates,
                        "start": iso(dates), "brochure": (doc(bro.group(1)), words(bro.group(2)) or "Brochure") if bro else None})
    return out


def seminar_detail(d, p, i):
    f = os.path.join(HERE, "official", d, "%s-s%d.html" % (p, i))
    if not os.path.exists(f):
        return []
    s = _read(f)
    if s.startswith("<!--HTTP"):
        return []
    rows = re.findall(r'<div class="col-md-2 text-label">(.*?)</div>\s*<div class="col-md-10[^"]*">(.*?)</div>\s*</div>', s, flags=re.S)
    return [(words(k).rstrip(":"), v) for k, v in rows]


def seminars(d, p):
    """[{kind, title, speaker, when, venue, day, month, start, detail: [(label, html)]}] in official order."""
    out = []
    for s in all_pages(d, p):
        for b in re.findall(r'<div class="events-short[^"]*">(.*?)(?=<div class="col-lg-12|<div class="events-short|$)',
                            left(s), flags=re.S):
            mon = re.search(r'<span class="month">(.*?)</span>', b, flags=re.S)
            day = re.search(r'<div class="date">(.*?)</div>', b, flags=re.S)
            cp = b.split('<div class="content-part">', 1)[1] if '<div class="content-part">' in b else b
            kind = words(cp.split("<br", 1)[0])
            kind = re.sub(r"\s*On$", "", kind)
            title = words(re.search(r"<h6>(.*?)</h6>", cp, flags=re.S).group(1)) if "<h6>" in cp else ""
            cats = re.findall(r'<div class="categorie">(.*?)</div>', cp, flags=re.S)
            speaker = words(cats[0]) if cats else ""
            when, venue = "", ""
            if len(cats) > 1:
                bits = re.split(r"&nbsp;|\xa0", cats[1].replace("&amp;nbsp;", "&nbsp;"), maxsplit=1)
                when = words(bits[0])
                venue = words(bits[1]) if len(bits) > 1 else ""
            out.append({"kind": kind, "title": title, "speaker": speaker, "when": when, "venue": venue,
                        "day": words(day.group(1)) if day else "", "month": words(mon.group(1)) if mon else "",
                        "start": iso(when)})
    for i, it in enumerate(out):
        it["detail"] = seminar_detail(d, p, i)
    return out


def year_of(it):
    return it.get("start", "")[:4] or "Undated"


def by_year(items):
    groups = []
    for it in items:
        y = year_of(it)
        if not groups or groups[-1][0] != y:
            groups.append((y, []))
        groups[-1][1].append(it)
    return groups


def date_block(start, fallback_day="", fallback_mon=""):
    if start:
        dt = datetime.strptime(start, "%Y-%m-%d")
        return ('<time class="dp-date" datetime="%s"><span class="dp-date-d">%d</span><span class="dp-date-m">%s</span>'
                '<span class="dp-date-y">%d</span></time>' % (start, dt.day, dt.strftime("%b"), dt.year))
    if fallback_day:
        return ('<span class="dp-date"><span class="dp-date-d">%s</span><span class="dp-date-m">%s</span></span>'
                % (esc(fallback_day), esc(fallback_mon)))
    return '<span class="dp-date dp-date--none" aria-hidden="true"><i class="bi bi-calendar3"></i></span>'


def people_line(names):
    return '<p class="dp-li-p"><i class="bi bi-person" aria-hidden="true"></i><span class="cx-vh">Coordinators: </span>%s</p>' % esc(
        ", ".join(n.strip() for n in names.split(",") if n.strip())) if names else ""


def event_card(it, kind):
    bro = ""
    if it["brochure"]:
        href, lab = it["brochure"]
        pdf = href.lower().endswith(".pdf")
        bro = ('<a class="dp-li-a" href="%s"><i class="bi bi-file-earmark-pdf" aria-hidden="true"></i>%s'
               '<span class="cx-vh">: %s</span>%s</a>' % (esc(href), esc(lab), esc(it["title"]),
                                                          ' <abbr title="Portable Document Format">PDF</abbr>' if pdf else ""))
    q = " ".join([it["title"], it["people"], it["dates"]]).lower()
    return ('<li class="dp-li" data-q="%s">%s<div class="dp-li-b"><h3 class="dp-li-t">%s</h3>%s'
            '<p class="dp-li-w"><i class="bi bi-calendar3" aria-hidden="true"></i>%s</p>%s</div></li>'
            % (esc(q), date_block(it["start"]), esc(it["title"]), people_line(it["people"]), esc(it["dates"]) or "Dates not given", bro))


def project_card(it):
    ppl = "".join('<li><span class="dp-role">%s</span> %s</li>' % (esc(r or "Investigator"), esc(n)) for n, r in it["people"])
    q = " ".join([it["title"], it["agency"], it["period"]] + [n for n, _ in it["people"]]).lower()
    return ('<li class="dp-pj" data-q="%s"><h3 class="dp-pj-t">%s</h3>'
            '<p class="dp-pj-a"><span class="dp-k">Sponsoring agency</span> %s</p>%s'
            '<p class="dp-pj-w"><i class="bi bi-calendar3" aria-hidden="true"></i><span class="cx-vh">Period: </span>%s</p></li>'
            % (esc(q), esc(it["title"]), esc(it["agency"]) or "Not given",
               '<ul class="dp-pj-p" aria-label="Investigators">%s</ul>' % ppl if ppl else "", esc(it["period"]) or "Not given"))


def seminar_card(it, idx, pre):
    det = ""
    if it["detail"]:
        rows = []
        for k, v in it["detail"]:
            if k in ("Seminar Title", "Department"):
                continue
            val = rich(v) if k == "Abstract" else esc(words(v))
            if not words(v):
                continue
            rows.append("<dt>%s</dt><dd>%s</dd>" % (esc(k), val))
        if rows:
            det = ('<details class="dp-sem-d"><summary>Speaker, contact and abstract<span class="cx-vh">: %s</span></summary>'
                   '<dl class="dp-dl">%s</dl></details>' % (esc(it["title"]), "".join(rows)))
    q = " ".join([it["kind"], it["title"], it["speaker"], it["when"], it["venue"]]).lower()
    return ('<li class="dp-li dp-sem" id="%s%d" data-q="%s">%s<div class="dp-li-b"><p class="dp-sem-k">%s</p>'
            '<h3 class="dp-li-t">%s</h3><p class="dp-li-p"><i class="bi bi-person" aria-hidden="true"></i>'
            '<span class="cx-vh">Speaker: </span>%s</p><p class="dp-li-w"><i class="bi bi-calendar3" aria-hidden="true"></i>%s</p>'
            '%s%s</div></li>'
            % (pre, idx + 1, esc(q), date_block(it["start"], it["day"], it["month"]), esc(it["kind"] or "Seminar"),
               esc(it["title"]), esc(it["speaker"]) or "Not given", esc(it["when"]) or "Time not given",
               '<p class="dp-li-w"><i class="bi bi-geo-alt" aria-hidden="true"></i><span class="cx-vh">Venue: </span>%s</p>'
               % esc(it["venue"]) if it["venue"] else "", det))


LISTS = {  # page: (kind, other page, noun one|many, what)
    "Projects": ("project", "ClosedProjects", "project|projects", "sponsored projects"),
    "ClosedProjects": ("project", "Projects", "project|projects", "sponsored projects"),
    "CEPs": ("event", "CloseCEPs", "programme|programmes", "continuing education programmes"),
    "CloseCEPs": ("event", "CEPs", "programme|programmes", "continuing education programmes"),
    "Conferences": ("event", "ClosedConferences", "conference|conferences", "conferences"),
    "ClosedConferences": ("event", "Conferences", "conference|conferences", "conferences"),
    "Workshops": ("event", "ClosedWorkshops", "workshop|workshops", "workshops"),
    "ClosedWorkshops": ("event", "Workshops", "workshop|workshops", "workshops"),
    "Seminars": ("seminar", "ClosedSeminars", "seminar|seminars", "seminars"),
    "ClosedSeminars": ("seminar", "Seminars", "seminar|seminars", "seminars"),
}


def list_items(d, p):
    kind = LISTS[p][0]
    if not official(d, p):
        return None
    return projects(d, p) if kind == "project" else events(d, p) if kind == "event" else seminars(d, p)


def switch(d, p, n_here, n_other):
    """Running / Closed (Upcoming / Completed) tabs between the two halves of a list."""
    other = LISTS[p][1]
    closed = p.startswith("Close")
    a, b = (other, p) if closed else (p, other)
    na, nb = (n_other, n_here) if closed else (n_here, n_other)
    la = "Running" if LISTS[p][0] == "project" else "Upcoming"
    lb = "Closed" if LISTS[p][0] == "project" else "Completed"

    def tab(q, lab, n, cur):
        cnt = "–" if n is None else str(n)
        if cur:
            return '<li><a href="%s" aria-current="page">%s <span class="dp-tab-n">%s</span></a></li>' % (url(d, q), lab, cnt)
        return '<li><a href="%s">%s <span class="dp-tab-n">%s</span></a></li>' % (url(d, q), lab, cnt)
    return ('<nav class="dp-tabs" aria-label="%s">%s</nav>'
            % (esc(INFO[p][4] if not closed else INFO[other][4]),
               "<ul>%s%s</ul>" % (tab(a, la, na, not closed), tab(b, lb, nb, closed))))


def list_page(d, p):
    kind, other, noun, what = LISTS[p]
    items = list_items(d, p)
    others = list_items(d, other)
    n_other = None if others is None else len(others)
    top = switch(d, p, None if items is None else len(items), n_other)
    more = explore(d, p, ["Projects", "Seminars", "Conferences", "Workshops", "CEPs", "ResearchGroup"])
    if items is None:
        return top + empty_box("This list is not on the official website",
                               "The official address for this page returns “page not found”, so there is nothing to show here.",
                               d, [(url(d, other), "See %s %s" % ("running" if kind == "project" and other == "Projects" else
                                                                  "upcoming" if not other.startswith("Close") else
                                                                  "closed" if kind == "project" else "completed", what))]) + more
    if not items:
        up = not p.startswith("Close")
        msg = ("No %s %s are listed right now." % ("running" if kind == "project" else "upcoming", what) if up else
               "No %s %s are listed." % ("closed" if kind == "project" else "completed", what))
        go = [(url(d, other), "See the %s %s%s" % ("closed" if kind == "project" and up else "completed" if up else
                                                  "running" if kind == "project" else "upcoming", what,
                                                  "" if n_other is None else " (%d)" % n_other))] if n_other else []
        return top + empty_box("Nothing here at the moment", msg + " The official page shows the same.", d, go) + more
    one, many = noun.split("|")
    fid = "dpList"
    if kind == "project":
        cards = "".join(project_card(it) for it in items)
        lst = '<ul class="dp-pjs" id="%s">%s</ul>' % (fid, cards)
        target = "#%s > li" % fid
    elif kind == "event":
        groups = by_year(items) if p.startswith("Close") else [("", items)]
        lst = ""
        for y, its in groups:
            inner = "".join(event_card(it, p) for it in its)
            lst += (('<section class="dp-yr" aria-labelledby="dpY%s"><h2 class="dp-yr-h" id="dpY%s">%s <span>%s</span></h2>'
                     '<ul class="dp-lis">%s</ul></section>' % (y, y, esc(y), plural(len(its), one, many), inner)) if y else
                    '<ul class="dp-lis">%s</ul>' % inner)
        lst = '<div id="%s">%s</div>' % (fid, lst)
        target = "#%s .dp-li" % fid
    else:
        pre = "s" if p == "Seminars" else "cs"
        lst = '<ul class="dp-lis" id="%s">%s</ul>' % (fid, "".join(seminar_card(it, i, pre) for i, it in enumerate(items)))
        target = "#%s > li" % fid
    find = finder(target, "dpCount", "dpNone", "Find %s" % ("a " + one if one[0] not in "aeiou" else "an " + one),
                  {"project": "Title, agency, investigator or year", "event": "Title, coordinator or month",
                   "seminar": "Title, speaker, type or venue"}[kind], noun, len(items))
    none = '<p class="cx-none" id="dpNone" hidden>Nothing matches those words. Try a shorter or different word.</p>'
    return top + find + lst + none + more


# ---------------- laboratories, research groups ----------------
SENTENCE = re.compile(r"\b(is|are|has|have|was|were|consists|provides|equipped)\b", re.I)


def comma_parts(text):
    parts, depth, cur = [], 0, ""
    for ch in text:
        depth += 1 if ch in "([" else -1 if ch in ")]" else 0
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return [p.strip(" .;") for p in parts if words(p)]


def split_items(html):
    """Equipment of a lab as (label, items): the official paragraphs and list items, each one-line list split at its
    top-level commas (sentences stay whole). A short line ending in a colon (NAME OF EQUIPMENT:) is the label."""
    r = rich(html)
    segs = [x.strip() for x in re.findall(r"<(?:p|li)>(.*?)</(?:p|li)>", r, flags=re.S) if words(x)]
    label, items = "", []
    for seg in segs:
        w = words(seg)
        if w.endswith(":") and len(w) < 60 and not items:
            label = w
            continue
        parts = comma_parts(seg)
        if len(parts) >= 2 and not SENTENCE.search(w) and all(len(words(x)) < 140 for x in parts):
            items += parts
        else:
            items.append(seg)
    return label, items


def labs(d):
    s = left(official(d, "Laboratory"))
    out = []
    for b in re.findall(r'<div class="testi-item\b.*?(?=<div class="testi-item\b|$)', s, flags=re.S):
        img = re.search(r'<img src="([^"]*)"', b)
        nm = re.search(r'<h4 class="name">(.*?)</h4>', b, flags=re.S)
        href = re.search(r'href="([^"]+)"', nm.group(1)) if nm else None
        desig = re.search(r'<span class="designation">(.*?)</span>', b, flags=re.S)
        mail = re.search(r'<span class="email">(.*?)</span>', b, flags=re.S)
        head = re.search(r'<h4 class="heading">(.*?)</h4>', b, flags=re.S)
        sub = re.search(r"<span[^>]*>(.*?)</span>", head.group(1), flags=re.S) if head else None
        desc = re.search(r'<div class="desc">(.*)', b, flags=re.S)
        out.append({"lab": words(re.sub(r"<span.*?</span>", "", head.group(1), flags=re.S)) if head else "",
                    "sub": words(sub.group(1)) if sub else "",
                    "name": words(nm.group(1)) if nm else "", "href": profile(href.group(1)) if href else None,
                    "desig": words(desig.group(1)) if desig else "", "mail": words(mail.group(1)) if mail else "",
                    "img": img.group(1) if img else "", "eq": split_items(desc.group(1)) if desc else ("", [])})
    return out


def labs_page(d):
    ls = labs(d)
    more = explore(d, "Laboratory", ["AcademicProgram", "ResearchGroup", "Faculty", "Staffs"])
    if not ls:
        return empty_box("No laboratories are listed", "The official Laboratory and Facilities page of %s lists no laboratories."
                         % NAME[d], d, [(url(d, "ResearchGroup"), "See the research groups"), (url(d, "Faculty"), "See the faculty")]) + more
    cards = []
    for i, l in enumerate(ls, 1):
        label, eq = l["eq"]
        eqh = ('<p class="dp-eq-l">%s</p>' % esc(label) if label else "") + ('<ul class="dp-eq">%s</ul>' % "".join("<li>%s</li>" % x for x in eq) if len(eq) > 1 else
               "<p>%s</p>" % eq[0] if eq else '<p class="dp-muted">The official page lists no equipment for this laboratory.</p>')
        who = person_card(l["name"], l["desig"], l["img"], l["href"], mail_line(l["mail"])) if l["name"] else ""
        q = " ".join([l["lab"], l["sub"], l["name"]] + [words(x) for x in eq]).lower()
        cards.append('<li class="dp-lab" id="lab%d" data-q="%s"><div class="dp-lab-h"><h2 class="dp-lab-t">%s</h2>%s'
                     '<p class="dp-lab-n">%s</p></div><div class="dp-lab-g"><div class="dp-lab-eq"><h3 class="dp-k">Equipment and facilities</h3>%s</div>'
                     '%s</div></li>'
                     % (i, esc(q), esc(l["lab"]), '<p class="dp-lab-s">%s</p>' % esc(l["sub"]) if l["sub"] else "",
                        plural(len(eq), "item") if len(eq) > 1 else "", eqh,
                        '<div class="dp-lab-who"><h3 class="dp-k">In charge</h3><ul class="dp-pcs dp-pcs--one">%s</ul></div>' % who
                        if who else ""))
    find = finder("#dpLabs > li", "dpCount", "dpNone", "Find a laboratory or a piece of equipment",
                  "Laboratory, instrument or faculty name", "laboratory|laboratories", len(ls))
    return (find + '<ul class="dp-labs" id="dpLabs">%s</ul>' % "".join(cards)
            + '<p class="cx-none" id="dpNone" hidden>No laboratory matches those words. Try a shorter or different word.</p>' + more)


def research_groups(d):
    s = left(official(d, "ResearchGroup"))
    out = []
    for head, part in re.findall(r"<h6[^>]*>(.*?)</h6>(.*?)(?=<h6|$)", s, flags=re.S):
        ppl = []
        for c in re.findall(r'<div class="testi-item1\b.*?(?=<div class="testi-item1\b|$)', part, flags=re.S):
            img = re.search(r'<img src="([^"]*)"', c)
            nm = re.search(r'<span class="name">(.*?)</span>', c, flags=re.S)
            href = re.search(r'href="([^"]+)"', nm.group(1)) if nm else None
            desig = re.search(r'<span class="designation">(.*?)</span>', c, flags=re.S)
            mail = re.search(r'<span class="email">(.*?)</span>', c, flags=re.S)
            ppl.append({"name": words(nm.group(1)) if nm else "", "href": profile(href.group(1)) if href else None,
                        "desig": words(desig.group(1)) if desig else "", "mail": words(mail.group(1)) if mail else "",
                        "img": img.group(1) if img else ""})
        out.append((words(head), ppl))
    return out


def groups_page(d):
    gs = research_groups(d)
    more = explore(d, "ResearchGroup", ["Projects", "Laboratory", "Seminars", "Faculty"])
    if not gs:
        return empty_box("No research groups are listed", "The official Academic Research Group page lists no groups.", d) + more
    jump = "".join('<li><a href="#grp%d"><span class="dp-jump-n">%02d</span>%s<span class="dp-jump-c">%s</span></a></li>'
                   % (i, i, esc(re.sub(r"^Group\s*\d+\s*:\s*", "", g)), plural(len(p), "member")) for i, (g, p) in enumerate(gs, 1))
    secs = []
    for i, (g, ppl) in enumerate(gs, 1):
        m = re.match(r"^(Group\s*\d+)\s*:\s*(.*)$", g)
        label, name = (m.group(1), m.group(2)) if m else ("", g)
        cards = "".join(person_card(p["name"], p["desig"], p["img"], p["href"], mail_line(p["mail"])) for p in ppl)
        secs.append('<section class="cx-sec dp-grp" aria-labelledby="grp%dH" id="grp%d"><p class="dp-grp-k">%s</p>'
                    '<h2 class="cx-h2" id="grp%dH">%s</h2>%s</section>'
                    % (i, i, esc(label) or "Group", i, esc(name),
                       '<ul class="dp-pcs">%s</ul>' % cards if cards else '<p class="dp-muted">No members are listed for this group.</p>'))
    return ('<nav class="dp-jump" aria-label="Research groups on this page"><ul>%s</ul></nav>' % jump
            + "".join(secs) + more)


# ---------------- people ----------------
def directory_cards():
    """Our Faculty directory cards (/FacultyStaff/Faculty/) by profile address."""
    s = _read(os.path.join(SITE, "FacultyStaff", "Faculty", "index.html"))
    a = s.index('id="fsList"')
    a = s.index(">", a) + 1
    b = s.rindex("</ul>", a, s.index('id="fsNone"'))
    lst = s[a:b]
    starts = [m.start() for m in re.finditer(r'<li class="fs-person"', lst)] + [len(lst)]
    out = {}
    for i in range(len(starts) - 1):
        li = lst[starts[i]:starts[i + 1]]
        m = re.search(r'<a class="fs-go" href="([^"]+)"', li)
        if m:
            out[m.group(1)] = li
    return out


def people(d, p):
    """Official Faculty or Officers and Staff cards, every page: [{name, desig, href, img}]."""
    out = []
    for s in all_pages(d, p):
        for c in re.findall(r'<div class="fac-item card">(.*?)(?=<div class="fac-item card">|<ul class="pagination|$)', left(s), flags=re.S):
            img = re.search(r'<img src="([^"]*)"', c)
            h5 = re.search(r"<h5>(.*?)</h5>", c, flags=re.S)
            if not h5:
                continue
            a = re.search(r'<a href="([^"]*)">(.*?)</a>', h5.group(1), flags=re.S)
            small = re.search(r"<small>(.*?)</small>", h5.group(1), flags=re.S)
            name = words(a.group(2)) if a else words(re.sub(r"<small>.*?</small>", "", h5.group(1), flags=re.S))
            out.append({"name": name, "desig": words(small.group(1)) if small else "",
                        "href": profile(a.group(1)) if a and a.group(1) else None, "img": img.group(1) if img else ""})
    return out


def fs_card(pp, dept_name):
    """A card in the Faculty directory look (fs-person), built from the official entry."""
    name = pp["name"] or "Name not given"
    src = pic(pp["img"]) if pp["img"] and "blank" not in pp["img"].lower() else None
    face = ('<img src="%s" alt="" width="240" height="280" loading="lazy" decoding="async">' % src if src else
            '<span class="fs-ini" aria-hidden="true">%s</span>' % esc(initials(name) if pp["name"] else "?"))
    go = ('<a class="fs-go" href="%s">View profile <i class="bi bi-arrow-right" aria-hidden="true"></i><span class="ix-sr">: %s</span></a>'
          % (esc(pp["href"]), esc(name)) if pp["href"] else "")
    return ('<li class="fs-person" data-l="%s" data-s="%s"><div class="fs-pic">%s</div><div class="fs-txt"><h3><span data-m>%s</span></h3>'
            '<p class="fs-desig" data-m>%s</p><p class="fs-dept" data-m>%s</p></div>%s</li>'
            % (esc(name[:1].upper()), esc(" ".join([name, pp["desig"], dept_name])), face, esc(name), esc(pp["desig"]),
               esc(dept_name), go))


def directory(d, p, cards, noun, title):
    """Search box, A-Z letters and the cards, driven by staff.js like the Faculty directory."""
    base = url(d, p)
    letters = sorted(set(re.findall(r'data-l="([A-Z])"', "".join(cards))))
    az = ['<li><a class="fs-az-all" href="%s" data-l="">All</a></li>' % base]
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        az.append('<li><a href="%s?letter=%s" data-l="%s"><span class="ix-sr">Names starting with </span>%s</a></li>' % (base, ch, ch, ch)
                  if ch in letters else
                  '<li><span aria-disabled="true"><span class="ix-sr">No names starting with </span>%s</span></li>' % ch)
    return ('<form class="px-find" id="fsFind" role="search" aria-label="Search %s" method="get">'
            '<label for="fsQ">Search by name or designation</label>'
            '<div class="px-find-row"><div class="px-q"><input id="fsQ" name="q" type="search" autocomplete="off" spellcheck="false" '
            'placeholder="Search by name or designation..." aria-describedby="fsQHint"><i class="bi bi-search" aria-hidden="true"></i></div>'
            '<button class="ix-btn" type="submit">Search <i class="bi bi-arrow-right" aria-hidden="true"></i></button></div>'
            '<div class="px-find-foot"><p class="ix-hint" id="fsQHint">Every word you type must appear in the person\'s details.</p></div></form>'
            '<nav class="fs-az" id="fsAz" aria-label="Browse by first letter of the name"><ul>%s</ul></nav>'
            '<div class="px-status"><h2 id="fsH" tabindex="-1">%s</h2><p class="px-count" id="fsCount" aria-live="polite"></p></div>'
            '<ul class="fs-people fs-people--cards" id="fsList" data-noun="%s">%s</ul>'
            '<p class="px-none" id="fsNone" hidden><strong>No one matches your search.</strong> Check the spelling, use fewer words or choose <b>All</b> letters.</p>'
            '<nav class="px-pages" id="fsPages" aria-label="Pages" hidden></nav>'
            % (esc(title.lower().replace("all ", "the ", 1) + " of " + NAME[d]), "".join(az), esc(title), esc(noun), "".join(cards)))


def faculty_page(d, dircards):
    ppl = people(d, "Faculty")
    more = explore(d, "Faculty", ["ResearchGroup", "Staffs", "Laboratory", "Projects"])
    if not ppl:
        return empty_box("No faculty are listed", "The official Faculty page lists no one right now.", d) + more
    cards = []
    for pp in ppl:
        li = dircards.get(pp["href"]) if pp["href"] else None
        cards.append(li if li else fs_card(pp, NAME[d]))
    return directory(d, "Faculty", cards, "faculty members", "All faculty members") + more


def staff_page(d):
    ppl = people(d, "Staffs")
    more = explore(d, "Staffs", ["Faculty", "Laboratory", "ResearchScholars", "About"])
    named = [pp for pp in ppl if pp["name"]]
    if not named:
        return empty_box("No officers or staff are listed", "The official Officers and Staff page lists no one right now.", d) + more
    note = ('<p class="dp-hint">%s on the official page %s no name, so %s left out here.</p>'
            % (plural(len(ppl) - len(named), "entry", "entries"), "has" if len(ppl) - len(named) == 1 else "have",
               "it is" if len(ppl) - len(named) == 1 else "they are") if len(named) < len(ppl) else "")
    return directory(d, "Staffs", [fs_card(pp, NAME[d]) for pp in named], "officers and staff", "All officers and staff") + note + more


def scholars(d):
    s = left(official(d, "ResearchScholars"))
    body = s.split("<tbody>", 1)[1] if "<tbody>" in s else ""
    return [[words(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)] for r in re.findall(r"<tr>(.*?)</tr>", body, flags=re.S)]


def scholars_page(d):
    rows = [r for r in scholars(d) if any(r)]
    more = explore(d, "ResearchScholars", ["Faculty", "ResearchGroup", "Seminars", "Projects"])
    if not rows:
        return empty_box("No research scholars are listed",
                         "The official Research Scholars page has the table headings Student Name, Programme Name and Supervisor "
                         "Name but no rows. Seminars by research scholars are listed under Seminars.",
                         d, [(url(d, "ClosedSeminars"), "See completed seminars"), (url(d, "Faculty"), "See the faculty")]) + more
    body = "".join('<tr><th scope="row">%s</th><td>%s</td><td>%s</td></tr>' % tuple(esc(x) for x in (r + ["", "", ""])[:3]) for r in rows)
    return (finder("#dpSch tbody tr", "dpCount", "dpNone", "Find a research scholar", "Name, programme or supervisor",
                   "scholar|scholars", len(rows))
            + '<div class="cx-tw"><table class="cx-t cx-t--text" id="dpSch"><caption class="cx-vh">Research scholars of %s</caption>'
              '<thead><tr><th scope="col">Student Name</th><th scope="col">Programme Name</th><th scope="col">Supervisor Name</th></tr></thead>'
              '<tbody>%s</tbody></table></div><p class="cx-none" id="dpNone" hidden>No one matches those words.</p>' % (esc(NAME[d]), body)
            + more)


# ---------------- department home ----------------
def home_parts(d):
    s = official(d, "")
    about = re.search(r'<div class="content">(.*?)</div>', s, flags=re.S)
    photo = (re.search(r'<div class="item-about-left">(?:(?!<div class="item-notice-board">).)*?<img src="([^"]+)"', s, flags=re.S)  # HS: after the text
             or re.search(r'<div class="item-pic">\s*<img src="([^"]+)"', s))
    stats = [(t, words(n), words(lab)) for t, n, lab in
             re.findall(r'<div class="item" title="([^"]*)">\s*<h4 class="counter">(.*?)</h4>(.*?)</div>', s, flags=re.S)]
    vis = re.search(r'<div class="vision-content">(.*?)</div>\s*<div class="mission-content">(.*?)</div>', s, flags=re.S)
    if not vis:  # Planning and Architecture: one block, Vision then Mission
        vis = re.search(r'<div class="vision-mission-container">\s*<div class="content">(.*?)(<h2[^>]*>\s*Mission.*?)</div>', s, flags=re.S)
    progs = []
    ap = re.search(r'<div class="acadmic-programe">(.*?)<div class="more">', s, flags=re.S)
    items = [re.findall(r"<li>(.*?)</li>", it, flags=re.S) for it in re.findall(r'<div class="item">\s*<ul>(.*?)</ul>', ap.group(1) if ap else "", flags=re.S)]
    if not ap:  # Planning and Architecture: "Our Programs" cards, the level in the card header
        items = [[hd] + re.findall(r"<li>(.*?)</li>", ul, flags=re.S) for hd, ul in re.findall(
            r'<div class="item card">\s*<div class="card-header">(.*?)</div>\s*<div class="card-body">\s*<ul>(.*?)</ul>', s, flags=re.S)]
    for lis in items:
        level = words(lis[0]) if lis else ""
        degs, adm = [], []
        for li in lis[1:]:
            h6 = re.search(r"<h[46]>(.*?)</h[46]>", li, flags=re.S)
            rest = li[h6.end():] if h6 else li
            if h6 and words(h6.group(1)) == "Admission Through":
                adm = [(a, words(t)) for a, t in re.findall(r'<a href="([^"]*)"[^>]*>(.*?)</a>', rest, flags=re.S)]
                if not adm and words(rest):
                    adm = [("", words(rest))]
            elif h6:
                degs.append((words(h6.group(1)), [words(x) for x in re.split(r"<br\s*/?>", rest) if words(x)]))
        progs.append((level, degs, adm))
    fac = [(img, words(re.sub(r"<small>.*?</small>", "", n, flags=re.S)), words(sm), href) for img, n, sm, href in re.findall(
        r'<div class="img-box">\s*<img src="([^"]*)"[^>]*>\s*</div>\s*<h5>(.*?)<small>(.*?)</small>\s*</h5>\s*<a href="([^"]*)"',
        s, flags=re.S)]
    sp = []
    for b in re.findall(r'<div class="sponsor-pro">.*?(?=<div class="col-md-6">|</article>)', s, flags=re.S)[:1]:
        for t, ag, prof, dt in re.findall(r'<h6>(.*?)</h6>\s*<h5>(.*?)</h5>\s*<div class="prof">(.*?)</div>\s*<span class="date[^"]*">(.*?)</span>',
                                          b, flags=re.S):
            names = ", ".join(words(x) for x in re.findall(r"<span>(.*?)</span>", prof, flags=re.S) if words(x))
            sp.append((words(t), words(ag), names, words(dt)))
    hod = re.search(r'<article class="department-head-message.*?</article>', s, flags=re.S)
    h = {}
    if hod:
        hb = hod.group(0)
        img = re.search(r'<img src="([^"]+)" class="hodimage"', hb)
        nm = re.search(r"<h5>(.*?)<small>(.*?)</small>", hb, flags=re.S)
        href = re.search(r'<a href="([^"]+)"', nm.group(1)) if nm else None
        info = re.search(r'<div class="info">(.*?)</div>', hb, flags=re.S).group(1)
        phones = [(words(n), words(lab).strip("()")) for n, lab in
                  re.findall(r'<i class="fa fa-phone"></i>(.*?)<span>(.*?)</span>', info, flags=re.S)]
        mail = re.search(r'<i class="fa fa-envelope"></i>\s*([^<\s]+)', info)
        quote = re.search(r'<div class="item-message">.*?<h3>(.*?)</h3>.*?<h4>(.*?)</h4>', hb, flags=re.S)
        h = {"img": img.group(1) if img else "", "name": words(nm.group(1)) if nm else "", "desig": words(nm.group(2)) if nm else "",
             "href": profile(href.group(1)) if href else None, "phones": phones, "mail": mail.group(1) if mail else "",
             "quote": words(quote.group(1)) if quote else "", "by": words(quote.group(2)).lstrip("-– ").strip() if quote else ""}
    return {"about": rich(re.sub(r"<h2.*?</h2>", "", about.group(1), flags=re.S)) if about else "", "photo": pic(photo.group(1)) if photo else None, "stats": stats,
            "vision": rich(re.sub(r"<h2.*?</h2>", "", vis.group(1), flags=re.S)) if vis else "",
            "mission": rich(re.sub(r"<h2.*?</h2>", "", vis.group(2), flags=re.S)) if vis else "",
            "progs": progs, "faculty": fac, "projects": sp, "hod": h}


def placement(d):
    f = os.path.join(HERE, "official", d, "placement.json")
    return json.loads(_read(f)) if os.path.exists(f) else []


def lakh(v):
    return ("%.2f" % v).rstrip("0").rstrip(".")


def placement_block(d):
    rows = placement(d)
    if not rows:
        return ""
    years = []
    for r in rows:
        if r["year"] not in years:
            years.append(r["year"])
    panels, tabs = [], []
    for i, y in enumerate(years):
        rs = [r for r in rows if r["year"] == y]
        top = max([r["maximum"] for r in rs] + [1])
        trs = []
        for r in rs:
            if not r["offers"] and not r["maximum"]:
                trs.append('<tr><th scope="row">%s</th><td colspan="5" class="dp-muted">No records</td></tr>' % esc(r["programme"]))
                continue
            bar = '<span class="dp-bar" aria-hidden="true"><span style="width:%d%%"></span></span>' % round(100 * r["average"] / top)
            trs.append('<tr><th scope="row">%s</th><td>%s</td><td>%s</td><td>%s</td><td>%s%s</td><td>%s</td></tr>'
                       % (esc(r["programme"]), r["offers"], lakh(r["minimum"]), lakh(r["median"]), lakh(r["average"]), bar,
                          lakh(r["maximum"])))
        pid = "dpPl%d" % i
        tabs.append('<li><button type="button" class="dp-yb" aria-controls="%s" aria-pressed="%s">%s</button></li>'
                    % (pid, "true" if i == 0 else "false", esc(y)))
        panels.append('<div class="cx-tw dp-pl" id="%s"%s><table class="cx-t cx-t--text dp-t dp-plt"><caption>Placement %s, '
                      'salary in lakh rupees a year</caption><thead><tr><th scope="col">Programme</th><th scope="col">Offers</th>'
                      '<th scope="col">Minimum</th><th scope="col">Median</th><th scope="col">Average</th><th scope="col">Maximum</th>'
                      '</tr></thead><tbody>%s</tbody></table></div>' % (pid, "" if i == 0 else " hidden", esc(y), "".join(trs)))
    return sec("dpPlace", "Placement Statistics",
               '<div class="dp-yrs" data-dp-years><p class="dp-k" id="dpPlK">Academic year</p><ul aria-labelledby="dpPlK">%s</ul></div>%s'
               '<p class="dp-hint">Figures from the official department page. Programmes with no placement record show “No records”.</p>'
               % ("".join(tabs), "".join(panels)))


def counts(d, p):
    it = list_items(d, p) if p in LISTS else None
    return None if it is None else len(it)


def home_page(d):
    h = home_parts(d)
    out = []
    # jump tiles
    tiles = [("About", "building"), ("AcademicProgram", "mortarboard"), ("CuricullaSyllabi", "book"),
             ("Laboratory", "cpu"), ("ResearchGroup", "bullseye"), ("Projects", "briefcase"), ("Seminars", "quote"),
             ("Faculty", "person"), ("Staffs", "people")]
    out.append('<nav class="dp-quick" aria-label="In this department"><ul>%s</ul></nav>' % "".join(
        '<li><a href="%s"><i class="bi bi-%s" aria-hidden="true"></i><span>%s</span></a></li>' % (url(d, q), ic, esc(INFO[q][4]))
        for q, ic in tiles))
    # about + numbers
    fig = ('<figure class="dp-fig"><img src="%s" alt="" width="640" height="420" loading="lazy" decoding="async"/></figure>' % h["photo"]
           if h["photo"] else "")
    out.append('<section class="cx-sec dp-about" aria-labelledby="dpAboutH"><h2 class="cx-h2" id="dpAboutH">About the Department</h2>'
               '<div class="dp-about-g"><div class="cx-txt dp-txt">%s<p><a class="cx-btn cx-btn--line" href="%s">Read more about the '
               'department</a></p></div>%s</div></section>' % (h["about"], url(d, "About"), fig))
    if h["stats"]:
        out.append(sec("dpNum", "The department in numbers", '<ul class="dp-stats">%s</ul>' % "".join(
            '<li><b>%s</b><span>%s</span>%s</li>' % (esc(n), esc(lab.capitalize() if lab.isupper() else lab),
                                                      '<span class="cx-vh"> (%s)</span>' % esc(t) if t else "")
            for t, n, lab in h["stats"])))
    if h["vision"] or h["mission"]:
        out.append('<div class="dp-vm">%s%s</div>' % (
            '<section class="dp-vm-c" aria-labelledby="vision"><h2 class="cx-h2" id="vision"><i class="bi bi-eye" aria-hidden="true"></i>'
            'Vision</h2><div class="cx-txt">%s</div></section>' % h["vision"] if h["vision"] else "",
            '<section class="dp-vm-c" aria-labelledby="mission"><h2 class="cx-h2" id="mission"><i class="bi bi-bullseye" aria-hidden="true"></i>'
            'Mission</h2><div class="cx-txt">%s</div></section>' % h["mission"] if h["mission"] else ""))
    # programmes
    if h["progs"]:
        cards = []
        for level, degs, adm in h["progs"]:
            dl = "".join('<div class="dp-pg-d"><h4>%s</h4><ul>%s</ul></div>' % (esc(g), "".join("<li>%s</li>" % esc(x) for x in xs))
                         for g, xs in degs)
            ad = ", ".join(('<a href="%s">%s</a>' % (esc(a), esc(t)) if a else esc(t)) for a, t in adm)
            cards.append('<li class="dp-pg"><h3 class="dp-pg-t">%s</h3>%s%s</li>'
                         % (esc(level), dl, '<p class="dp-pg-a"><span class="dp-k">Admission through</span> %s</p>' % ad if ad else ""))
        out.append(sec("dpProg", "Academic Programmes", '<ul class="dp-pgs">%s</ul><p class="dp-btns"><a class="cx-btn cx-btn--solid" '
                       'href="%s">All programmes</a><a class="cx-btn cx-btn--line" href="%s">Curricula and syllabi</a></p>'
                       % ("".join(cards), url(d, "AcademicProgram"), url(d, "CuricullaSyllabi"))))
    # head of department
    hd = h["hod"]
    if hd.get("name"):
        lines = "".join('<a class="dp-pc-l" href="tel:%s"><i class="bi bi-telephone" aria-hidden="true"></i>%s'
                        '<span class="dp-pc-m">%s</span></a>' % (tel(n), esc(n), esc({"HOD": "Head", "Off": "Office"}.get(l, l)))
                        for n, l in hd["phones"])
        lines += mail_line(hd["mail"])
        quote = ('<figure class="dp-quote"><blockquote><p>%s</p></blockquote><figcaption>%s</figcaption></figure>'
                 % (esc(hd["quote"]), esc(hd["by"])) if hd["quote"] else "")
        out.append(sec("dpHod", "Head of the Department", '<div class="dp-hod"><ul class="dp-pcs dp-pcs--lead">%s</ul>%s</div>'
                       % (person_card(hd["name"], hd["desig"], hd["img"], hd["href"], lines), quote)))
    # events
    ev = [("CEPs", "CEP", "award"), ("Conferences", "Conference", "globe"), ("Workshops", "Workshop", "lightning-charge"), ("Seminars", "Seminar", "quote")]
    evl = []
    for q, lab, ic in ev:
        up, done = counts(d, q), counts(d, LISTS[q][1])
        evl.append('<li><a href="%s"><i class="bi bi-%s" aria-hidden="true"></i><b>%s</b><span>%s upcoming · %s completed</span></a></li>'
                   % (url(d, q), ic, esc(INFO[q][4]), "–" if up is None else up, "–" if done is None else done))
    out.append(sec("dpEv", "Events and Happenings", '<ul class="dp-evs">%s</ul>' % "".join(evl)))
    # sponsored projects
    if h["projects"]:
        cards = "".join('<li class="dp-pj"><h3 class="dp-pj-t">%s</h3><p class="dp-pj-a"><span class="dp-k">Sponsoring agency</span> %s</p>'
                        '%s<p class="dp-pj-w"><i class="bi bi-calendar3" aria-hidden="true"></i><span class="cx-vh">Period: </span>%s</p></li>'
                        % (esc(t), esc(a), '<p class="dp-li-p"><i class="bi bi-person" aria-hidden="true"></i><span class="cx-vh">Investigators: </span>%s</p>'
                           % esc(n) if n else "", esc(dt)) for t, a, n, dt in h["projects"])
        n_run, n_closed = counts(d, "Projects"), counts(d, "ClosedProjects")
        out.append(sec("dpPj", "Sponsored Projects", '<ul class="dp-pjs dp-pjs--home">%s</ul><p class="dp-btns"><a class="cx-btn cx-btn--solid" '
                       'href="%s">Running projects (%s)</a><a class="cx-btn cx-btn--line" href="%s">Closed projects (%s)</a></p>'
                       % (cards, url(d, "Projects"), n_run, url(d, "ClosedProjects"), n_closed)))
    out.append(placement_block(d))
    # faculty strip
    if h["faculty"]:
        cards = "".join(person_card(n, sm, img, profile(href)) for img, n, sm, href in h["faculty"])
        out.append(sec("dpFac", "Faculty", '<ul class="dp-pcs dp-pcs--mini">%s</ul><p class="dp-btns"><a class="cx-btn cx-btn--solid" '
                       'href="%s">Faculty directory with search</a></p>' % (cards, url(d, "Faculty"))))
    return "".join(out)


def home_lede(d):
    t = words(home_parts(d)["about"])
    first = re.split(r"(?<=[.])\s", t, maxsplit=1)[0]
    return first if len(first) < 260 else first[:250].rsplit(" ", 1)[0] + "…"


# ---------------- seminar details viewer ----------------
def viewer_page(d):
    up, done = counts(d, "Seminars"), counts(d, "ClosedSeminars")
    return empty_box("Pick a seminar", "Each seminar's speaker, contact and abstract now open right in the seminar lists.",
                     d, [(url(d, "Seminars"), "Upcoming seminars (%s)" % up), (url(d, "ClosedSeminars"), "Completed seminars (%s)" % done)])


# ---------------- Engineering hub ----------------
HUB_ICONS = {"BM": "bme", "CE": "ce", "CH": "ce-icon", "CR": "ce-icon2", "CS": "cse", "EC": "ece", "EE": "ee", "FP": "fpe", "ID": "ie",
             "MA": "dicon4", "ME": "me", "MM": "mme", "MN": "me-icon", "PH": "dicon5"}


HUB_PAGES = ["Engineering", "Science"]


def hub_official(name="Engineering"):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        return f.read()


def hub_parts(name):
    """The official hub page of a Departments group. Engineering and Science have different layouts; both are read."""
    s = hub_official(name)
    intro = words(re.search(r'<div class="(?:item|about)-content">\s*<h2>.*?</h2>(.*?)</div>', s, flags=re.S).group(1))
    depts = [(h.strip("/"), words(n)) for h, n in re.findall(r'<a href="(/[A-Z]{2}/)">\s*<div class="icon-box">.*?<h5>(.*?)</h5>', s, flags=re.S)]
    depts = depts or [(h.strip("/"), words(n)) for h, n in re.findall(r'<h4>\s*<a href="(/[A-Z]{2}/)">(.*?)</a>', s, flags=re.S)]
    glance = [(words(n), words(l)) for n, l in re.findall(r'<div class="item">\s*<h3>(.*?)</h3>(.*?)</div>', s, flags=re.S)]
    glance = glance or [(words(n), words(l)) for n, l in
                        re.findall(r'<div class="item">\s*<h5>(.*?)</h5>\s*<div class="desc">(.*?)</div>', s, flags=re.S)]
    quote = re.search(r'<div class="message-content">(.*?)</div>\s*<h4>(.*?)</h4>', s, flags=re.S)
    img = re.search(r'<img src="(/assets/images/[a-z]+-about\.jpg)"', s)
    banner = re.search(r'<div class="carousel-item active">\s*<img src="([^"]+)"', s)  # Science opens with a photo slider
    return {"intro": intro, "depts": depts, "glance": glance, "photo": pic(img.group(1)) if img else None,
            "banner": pic(banner.group(1)) if banner else None,
            "quote": (words(quote.group(1)), words(quote.group(2)).lstrip("-– ").strip()) if quote else None}


def hub_page(name="Engineering"):
    h = hub_parts(name)
    cards = []
    for code, dname in h["depts"]:
        hp = home_parts(code)
        fac = next((n for t, n, l in hp["stats"] if "facult" in l.lower()), None)
        ph = dept_photo(code, 1)
        cards.append('<li><a class="dp-hub" href="/%s/">%s<span class="dp-hub-b"><b class="dp-hub-n">%s</b>'
                     '<span class="dp-hub-m">%s</span><span class="dp-hub-go">Visit the department <i class="bi bi-arrow-right" aria-hidden="true"></i>'
                     '</span></span></a></li>'
                     % (code, '<img class="dp-hub-p" src="%s" alt="" width="480" height="270" loading="lazy" decoding="async"/>' % ph if ph else "",
                        esc(dname), plural(int(fac), "faculty member") if fac and fac.isdigit() else "&nbsp;"))
    photo = h["photo"]
    out = ('<section class="cx-sec dp-about" aria-labelledby="dpHubA"><h2 class="cx-h2" id="dpHubA">%s at NIT Rourkela</h2>'
           '<div class="dp-about-g%s"><div class="cx-txt dp-txt"><p>%s</p></div>%s</div></section>'
           % (esc(name), "" if photo else " dp-about-g--solo", esc(h["intro"]),
              '<figure class="dp-fig"><img src="%s" alt="" width="640" height="420" loading="lazy" decoding="async"/></figure>'
              % photo if photo else ""))
    out += sec("dpHubG", "%s @ NITR at a glance" % name, '<ul class="dp-stats dp-stats--4">%s</ul>' % "".join(
        '<li><b>%s</b><span>%s</span></li>' % (esc(n), esc(l)) for n, l in h["glance"]))
    out += sec("dpHubD", "Departments", '<ul class="dp-hubs">%s</ul>' % "".join(cards))
    if h["quote"]:
        out += ('<figure class="dp-quote dp-quote--wide"><blockquote><p>%s</p></blockquote><figcaption>%s</figcaption></figure>'
                % (esc(h["quote"][0]), esc(h["quote"][1])))
    return out, h["intro"], h["depts"]


# ---------------- build ----------------
STAFF_CSS = ('<link href="/assets/site/inner-sections.css" rel="stylesheet"/>\n<link href="/assets/site/publications.css" rel="stylesheet"/>\n'
             '<link href="/assets/site/staff.css" rel="stylesheet"/>')


def finish(s, d, p):
    """Our side menu, a single aria-current, and (for the directories) the Faculty directory's styles and script."""
    s, n = re.subn(r'<details class="ip-sec".*?</details>', lambda m: side_menu(d, p), s, count=1, flags=re.S)
    assert n == 1, (d, p)
    if p in ("Faculty", "Staffs"):
        s = s.replace('<link href="/assets/site/curriculum.css" rel="stylesheet"/>',
                      STAFF_CSS + '\n<link href="/assets/site/curriculum.css" rel="stylesheet"/>', 1)
        s = s.replace('<script src="/assets/site/curriculum.js" defer></script>',
                      '<script src="/assets/site/curriculum.js" defer></script>\n<script src="/assets/site/staff.js" defer></script>', 1)
    if p == "ViewSeminar":
        s = s.replace('<main id="main" class="cp ip"', '<main id="main" class="cp ip" data-viewer="%s-viewseminar"' % d.lower(), 1)
    return s


def build_dept(d):
    dircards = directory_cards()
    out = {}
    for p, title, lede, _, _ in PAGES:
        if p == "":
            body, title, lede = home_page(d), NAME[d], home_lede(d)
        elif p == "About":
            body = about_page(d)
        elif p == "AcademicProgram":
            body = programmes_page(d)
        elif p == "CuricullaSyllabi":
            body = curricula_page(d)
        elif p in ("Curriculum", "Syllabus"):
            body = forward_page(d, p.lower())
        elif p == "Laboratory":
            body = labs_page(d)
        elif p == "ResearchGroup":
            body = groups_page(d)
        elif p in LISTS:
            body = list_page(d, p)
        elif p == "Faculty":
            body = faculty_page(d, dircards)
        elif p == "Staffs":
            body = staff_page(d)
        elif p == "ResearchScholars":
            body = scholars_page(d)
        elif p == "ViewSeminar":
            body = viewer_page(d)
        base = url(d, p)
        crumb = None if p == "" else '<li><a href="%s">%s</a></li><li aria-current="page">%s</li>' % (url(d), esc(NAME[d]), esc(title))
        crumb = None if p == "" else crumb
        photo = dept_photo(d, 1 if p in ("", "About") else 2)
        shell = SHELL_FROM.get((d, p), base)
        html = wrap(shell, title if p else NAME[d], "%s, %s, NIT Rourkela: %s" % (title, NAME[d], lede) if p else lede, lede, body,
                    crumb=None, source=OFF + base, photo=photo)
        if shell != base:  # borrowed from the department home: its own address and the full breadcrumb
            html = html.replace('<link rel="canonical" href="%s%s"/>' % (OFF, shell), '<link rel="canonical" href="%s%s"/>' % (OFF, base.rstrip("/")), 1)
            html = re.sub(r'<li aria-current="page">[^<]*</li>', lambda m: crumb, html, count=1)
        elif p:
            html = re.sub(r'<li aria-current="page">[^<]*</li>', lambda m: '<li aria-current="page">%s</li>' % esc(title), html, count=1)
        out[base] = finish(html, d, p)
    return out


def build_hub():
    out = {}
    for name in HUB_PAGES:
        body, intro, depts = hub_page(name)
        lede = "%d departments, from %s to %s." % (len(depts), NAME[depts[0][0]], NAME[depts[-1][0]])
        base = "/Academic/%s/" % name
        out[base] = wrap(base, name, "%s at NIT Rourkela: %s" % (name, intro), lede, body, source=OFF + base, photo=hub_parts(name)["banner"] or hub_parts(name)["photo"],
                         crumb=None if "<li>Departments</li>" in base_page(base) else  # Science's old copy lacks Academic / Departments
                         '<li>Academic</li><li>Departments</li><li aria-current="page">%s</li>' % esc(name))
    return out


def write(pages):
    for base, html in pages.items():
        path = os.path.join(SITE, base.strip("/"), "index.html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf8", newline="\n") as f:
            f.write(html)
    have_list = _read(LIST).split()
    new = [b for b in pages if b not in have_list]
    if new:
        with open(LIST, "a", encoding="utf8", newline="\n") as f:
            f.write("".join(b + "\n" for b in new))


def main(args):
    depts = [a for a in args if a in NAME] or [c for c, _ in ALL]
    pages = {}
    for d in depts:
        pages.update(build_dept(d))
    if not args:
        pages.update(build_hub())
    write(pages)
    print("wrote %d pages" % len(pages))


if __name__ == "__main__":
    main(sys.argv[1:])
