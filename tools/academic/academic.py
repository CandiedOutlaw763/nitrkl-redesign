"""Builds the remaining Academic menu pages from the official content saved in tools/academic/official/, in the look
shared with Curricula and Syllabi, Admission and Academic Programmes:
  Academic Regulations, Academic Calendar, Academic Time Table, Holidays, Certificate Courses,
  Scholarships and Financial Assistance, Academic Office and Academic Forms.
Keeps the official order and wording. Calendars and time tables become one table by session, holidays get the next
holiday marked, scholarships and forms can be searched, and the right-hand Related Links become link tiles.
Run from the repo root: python tools/academic/academic.py"""
import html as H
import os
import re
import sys
from datetime import datetime
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "curriculum"))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")
LIST = os.path.join(ROOT, "tools", "redesigned.txt")

from shell import esc, wrap  # noqa: E402

OFF = "https://www.nitrkl.ac.in"
IMG = "/assets/images/"
ACADEMIC = [("/Academic/AcademicRegulations/", "Academic Regulations"), ("/Academic/AcademicCalendar/", "Academic Calendar"),
            ("/Academic/AcademicTimeTable/", "Academic Time Table"), ("/Academic/Holidays/", "Holidays"),
            ("/Academic/CurriculaSyllabi/", "Curricula and Syllabi"), ("/Student/Forms/", "Academic Forms"),
            ("/Academic/AcademicOffice/", "Academic Office")]
STUDENTS = [("/Student/WhyNITR/", "Why NIT Rourkela"), ("/Student/InternationalStudents/", "International Students"),
            ("/Student/Scholarships_Financial_Assistance/", "Scholarships and Financial Assistance"),
            ("/Student/ABC/", "UGC NAD / ABC Bureau"), ("/Student/How2Apply/", "How to Apply"),
            ("/Academic/Admission/", "Admission Process"), ("/Student/Advertisements/", "Advertisement and Notices"),
            ("/Student/FAQs/", "FAQs")]
URL = re.compile(r"https?://[^\s\"<>‘’“”�]+")


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    cut = s.find("<div class=\"item-right\"")
    return s[:cut] if cut >= 0 else s


def words(s):
    s = re.sub(r"<script.*?</script>", " ", s, flags=re.S)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def absu(h):
    h = h.strip()
    return OFF + h if h.startswith("/") else h


def pdf_link(href, label, hidden):
    return ('<a class="cx-pdf" href="%s">%s<span class="cx-vh"> %s</span> <abbr title="Portable Document Format">PDF</abbr></a>'
            % (esc(absu(href)), esc(label), esc(hidden)))


def links_with_text(s):
    """Each PDF link of the official column with the text that follows it, up to the next link."""
    parts = re.split(r'<a [^>]*href="(/docs/[^"]+\.pdf)"[^>]*>', s)
    return [(parts[i], words(parts[i + 1])) for i in range(1, len(parts), 2)]


def related(items, rel):
    lis = "".join('<li><a class="cx-rl-a" href="%s"%s><span class="cx-rl-t">%s</span><span class="cx-rl-m">%s</span></a></li>'
                  % (h, ' aria-current="page"' if h == rel else "", esc(t), "You are here" if h == rel else "Open")
                  for h, t in items)
    return ('<section class="cx-sec cx-rls" aria-labelledby="cxRelH"><h2 class="cx-h2" id="cxRelH">Related Links</h2>'
            '<ul class="cx-rl">%s</ul></section>' % lis)


def finder(target, count_id, none_id, label, hint, noun, total):
    return ('<div class="cx-find"><label for="cxFind">%s</label>'
            '<input id="cxFind" type="search" autocomplete="off" placeholder="%s" data-cx-find="%s" data-cx-count="#%s" '
            'data-cx-none="#%s" data-cx-noun="%s"/>'
            '<p class="cx-showing" id="%s" aria-live="polite">%d %s</p></div>'
            % (esc(label), esc(hint), target, count_id, none_id, esc(noun), count_id, total, esc(noun.split("|")[1])))


# ---------- Academic Regulations ----------
def regulations():
    docs = links_with_text(official("AcademicRegulations"))
    lis = "".join('<li><a class="cx-doc" href="%s"><span class="cx-doc-i" aria-hidden="true">PDF</span>'
                  '<span class="cx-doc-t">%s</span><span class="cx-doc-m">Open the regulations<span class="cx-vh"> (PDF)</span></span></a></li>'
                  % (esc(absu(h)), esc(t)) for h, t in docs)
    return '<section class="cx-sec"><ul class="cx-docs">%s</ul></section>' % lis


