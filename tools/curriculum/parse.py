"""Reads the saved official curriculum data (nitrkl/_q/academic-curriculum, nitrkl/_q/syllabus and the
Curricula and Syllabi hub) into plain Python dicts. Official text is kept as given: only markup is removed."""
import glob
import html
import json
import os
import re

LEVEL_KEYS = {
    "B.Tech.": "btech", "M.Tech.": "mtech", "Part-Time M.Tech.": "mtech-part-time", "M.Sc.": "msc",
    "B.Tech. M.Tech Dual Degree": "dual-degree", "Integrated M.Sc.": "integrated-msc", "B.Arch.": "barch",
    "MA": "ma", "MURP": "murp", "MBA": "mba", "Executive MBA": "executive-mba",
}
LISTS = ("List of Elective Courses", "List of Minor Degree Courses", "List of Elective Courses Offered by Other Departments")
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12}


def read_json(path):
    with open(path, encoding="utf8") as f:
        return json.load(f)


def read_text(path):
    with open(path, encoding="utf8") as f:
        return f.read()


def text(fragment, keep_breaks=False):
    """Markup to plain text. <br> and paragraph ends become newlines when keep_breaks is set."""
    s = fragment
    if keep_breaks:
        s = re.sub(r"<br\s*/?>|</p>", "\n", s, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]+>", " " if not keep_breaks else "", s))
    if keep_breaks:
        lines = [re.sub(r"[ \t\r\f\v ]+", " ", l).strip() for l in s.split("\n")]
        return "\n".join(l for l in lines if l)
    return re.sub(r"\s+", " ", s).strip()


def rich(fragment):
    """Outcome text: keep <b> only, everything else as text, escaped."""
    parts = re.split(r"(</?b>)", re.sub(r"<(/?)b\b[^>]*>", r"<\1b>", fragment, flags=re.I))
    out = []
    for p in parts:
        if p in ("<b>", "</b>"):
            out.append(p)
        else:
            out.append(html.escape(text(p), quote=False) if text(p) else (" " if p.strip() == "" and p else ""))
    return re.sub(r"\s+", " ", "".join(out)).strip()


def slugify(name, level):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") + "-" + LEVEL_KEYS[level]


def _cells(tr):
    return re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S | re.I)


def _course(tr):
    cells = _cells(tr)
    if len(cells) < 4:
        return None
    code = text(cells[0])
    if not re.fullmatch(r"[A-Z]{2}\s?\d{4}[A-Z]?", code):
        return None
    m = re.search(r"sid=(\d+)", tr)
    ltp = text(cells[2]).replace(" ", "")
    l_, _, p_ = (ltp.split("-") + ["", "", ""])[:3]
    return {"code": code, "name": text(cells[1]), "ltp": ltp, "credits": text(cells[3]),
            "sid": int(m.group(1)) if m else None, "lab": l_ == "0" and p_ not in ("", "0")}


def departments(site):
    """{programme id: (code, name)} from the hub's department groups."""
    hub = read_text(os.path.join(site, "Academic", "CurriculaSyllabi", "index.html"))
    groups = r"<summary>([A-Z]{2}) : ([^<]+)</summary>(.*?)</details>"
    if not re.search(groups, hub):  # the hub is already our rebuilt page: use the official groups from the base commit
        import subprocess
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        hub = subprocess.run(["git", "-C", root, "show", "da7550bb:nitrkl/Academic/CurriculaSyllabi/index.html"],
                             capture_output=True, check=True).stdout.decode("utf8")
    out = {}
    for code, name, body in re.findall(groups, hub, flags=re.S):
        for pid in re.findall(r"/Academic/Curriculum/\?id=(\d+)", body):
            out[int(pid)] = (code, html.unescape(name).strip())
    return out


def load_programmes(site):
    q = os.path.join(site, "_q")
    manifest = read_json(os.path.join(q, "academic-curriculum.json"))
    depts = departments(site)
    out = []
    for key, fname in manifest.items():
        pid = int(re.search(r"\d+", key).group())
        b = read_json(os.path.join(q, "academic-curriculum", fname))["b"]
        title = text(re.search(r"<h2[^>]*>(.*?)</h2>", b, flags=re.S).group(1))
        m = re.fullmatch(r"(.*?) \((.*?) - (\d+)yrs\)", title)
        name, level, years = m.group(1).strip(), m.group(2).strip(), int(m.group(3))
        p = {"id": pid, "file": fname, "name": name, "level": level, "years": years,
             "dept_code": depts.get(pid, ("", ""))[0], "dept": depts.get(pid, ("", ""))[1],
             "slug": slugify(name, level), "semesters": [], "lists": [], "outcomes": []}
        for summ, body in re.findall(r'<details class="cp-acc"><summary>(.*?)</summary>(.*?)</details>', b, flags=re.S):
            summ = text(summ)
            trs = re.findall(r"<tr>(.*?)</tr>", body, flags=re.S)
            sem = re.fullmatch(r"(\d+)\w\w Semester", summ)
            if sem:
                p["semesters"].append({"n": int(sem.group(1)), "courses": [c for c in map(_course, trs) if c]})
            elif summ in LISTS:
                p["lists"].append({"title": summ, "courses": [c for c in map(_course, trs) if c]})
            else:
                rows = []
                for tr in trs:
                    cells = _cells(tr)
                    if len(cells) >= 2:
                        rows.append([text(cells[0]), rich(cells[1])])
                    elif len(cells) == 1 and text(cells[0]):
                        rows.append(["", rich(cells[0])])
                p["outcomes"].append({"title": summ, "rows": rows})
        out.append(p)
    return sorted(out, key=lambda p: p["id"])


