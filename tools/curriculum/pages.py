"""HTML for the Curricula and Syllabi explorer: the hub, one page per programme, the forwarder for the old
?id= addresses and the shared syllabus page. Bento look, DBIM v3 / GIGW 3.0 rules (see the design spec)."""
import json
import math
import os
import re
from collections import OrderedDict

from parse import load_programmes
from shell import esc, wrap

HUB = "/Academic/CurriculaSyllabi/"
OFF = "https://www.nitrkl.ac.in"
LEVEL_GROUP = {"B.Tech.": "btech", "B.Tech. M.Tech Dual Degree": "dual-degree", "Integrated M.Sc.": "integrated-msc",
               "M.Tech.": "mtech", "Part-Time M.Tech.": "mtech-part-time", "M.Sc.": "msc"}
CHIPS = [("all", "All"), ("btech", "B.Tech"), ("dual-degree", "Dual degree"), ("integrated-msc", "Integrated M.Sc"),
         ("mtech", "M.Tech"), ("mtech-part-time", "Part-time M.Tech"), ("msc", "M.Sc"), ("other", "MBA, MA and more")]
IMG = "/assets/images/"
LEVEL_PHOTO = {"btech": "gallery3-hd.webp", "mtech": "gallery7-hd.webp", "msc": "gallery5-hd.webp", "integrated-msc": "gallery9-hd.webp",
               "mtech-part-time": "gallery8-hd.webp", "dual-degree": "gallery4-hd.webp", "other": "gallery2-hd.webp"}
# hub cards: (chip key, title, years, small photo)
LEVEL_CARDS = [("btech", "B.Tech.", "4 years", "gallery3.webp"), ("mtech", "M.Tech.", "2 years", "gallery7.webp"),
               ("msc", "M.Sc.", "2 years", "gallery5.webp"), ("integrated-msc", "Integrated M.Sc.", "5 years", "gallery9.webp"),
               ("mtech-part-time", "Part-time M.Tech.", "3 years", "gallery8.webp"), ("other", "MBA, MA and more", "2 to 5 years", "gallery2.webp")]
LEVEL_LABEL = {"B.Tech. M.Tech Dual Degree": "B.Tech. and M.Tech. dual degree", "Part-Time M.Tech.": "Part-time M.Tech."}


def fmt(x):
    """Credits as the official tables give them: 3, 1.5 (never 3.0)."""
    return ("%g" % x) if isinstance(x, float) else str(x)


def num(s):
    try:
        return float(s)
    except ValueError:
        return 0.0


def level_label(level):
    return LEVEL_LABEL.get(level, level)


def page_url(p):
    return "/Academic/Curriculum/%s/" % p["slug"]


def syl_url(pid, sid):
    return "/Academic/Syllabus/?id=%d&amp;sid=%d" % (pid, sid)


# ---------- parts ----------
def num_tile(n, label, kind):
    return '<div class="cx-num cx-num--%s"><span class="cx-num-n">%s</span><span class="cx-num-l">%s</span></div>' % (kind, esc(n), esc(label))


def ring(theory, lab):
    """Theory credits in the key colour, lab credits in #D75151, white gaps at the joins (3:1 against white)."""
    total = theory + lab
    c = 2 * math.pi * 15
    arcs = ""
    if total:
        gap = 2 if theory and lab else 0
        t = c * theory / total
        if theory:
            arcs += '<circle cx="18" cy="18" r="15" class="cx-ring-t" stroke-dasharray="%.1f %.1f" transform="rotate(-90 18 18)"/>' % (t - gap, c - t + gap)
        if lab:
            arcs += ('<circle cx="18" cy="18" r="15" class="cx-ring-l" stroke-dasharray="%.1f %.1f" stroke-dashoffset="%.1f" '
                     'transform="rotate(-90 18 18)"/>' % (c - t - gap, t + gap, -t))
    return ('<svg class="cx-ring" viewBox="0 0 36 36" width="48" height="48" aria-hidden="true" focusable="false">'
            '<circle cx="18" cy="18" r="15" class="cx-ring-bg"/>%s<text x="18" y="22" text-anchor="middle">%s</text></svg>'
            % (arcs, fmt(total)))