# ---------- Academic Calendar and Time Table: one table by session ----------
def by_session(name):
    rows, cols = {}, []
    for h, t in links_with_text(official(name)):
        year, col = t.split(" ", 1)
        if col not in cols:
            cols.append(col)
        rows.setdefault(year, {})[col] = h
    return rows, cols


def session_table(rows, cols, caption, what):
    head = "".join('<th scope="col">%s</th>' % esc(c) for c in cols)
    body = []
    for year, cells in rows.items():
        tds = []
        for c in cols:
            if c in cells:
                tds.append('<td data-label="%s">%s</td>' % (esc(c), pdf_link(cells[c], "View", "%s %s, %s" % (what, year, c))))
            else:
                tds.append('<td data-label="%s"><span class="cx-na">Not published</span></td>' % esc(c))
        body.append('<tr><th scope="row">%s</th>%s</tr>' % (esc(year), "".join(tds)))
    return ('<div class="cx-tw"><table class="cx-t cx-t--text cx-t--cal"><caption>%s</caption><thead><tr><th scope="col">Session</th>%s'
            '</tr></thead><tbody>%s</tbody></table></div>' % (esc(caption), head, "".join(body)))


def now_tiles(year, cells, cols, what):
    lis = "".join('<li><a class="cx-now-a" href="%s"><span class="cx-now-k">%s</span><b>%s</b>'
                  '<span class="cx-now-m">%s<span class="cx-vh">, %s</span> &middot; PDF</span></a></li>'
                  % (esc(absu(cells[c])), esc(year), esc(c), esc(what), esc(year)) for c in cols if c in cells)
    return '<ul class="cx-now">%s</ul>' % lis


def calendar():
    rows, cols = by_session("AcademicCalendar")
    year = next(iter(rows))
    return ('<section class="cx-sec" aria-labelledby="cs1"><h2 class="cx-h2" id="cs1">Current session: %s</h2>%s</section>'
            '<section class="cx-sec" aria-labelledby="cs2"><h2 class="cx-h2" id="cs2">All sessions</h2>%s</section>'
            % (esc(year), now_tiles(year, rows[year], cols, "Academic calendar"),
               session_table(rows, cols, "Academic calendars by session and programme", "Academic calendar")))


def timetable():
    rows, cols = by_session("AcademicTimeTable")
    cols = [c for c in ("Autumn", "Spring") if c in cols] + [c for c in cols if c not in ("Autumn", "Spring")]
    year = next(iter(rows))
    return ('<section class="cx-sec" aria-labelledby="cs1"><h2 class="cx-h2" id="cs1">Current session: %s</h2>%s</section>'
            '<section class="cx-sec" aria-labelledby="cs2"><h2 class="cx-h2" id="cs2">All sessions</h2>%s</section>'
            % (esc(year), now_tiles(year, rows[year], cols, "Time table"),
               session_table(rows, cols, "Time tables by session and semester", "Time table")))