# ---------- syllabi ----------
def _sections(b):
    """{h2 id: html until the next h2}"""
    parts = re.split(r'<h2 id="([^"]+)"[^>]*>.*?</h2>', b, flags=re.S)
    return {parts[i]: parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def _rows(section_html, keep_breaks=True):
    out = []
    for tr in re.findall(r"<tr>(.*?)</tr>", section_html, flags=re.S):
        cells = _cells(tr)
        if cells:
            out.append((text(cells[0]), text(cells[-1], keep_breaks=keep_breaks)))
    return out


MARK = re.compile(r"(?:^|\n)\s*Module\s*[-–]?\s*([0-9]+|[IVX]+)\b\s*[:.\-–]?", re.I)
HOURS = re.compile(r"\(\s*(\d+)\s*(?:hours?|hrs?\.?|h|lectures?|L)\s*\)", re.I)


def _module(n, body):
    body = body.strip()
    hours = None
    title = ""
    h = HOURS.search(body)
    if h and h.start() < 100:
        hours = int(h.group(1))
        before = body[:h.start()].strip(" :-–\n")
        if before and ":" not in before and "\n" not in before and len(before) < 80:
            title, body = before, body[h.end():]
        else:
            body = (body[:h.start()] + body[h.end():])
    body = body.strip(" \n:-–")
    if not title:
        first = body.split("\n", 1)[0]
        c = first.find(":")
        if 0 < c < 60:
            title, body = first[:c].strip(), body[c + 1:]
    return {"n": n, "hours": hours, "title": title.strip(), "text": body.strip(" \n:")}


def _num(token, fallback):
    token = token.upper()
    return int(token) if token.isdigit() else ROMAN.get(token, fallback)


def _modules(rows):
    """Rows of the Syllabus table -> (modules, raw). A single block that does not split stays raw."""
    if len(rows) >= 2:
        mods = []
        for i, (label, body) in enumerate(rows):
            m = re.search(r"Module\s*([0-9]+|[IVX]+)", label, re.I)
            inner = MARK.match(body)
            if inner:
                body = body[inner.end():]
            mods.append(_module(_num(m.group(1), i + 1) if m else i + 1, body))
        return mods, None
    if not rows:
        return [], None
    body = rows[0][1]
    marks = list(MARK.finditer(body))
    if len(marks) >= 2:
        mods = []
        for i, m in enumerate(marks):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(body)
            mods.append(_module(_num(m.group(1), i + 1), body[m.end():end]))
        return mods, None
    return [], body


def parse_syllabus(sid, rec):
    b = rec["b"]
    found = "Course Syllabus Not Found" not in b
    plain = text(b)
    head = re.search(r"Subject \{L-T-P / C\} :\s*(\S+)\s*:\s*(.*?)\s*\{\s*([\d.]+\s*-\s*[\d.]+\s*-\s*[\d.]+)\s*/\s*([\d.]+)\s*\}", plain)
    if head:
        code, name, ltp, credits = head.group(1), head.group(2).strip(), head.group(3).replace(" ", ""), head.group(4)
    else:
        t = re.match(r"\s*([A-Z]{2}\s?\d{4}[A-Z]?)\s*:\s*(.*)", rec.get("t", ""))
        code, name, ltp, credits = (t.group(1), t.group(2).strip(), "", "") if t else ("", "", "", "")
    nature = re.search(r"Subject Nature :</b>\s*([^<]*)", b)
    sec = _sections(b)
    if "syllabus" not in sec and re.search(r'<h2 id="syllabus"', b) is None:
        m = re.search(r"Syllabus</h2>(.*)", b, flags=re.S)
        if m:
            sec["syllabus"] = m.group(1)
    mods, raw = _modules(_rows(sec.get("syllabus", "")))
    lines = lambda key: [l for _, body in _rows(sec.get(key, "")) for l in body.split("\n") if l.strip()]
    whole = lambda key: [body for _, body in _rows(sec.get(key, ""), keep_breaks=False) if body]
    return {"sid": sid, "found": found, "code": code, "name": name, "ltp": ltp, "credits": credits,
            "nature": text(nature.group(1)) if nature else "", "modules": mods, "raw_syllabus": raw,
            "objectives": whole("course-objective"), "outcomes": lines("course-outcome"),
            "essential": whole("essential-reading"), "supplementary": whole("supplementary-reading"),
            "journals": whole("journal-and-conferences")}


def load_syllabi(site):
    out = {}
    for f in glob.glob(os.path.join(site, "_q", "syllabus", "b*.json")):
        for k, v in read_json(f).items():
            out[int(k)] = parse_syllabus(int(k), v)
    return out