def course_table(pid, courses, caption, total_label=None):
    rows = []
    for c in courses:
        lab = ' <span class="cx-lab">Lab</span>' if c["lab"] else ""
        link = ('<a href="%s">View syllabus<span class="cx-sr"> of %s</span></a>' % (syl_url(pid, c["sid"]), esc(c["code"]))
                if c["sid"] else "")
        rows.append('<tr><td><code>%s</code></td><td>%s%s</td><td class="cx-n">%s</td><td class="cx-n">%s</td><td>%s</td></tr>'
                    % (esc(c["code"]), esc(c["name"]), lab, esc(c["ltp"]), esc(c["credits"]), link))
    foot = ""
    if total_label:
        foot = ('<tfoot><tr><th scope="row" colspan="3">%s</th><td class="cx-n">%s</td><td></td></tr></tfoot>'
                % (esc(total_label), fmt(sum(num(c["credits"]) for c in courses))))
    return ('<div class="cx-tw"><table class="cx-t"><caption>%s</caption><thead><tr><th scope="col">Code</th><th scope="col">Course</th>'
            '<th scope="col">L-T-P</th><th scope="col">Credits</th><th scope="col">Syllabus</th></tr></thead><tbody>%s</tbody>%s</table></div>'
            % (esc(caption), "".join(rows), foot))