# ---------- Holidays ----------
def holidays():
    s = official("Holidays")
    title = words(re.search(r"<h\d[^>]*>(.*?)</h\d>", s, flags=re.S).group(1))
    out = []
    for r in re.findall(r"<tr>(.*?)</tr>", s, flags=re.S)[1:]:
        n, ev, date, day, num = [words(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
        ends = [datetime.strptime(d.strip(), "%b %d, %Y").strftime("%Y-%m-%d") for d in date.split(" to ")]
        iso = ends[0] + ('" data-end="%s' % ends[-1] if len(ends) > 1 else "")
        out.append('<tr data-date="%s"><td class="cx-n">%s</td><td>%s</td><td class="cx-nw">%s</td><td>%s</td><td class="cx-n">%s</td></tr>'
                   % (iso, esc(n), esc(ev), esc(date), esc(day), esc(num)))
    return ('<section class="cx-sec" aria-labelledby="hh"><h2 class="cx-h2" id="hh">%s</h2>'
            '<p class="cx-next" id="cxNext" hidden></p>'
            '<div class="cx-tw"><table class="cx-t cx-t--text cx-t--hol"><caption class="cx-vh">%s</caption><thead><tr>'
            '<th scope="col">#</th><th scope="col">Event</th><th scope="col">Date</th><th scope="col">Day</th>'
            '<th scope="col">No. of Days</th></tr></thead><tbody>%s</tbody></table></div></section>'
            % (esc(title), esc(title), "".join(out)))


# ---------- Certificate Courses (the official page has no content) ----------
def certificate():
    assert not words(official("Certificate-Courses")), "the official page has content now: build it"
    return ('<section class="cx-sec" aria-labelledby="cc1"><div class="cx-empty"><h2 class="cx-h2" id="cc1">'
            'No certificate courses are listed right now</h2>'
            '<p>The official Certificate Courses page has no courses on it at the moment. Short-term courses, workshops '
            'and continuing education programmes run by the departments are listed under Continuing Education.</p>'
            '<p><a class="cx-btn cx-btn--solid" href="/Research/ContinuingEducation/">See Continuing Education</a></p>'
            '</div></section>')


# ---------- Scholarships ----------
class Clean(HTMLParser):
    """Keeps lists, line breaks, emphasis and links of an official cell; drops everything else."""
    KEEP = {"ul", "ol", "li", "br", "b", "strong", "i", "em", "p"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.in_a = [], False

    def handle_starttag(self, tag, attrs):
        if tag in self.KEEP:
            self.out.append("<%s>" % ("b" if tag == "strong" else "i" if tag == "em" else tag))
        elif tag == "a":
            self.in_a = True

    def handle_endtag(self, tag):
        if tag in self.KEEP and tag != "br":
            self.out.append("</%s>" % ("b" if tag == "strong" else "i" if tag == "em" else tag))
        elif tag == "a":
            self.in_a = False

    def handle_data(self, d):
        self.out.append(linkify(esc(d)))


def linkify(escaped):
    return URL.sub(lambda m: '<a href="%s" rel="noopener">%s</a>' % (m.group(0).rstrip(".,"), m.group(0)), escaped)


def clean(cell):
    cell = re.sub(r'<a [^>]*href=["”“�]?\s*(https?://[^"\s”“�>]+)[^>]*>.*?</a>',
                  lambda m: " %s " % m.group(1), cell, flags=re.S)
    p = Clean()
    p.feed(cell)
    p.close()
    return re.sub(r"\s+", " ", "".join(p.out)).strip()


def detail_links(cell):
    seen = []
    for u in URL.findall(cell):
        u = u.rstrip(".,")
        if u not in seen:
            seen.append(u)
    return '<ul class="cx-ext">%s</ul>' % "".join('<li><a href="%s" rel="noopener">%s</a></li>' % (esc(u), esc(u)) for u in seen)


def scholarships():
    s = official("Scholarships_Financial_Assistance")
    intro = words(re.search(r"<p>(.*?)</p>", s, flags=re.S).group(1))
    items = re.findall(r'<button class="accordion-button[^"]*"[^>]*>(.*?)</button>.*?<div class="accordion-body">(.*?)</table>',
                       s, flags=re.S)
    tiles = []
    for name, b in items:
        name = words(name)
        cells = re.findall(r"<td>(.*?)</td>", b, flags=re.S)
        parts = []
        for i in range(0, len(cells) - 1, 2):
            label = words(cells[i])
            parts.append("<dt>%s</dt><dd>%s</dd>" % (esc(label), detail_links(cells[i + 1]) if label == "Detail Links"
                                                       else clean(cells[i + 1])))
        q = (name + " " + words(b)).lower()
        tiles.append('<details class="cx-tile cx-sch" data-q="%s"><summary><span class="cx-tile-t">%s</span></summary>'
                     '<div class="cx-tile-b"><dl class="cx-dl">%s</dl></div></details>' % (esc(q), esc(name), "".join(parts)))
    alum_p = words(re.search(r'<p style="margin-top:30px;">(.*?)</p>', s, flags=re.S).group(1))
    alum = [words(t) for t in re.findall(r"<td>(.*?)</td>", s[s.index("Name of the Scholarship/Financial Assistance"):], flags=re.S)]
    note = words(re.search(r'<b class="text-danger">(.*?)</b>', s, flags=re.S).group(1))
    lead, path = note.split("NITRis →", 1)
    path = ["NITRis"] + [p.strip().rstrip(".") for p in path.split("→")]
    rows = "".join('<tr><td class="cx-n">%d</td><td>%s</td></tr>' % (i, esc(t)) for i, t in enumerate(alum, 1))
    return ('<div class="cx-sec cx-txt cx-intro"><p>%s</p></div>'
            '<section class="cx-sec" aria-labelledby="sc1"><h2 class="cx-h2" id="sc1">Scholarship schemes</h2>%s'
            '<div class="cx-schs" id="cxSchs">%s</div>'
            '<p class="cx-none" id="cxNone" hidden>No scholarship matches those words. Try a shorter or different word.</p></section>'
            '<section class="cx-sec cx-txt" aria-labelledby="sc2"><h2 class="cx-h2" id="sc2">Alumni scholarships</h2><p>%s</p>'
            '<div class="cx-tw"><table class="cx-t cx-t--text cx-t--alum"><caption class="cx-vh">Alumni scholarships</caption>'
            '<thead><tr><th scope="col">#</th><th scope="col">Name of the Scholarship/Financial Assistance</th></tr></thead>'
            '<tbody>%s</tbody></table></div>'
            '<div class="cx-note cx-note--rule"><p>%s</p><ol class="cx-path">%s</ol></div></section>'
            % (esc(intro), finder("#cxSchs > details", "cxFound", "cxNone", "Find a scholarship",
                                  "Name, state, category or benefit", "scholarship|scholarships", len(tiles)),
               "".join(tiles), esc(alum_p), rows, esc(lead.strip()),
               "".join("<li>%s</li>" % esc(p) for p in path)))


# ---------- Academic Office ----------
def tracked():
    out = set()
    for d, _, fs in os.walk(os.path.join(SITE, "media", "docs")):
        for f in fs:
            out.add(os.path.relpath(os.path.join(d, f), SITE).replace(os.sep, "/"))
    return out


TITLES = {"mr", "mrs", "ms", "miss", "dr", "prof", "er", "shri", "smt", "sri"}


def initials(name):
    """First and last name initials; titles such as Mr., Dr. or Prof. are not part of the name."""
    w = [x for x in name.split() if x[0].isalpha() and x.rstrip(".").lower() not in TITLES]
    if not w:
        return ""
    return (w[0][0] + (w[-1][0] if len(w) > 1 else "")).upper()


def office():
    s = official("AcademicOffice")
    have = tracked()
    secs, cur = [], None
    for m in re.finditer(r'<h2 class="heading">(.*?)</h2>|<div class="testi-item(.*?)</div>\s*</div>\s*</div>\s*</div>', s, flags=re.S):
        if m.group(1) is not None:
            cur = (words(m.group(1)), [])
            secs.append(cur)
            continue
        c = m.group(2)
        src = re.search(r'<img src="([^"]+)"', c).group(1)
        name = words(re.search(r'<span class="name">(.*?)</span>', c).group(1))
        desig = [words(x) for x in re.findall(r'<span class="designation">(.*?)</span>', c)]
        phone = re.search(r'fa-phone"></i>\s*([0-9-]+)', c)
        mail = re.search(r'fa-envelope"></i>\s*([^<\s]+)', c)
        local = "media" + src + ".webp"
        pic = ('<img class="cx-pp-p" src="/%s" alt="" width="88" height="88" loading="lazy"/>' % local
               if "blank" not in src and local in have else
               '<span class="cx-pp-p cx-pp-i" aria-hidden="true">%s</span>' % initials(name))
        lines = "".join('<span class="cx-pp-d">%s</span>' % esc(d) for d in desig)
        if phone:
            p = phone.group(1)
            lines += '<a class="cx-pp-l" href="tel:+91%s"><span class="cx-vh">Phone </span>%s</a>' % (p.lstrip("0").replace("-", ""), esc(p))
        if mail:
            lines += '<a class="cx-pp-l" href="mailto:%s"><span class="cx-vh">Email </span>%s</a>' % (esc(mail.group(1)), esc(mail.group(1)))
        cur[1].append('<li class="cx-pp">%s<div class="cx-pp-b"><b class="cx-pp-n">%s</b>%s</div></li>' % (pic, esc(name), lines))
    out = []
    for i, (title, people) in enumerate(secs, 1):
        lead = " cx-people--lead" if i == 1 else ""
        out.append('<section class="cx-sec" aria-labelledby="og%d"><h2 class="cx-h2" id="og%d">%s</h2>'
                   '<ul class="cx-people%s">%s</ul></section>' % (i, i, esc(title), lead, "".join(people)))
    return "".join(out)


# ---------- Academic Forms ----------
def forms():
    s = official("Forms")
    codes = [words(c) for c in re.findall(r'<span class="sub-text">(.*?)</span>', s, flags=re.S)]
    titles = [words(t) for t in re.findall(r'<h4 class="smalltitle"[^>]*>(.*?)</h4>', s, flags=re.S)]
    hrefs = re.findall(r'href="(/docs/[^"]+\.pdf)"', s)
    assert len(codes) == len(titles) == len(hrefs), (len(codes), len(titles), len(hrefs))
    rows = []
    for c, t, h in zip(codes, titles, hrefs):
        code = '<code>%s</code>' % esc(c) if c.strip("-") else '<span class="cx-na">Not numbered</span>'
        rows.append('<tr data-q="%s"><td data-label="Form No.">%s</td><td data-label="Form">%s</td>'
                    '<td data-label="Download">%s</td></tr>'
                    % (esc((c + " " + t).lower()), code, esc(t), pdf_link(h, "Download", t)))
    return ('<section class="cx-sec" aria-labelledby="fm1"><h2 class="cx-h2" id="fm1">Forms</h2>%s'
            '<div class="cx-tw"><table class="cx-t cx-t--text cx-t--forms" id="cxForms"><caption class="cx-vh">Academic forms</caption>'
            '<thead><tr><th scope="col">Form No.</th><th scope="col">Form</th><th scope="col">Download</th></tr></thead>'
            '<tbody>%s</tbody></table></div>'
            '<p class="cx-none" id="cxNone" hidden>No form matches those words. Try a form number such as AC/110, or a shorter word.</p></section>'
            % (finder("#cxForms tbody tr", "cxFound", "cxNone", "Find a form", "Form name or number",
                      "form|forms", len(rows)), "".join(rows)))


PAGES = [
    # path, title, description, lede, header photo, body, related links
    ("/Academic/AcademicRegulations/", "Academic Regulations",
     "Academic regulations of NIT Rourkela for B.Tech., B.Arch., Int.M.Sc., Dual Degree, M.Tech., Ph.D. and Executive Ph.D., "
     "and the student activity rules, hall constitution and disciplinary manual.",
     "The rules for each programme, and for student activities, halls of residence and discipline.",
     "gallery1-hd.webp", regulations, ACADEMIC),
    ("/Academic/AcademicCalendar/", "Academic Calendar",
     "Academic calendars of NIT Rourkela for every session since 2022-23, for undergraduate, postgraduate and research programmes.",
     "Session dates for undergraduate, postgraduate and research programmes, from 2022-23 to now.",
     "gallery4-hd.webp", calendar, ACADEMIC),
    ("/Academic/AcademicTimeTable/", "Academic Time Table",
     "Class time tables of NIT Rourkela for the Autumn and Spring semesters of every session since 2014-15.",
     "Class time tables for the Autumn and Spring semesters, from 2014-15 to now.",
     "academicbg.webp", timetable, ACADEMIC),
    ("/Academic/Holidays/", "Holidays",
     "The list of Institute holidays at NIT Rourkela, with dates and days.",
     "Institute holidays with their dates and days, and the next one marked.",
     "gallery5-hd.webp", holidays, ACADEMIC),
    ("/Academic/Certificate-Courses/", "Certificate Courses",
     "Certificate courses at NIT Rourkela.",
     "Short certificate courses offered by the Institute.",
     "gallery6-hd.webp", certificate, ACADEMIC),
    ("/Student/Scholarships_Financial_Assistance/", "Scholarships and Financial Assistance",
     "Scholarships and financial assistance for NIT Rourkela students: government, state, corporate and alumni scholarships "
     "with eligibility, benefits and where to apply.",
     "Government, state, corporate and alumni scholarships, with who can apply, what each gives and where to apply.",
     "gallery9-hd.webp", scholarships, STUDENTS),
    ("/Academic/AcademicOffice/", "Academic Office",
     "Contacts of the Academic Office of NIT Rourkela: the Dean, Associate Deans, Assistant Registrars and office staff.",
     "Who to contact in the Academic Office, with phone numbers and email.",
     "gallery8-hd.webp", office, ACADEMIC),
    ("/Student/Forms/", "Academic Forms",
     "Academic forms of NIT Rourkela for students and researchers: thesis, transcripts, leave, ID card, travel and more, as PDFs.",
     "Forms for thesis, transcripts, leave, ID card, travel and other academic requests.",
     "gallery2-hd.webp", forms, ACADEMIC),
]


def all_pages():
    pages = {}
    for rel, title, desc, lede, photo, build, rl in PAGES:
        body = build() + related(rl, rel)
        pages[rel] = wrap(rel, title, desc, lede, body, source=OFF + rel, photo=IMG + photo,
                          keywords="NIT Rourkela, %s, academic, students" % title)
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