def semesters_html(p):
    years = OrderedDict()
    for s in p["semesters"]:
        years.setdefault((s["n"] + 1) // 2, []).append(s)
    groups = []
    for y, sems in years.items():
        items = []
        for s in sems:
            th = sum(num(c["credits"]) for c in s["courses"] if not c["lab"])
            lb = sum(num(c["credits"]) for c in s["courses"] if c["lab"])
            nt = sum(not c["lab"] for c in s["courses"])
            nl = sum(c["lab"] for c in s["courses"])
            mix = "%d theory, %d lab%s" % (nt, nl, "" if nl == 1 else "s")
            items.append('<li><a class="cx-sem" href="#sem-%d" data-sem="%d">%s<span class="cx-sem-t"><b>Semester %d</b>'
                         '<span>%s credits · %s</span></span></a></li>' % (s["n"], s["n"], ring(th, lb), s["n"], fmt(th + lb), mix))
        groups.append('<div class="cx-yr-g"><h3 class="cx-yr">Year %d</h3><ul>%s</ul></div>' % (y, "".join(items)))
    tables = []
    for s in p["semesters"]:
        credits = fmt(sum(num(c["credits"]) for c in s["courses"]))
        tables.append('<section class="cx-semtab" id="sem-%d" aria-labelledby="sem-%d-h"><h3 class="cx-h3" id="sem-%d-h">Semester %d · %s credits</h3>%s</section>'
                      % (s["n"], s["n"], s["n"], s["n"], credits,
                         course_table(p["id"], s["courses"], "Semester %d courses" % s["n"], "Semester total (%d courses)" % len(s["courses"]))))
    return ('<section class="cx-sec" aria-labelledby="cxSemH"><h2 class="cx-h2" id="cxSemH">Semester by semester</h2>'
            '<p class="cx-key"><span class="cx-key-t">Theory credits</span><span class="cx-key-l">Laboratory credits</span></p>'
            '<nav class="cx-sems" aria-label="Semesters">%s</nav>'
            '<div class="cx-semctl"><p class="cx-showing" id="cxShowing" aria-live="polite"></p>'
            '<button class="cx-btn cx-btn--line" type="button" id="cxAll" aria-pressed="false" hidden>Show all</button></div>%s</section>'
            % ("".join(groups), "".join(tables)))


def lists_html(p):
    if not p["lists"]:
        return ""
    tiles = []
    for i, l in enumerate(p["lists"]):
        n = len(l["courses"])
        tiles.append('<details class="cx-tile cx-list"><summary><span class="cx-tile-t">%s</span><span class="cx-tile-c">%d course%s</span></summary>'
                     '<div class="cx-tile-b"><div class="cx-filter-row"><label for="cxF%d">Filter this list</label>'
                     '<input class="cx-filter" id="cxF%d" type="search" autocomplete="off"/><span class="cx-fcount" aria-live="polite"></span></div>%s</div></details>'
                     % (esc(l["title"]), n, "" if n == 1 else "s", i, i, course_table(p["id"], l["courses"], l["title"])))
    return '<section class="cx-sec" aria-labelledby="cxListH"><h2 class="cx-h2" id="cxListH">Course lists</h2>%s</section>' % "".join(tiles)


def outcomes_html(p):
    if not p["outcomes"]:
        return ""
    tiles = []
    for o in p["outcomes"]:
        rows = "".join('<tr><td class="cx-n">%s</td><td>%s</td></tr>' % (esc(a), b) for a, b in o["rows"])
        tiles.append('<details class="cx-tile"><summary><span class="cx-tile-t">%s</span><span class="cx-tile-c">%d</span></summary>'
                     '<div class="cx-tile-b"><div class="cx-tw"><table class="cx-t cx-t--text"><caption>%s</caption><thead><tr>'
                     '<th scope="col">No.</th><th scope="col">Statement</th></tr></thead><tbody>%s</tbody></table></div></div></details>'
                     % (esc(o["title"]), len(o["rows"]), esc(o["title"]), rows))
    return ('<section class="cx-sec" aria-labelledby="cxOutH"><h2 class="cx-h2" id="cxOutH">Outcomes and objectives</h2>%s</section>'
            % "".join(tiles))


def programme_html(p, programmes, site):
    sem_courses = [c for s in p["semesters"] for c in s["courses"]]
    list_courses = [c for l in p["lists"] for c in l["courses"]]
    if p["semesters"]:
        tiles = (num_tile(len(p["semesters"]), "Semesters", "k")
                 + num_tile(fmt(sum(num(c["credits"]) for c in sem_courses)), "Credits in the plan", "2")
                 + num_tile(len(sem_courses), "Courses", "w")
                 + num_tile(sum(c["lab"] for c in sem_courses), "Laboratories", "p"))
    else:
        tiles = (num_tile(len(p["lists"]), "Course lists", "k") + num_tile(len(list_courses), "Courses", "2")
                 + num_tile(sum(c["lab"] for c in list_courses), "Laboratories", "w") + num_tile(p["years"], "Years", "p"))
    dept_link = ""
    if p["dept_code"] and os.path.exists(os.path.join(site, p["dept_code"], "index.html")):
        dept_link = '<a class="cx-btn" href="/%s/">Department</a>' % p["dept_code"]
    band = ('<section class="cx-band" aria-label="Programme at a glance"><div class="cx-main">'
            '<p class="cx-eb">%s · %d years</p><h2 class="cx-name">%s</h2><p class="cx-sub">%s</p>'
            '<div class="cx-acts"><button class="cx-btn cx-btn--solid" type="button" data-cx-print hidden>Print plan</button>%s</div></div>%s</section>'
            % (esc(level_label(p["level"])), p["years"], esc(p["name"]), esc(p["dept"]), dept_link, tiles))
    note = ""
    if not p["semesters"]:
        note = ('<p class="cx-note">The official curriculum of this programme lists its courses by category. '
                'It has no semester-by-semester table.</p>')
    others = sorted((q for q in programmes if q["dept_code"] == p["dept_code"] and q["id"] != p["id"]), key=level_rank)
    more = ""
    if others:
        more = ('<section class="cx-sec" aria-labelledby="cxMoreH"><h2 class="cx-h2" id="cxMoreH">Other programmes in this department</h2>'
                '<ul class="cx-tiles">%s</ul></section>'
                % "".join('<li><a href="%s"><span class="cx-pl-l">%s · %d years</span><span class="cx-pl-n">%s</span></a></li>'
                          % (page_url(q), esc(level_label(q["level"])), q["years"], esc(q["name"])) for q in others))
    body = band + note + (semesters_html(p) if p["semesters"] else "") + lists_html(p) + outcomes_html(p) + more
    title = "%s, %s" % (p["name"], p["level"])
    crumb = '<li><a href="%s">Curricula and Syllabi</a></li><li aria-current="page">%s</li>' % (HUB, esc(title))
    return wrap(HUB, title,
                "Curriculum of %s (%s, %d years) at NIT Rourkela: courses, credits and syllabi%s." % (
                    p["name"], p["level"], p["years"], " semester by semester" if p["semesters"] else ""),
                "The official curriculum: courses, credits and the syllabus of every course.", body, crumb=crumb,
                source="%s/Academic/Curriculum/?id=%d" % (OFF, p["id"]),
                keywords="%s, %s, curriculum, syllabus, NIT Rourkela, %s" % (p["name"], p["level"], p["dept"]),
                photo=IMG + LEVEL_PHOTO[LEVEL_GROUP.get(p["level"], "other")])


LEVEL_ORDER = ["B.Tech.", "B.Tech. M.Tech Dual Degree", "Integrated M.Sc.", "B.Arch.", "M.Tech.", "Part-Time M.Tech.", "M.Sc.", "MA", "MURP", "MBA", "Executive MBA"]
SMALL = {"and", "of", "in", "for", "the"}


def initials(name):
    """Short form students type: Artificial Intelligence -> ai, Computer Science and Engineering -> cse."""
    ws = [w for w in re.findall(r"[A-Za-z]+", name) if w.lower() not in SMALL]
    return "".join(w[0] for w in ws).lower() if len(ws) > 1 else ""


def level_rank(p):
    return (LEVEL_ORDER.index(p["level"]) if p["level"] in LEVEL_ORDER else len(LEVEL_ORDER), p["name"])


def a_to_z(programmes):
    """Programmes by name, A to Z; the same name at several levels goes B.Tech. first."""
    return sorted(programmes, key=lambda p: (p["name"].lower(),) + level_rank(p))


def pl_item(p):
    group = LEVEL_GROUP.get(p["level"], "other")
    q = " ".join([p["name"], p["level"], level_label(p["level"]), p["dept"], p["dept_code"], initials(p["name"])]).lower()
    return ('<li class="cx-pl" data-level="%s" data-dept="%s" data-q="%s"><a href="%s"><span class="cx-pl-l">%s · %d years</span>'
            '<span class="cx-pl-n">%s</span>%s</a></li>'
            % (group, esc(p["dept_code"]), esc(q), page_url(p), esc(level_label(p["level"])), p["years"], esc(p["name"]),
               "" if p["dept"] == p["name"] else '<span class="cx-pl-d">%s</span>' % esc(p["dept"])))


def hub_html(programmes, n_courses):
    depts = OrderedDict()
    for p in sorted(programmes, key=lambda p: (p["dept"].lower(),) + level_rank(p)):
        depts.setdefault((p["dept_code"], p["dept"]), []).append(p)
    count = lambda lv: sum(p["level"] == lv for p in programmes)
    band = ('<section class="cx-band cx-band--hub" aria-label="Find a programme or course"><div class="cx-main">'
            '<p class="cx-eb">%d programmes · %d departments</p><h2 class="cx-name">Find your programme</h2>'
            '<form class="cx-search" role="search" action="%s" method="get"><label for="cxQ">Search programmes and courses</label>'
            '<div class="cx-search-row"><input id="cxQ" name="q" type="search" autocomplete="off" '
            'placeholder="Programme, course or code"/><button class="cx-btn cx-btn--solid" type="submit">Search</button></div>'
            '</form></div>%s%s%s%s</section>'
            % (len(programmes), len(depts), HUB,
               '<a class="cx-num cx-num--k" href="?level=btech#cxList"><span class="cx-num-n">%d</span><span class="cx-num-l">B.Tech programmes</span></a>' % count("B.Tech."),
               '<a class="cx-num cx-num--2" href="?level=mtech#cxList"><span class="cx-num-n">%d</span><span class="cx-num-l">M.Tech programmes</span></a>' % count("M.Tech."),
               '<a class="cx-num cx-num--w" href="#depts"><span class="cx-num-n">%d</span><span class="cx-num-l">Departments</span></a>' % len(depts),
               '<a class="cx-num cx-num--p" href="#cxQ"><span class="cx-num-n">%s</span><span class="cx-num-l">Course syllabi</span></a>' % format(n_courses, ",")))
    chips = ('<div class="cx-chips" role="group" aria-label="Programme level">%s</div>'
             % "".join('<button class="cx-chip" type="button" data-level="%s" aria-pressed="%s">%s</button>'
                       % (k, "true" if k == "all" else "false", esc(v)) for k, v in CHIPS))
    groups = [LEVEL_GROUP.get(p["level"], "other") for p in programmes]
    lv = ('<section class="cx-sec" aria-labelledby="cxLvH"><h2 class="cx-h2" id="cxLvH">Choose your level</h2><ul class="cx-lvs">%s</ul></section>'
          % "".join('<li><a class="cx-lv" href="?level=%s#cxProgH" data-level="%s"><span class="cx-lv-img" style="background-image:url(\'%s%s\')"></span>'
                    '<span class="cx-lv-t"><b>%s</b><span>%d programmes</span><span class="cx-lv-more">%s · Explore</span></span></a></li>'
                    % (k, k, IMG, img, esc(t), groups.count(k), esc(y)) for k, t, y, img in LEVEL_CARDS))
    plist = ('<section class="cx-sec" aria-labelledby="cxProgH"><h2 class="cx-h2" id="cxProgH">Programmes</h2>%s'
             '<p class="cx-count" id="cxCount" aria-live="polite">Showing all %d programmes</p>'
             '<ul class="cx-plist" id="cxList">%s</ul><div class="cx-none" id="cxNone" hidden></div></section>'
             % (chips, len(programmes), "".join(pl_item(p) for p in a_to_z(programmes))))
    courses = ('<section class="cx-sec" id="cxCourses" aria-labelledby="cxCoursesH" hidden><h2 class="cx-h2" id="cxCoursesH">Courses</h2>'
               '<p class="cx-count" id="cxCN" aria-live="polite"></p><div class="cx-tw"><table class="cx-t cx-t--hub"><caption>Matching courses</caption>'
               '<thead><tr><th scope="col">Code</th><th scope="col">Course</th><th scope="col">L-T-P</th><th scope="col">Credits</th>'
               '<th scope="col">Taught in</th><th scope="col">Syllabus</th></tr></thead><tbody id="cxCT"></tbody></table></div></section>')
    dtiles = "".join('<details class="cx-tile cx-dept" id="dept-%s"><summary><span class="cx-dc">%s</span><span class="cx-tile-t">%s</span>'
                     '<span class="cx-tile-c">%d programme%s</span></summary><div class="cx-tile-b"><ul class="cx-tiles">%s</ul></div></details>'
                     % (esc(code), esc(code), esc(name), len(ps), "" if len(ps) == 1 else "s",
                        "".join('<li><a href="%s"><span class="cx-pl-l">%s · %d years</span><span class="cx-pl-n">%s</span></a></li>'
                                % (page_url(p), esc(level_label(p["level"])), p["years"], esc(p["name"])) for p in ps))
                     for (code, name), ps in depts.items())
    deps = '<section class="cx-sec" id="depts" aria-labelledby="cxDeptH"><h2 class="cx-h2" id="cxDeptH">Find your department</h2><div class="cx-depts">%s</div></section>' % dtiles
    return wrap(HUB, "Curricula and Syllabi",
                "Curricula and syllabi of all %d programmes at NIT Rourkela: find a programme or look up any course by code or name." % len(programmes),
                "Every programme, semester by semester, with the syllabus of every course.", band + deps + lv + plist + courses,
                keywords="curriculum, syllabus, B.Tech, M.Tech, M.Sc, course, NIT Rourkela", photo=IMG + "campus.jpeg")


def forwarder_html(programmes):
    m = ",".join('"%d":"%s"' % (p["id"], p["slug"]) for p in programmes)
    items = "".join('<li><a href="%s"><span class="cx-pl-l">%s · %d years</span><span class="cx-pl-n">%s</span></a></li>'
                    % (page_url(p), esc(level_label(p["level"])), p["years"], esc(p["name"])) for p in a_to_z(programmes))
    body = ('<script>(function(){var m={%s};var id=new URLSearchParams(location.search.replace(/amp;/g,"")).get("id");'
            'if(id&&m[id])location.replace("/Academic/Curriculum/"+m[id]+"/");})();</script>'
            '<section class="cx-sec" aria-labelledby="cxAllH"><h2 class="cx-h2" id="cxAllH">All programmes</h2>'
            '<p>Choose a programme to see its curriculum. To search, use <a href="%s">Curricula and Syllabi</a>.</p>'
            '<ul class="cx-tiles">%s</ul></section>' % (m, HUB, items))
    crumb = '<li><a href="%s">Curricula and Syllabi</a></li><li aria-current="page">Programme curricula</li>' % HUB
    return wrap("/Academic/Curriculum/", "Programme curricula", "Curricula of all %d programmes at NIT Rourkela, from B.Tech. and M.Tech. to M.Sc., MBA and MA, with the syllabus of every course." % len(programmes),
                "Every programme's curriculum, with the syllabus of every course.", body, crumb=crumb, photo=IMG + "campus.jpeg")


def syllabus_html():
    body = ('<div class="cx-syl" id="cxSyl" aria-live="polite"><h2 class="cx-h2">Course syllabus</h2></div>'
            '<noscript><div class="cx-empty"><p>This page needs JavaScript to show a syllabus.</p>'
            '<p><a class="cx-btn cx-btn--solid" href="%s">Browse all programmes</a></p></div></noscript>'
            '<template id="cxSylMissing"><div class="cx-empty"><p>This syllabus could not be found.</p>'
            '<p><a class="cx-btn cx-btn--solid" href="%s">Browse all programmes</a></p></div></template>' % (HUB, HUB))
    crumb = '<li><a href="%s">Curricula and Syllabi</a></li><li aria-current="page">Syllabus</li>' % HUB
    return wrap("/Academic/Syllabus/", "Syllabus", "Course syllabus at NIT Rourkela: modules and hours, course objectives and outcomes, and essential and supplementary reading.",
                "Modules, hours, outcomes and reading for the course.", body, crumb=crumb, photo=IMG + "academicbg.webp")


def all_pages(site):
    """{site-relative folder: html} for the 92 pages."""
    programmes = load_programmes(site)
    with open(os.path.join(site, "_q", "curriculum", "courses.json"), encoding="utf8") as f:
        n_courses = len(json.load(f)["c"])
    out = {HUB: hub_html(programmes, n_courses), "/Academic/Curriculum/": forwarder_html(programmes),
           "/Academic/Syllabus/": syllabus_html()}
    for p in programmes:
        out[page_url(p)] = programme_html(p, programmes, site)
    return out


def write_pages(site):
    pages = all_pages(site)
    for rel, html in pages.items():
        d = os.path.join(site, rel.strip("/"))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf8", newline="\n") as f:
            f.write(html)
    return pages
