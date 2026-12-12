"""Save the official department pages (the part between the header and the footer) to official/<DEPT>/<Page>.html.

python tools/departments/fetch.py [pages|more|seminars|placement|hubs] [DEPT ...]
"""
import os, re, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEPTS = ["BM", "CE", "CH", "CR", "CS", "EC", "EE", "FP", "ID", "MA", "ME", "MM", "MN", "PH", "PA", "CY", "ER", "LS", "HS", "SM"]
PAGES = ["", "About", "AcademicProgram", "CuricullaSyllabi", "Curriculum", "Syllabus", "Laboratory", "ResearchGroup",
         "Projects", "ClosedProjects", "CEPs", "CloseCEPs", "Conferences", "ClosedConferences", "Workshops",
         "ClosedWorkshops", "Seminars", "ClosedSeminars", "Faculty", "Staffs", "ResearchScholars"]
CLOSE_CEPS = {"BM": "CloseCEPs", "CE": "CloseCEPs"}  # the other twelve departments call this page ClosedCEPs


def pages(d):
    return [CLOSE_CEPS.get(d, "ClosedCEPs") if p == "CloseCEPs" else p for p in PAGES]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf8", "replace")
        except urllib.error.HTTPError:
            raise
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3)
    raise err


def body(s):
    a = s.find("</header>")
    b = s.rfind("<footer")
    s = s[a + 9:b] if a > 0 and b > a else s
    return re.sub(r"<script\b.*?</script>", "", s, flags=re.S)


def main(depts):
    for d in depts:
        os.makedirs(os.path.join(HERE, "official", d), exist_ok=True)
        for p in pages(d):
            out = os.path.join(HERE, "official", d, (p or "index") + ".html")
            if os.path.exists(out) and os.path.getsize(out) > 0:
                continue
            try:
                s = body(get("https://www.nitrkl.ac.in/%s/%s" % (d, p + "/" if p else "")))
            except urllib.error.HTTPError as e:
                s = "<!--HTTP %d-->" % e.code  # the official page is missing; the builder shows that
            open(out, "w", encoding="utf8", newline="\n").write(s)
            print(d, p or "index", len(s), flush=True)
            time.sleep(0.4)


HUBS = ["Engineering", "Science"]


def hubs(names):
    """The Departments hub pages (/Academic/Engineering/, /Academic/Science/) as official/<Name>.html."""
    for n in [x for x in names if x in HUBS] or HUBS:
        out = os.path.join(HERE, "official", n + ".html")
        if os.path.exists(out) and os.path.getsize(out) > 0:
            continue
        s = body(get("https://www.nitrkl.ac.in/Academic/%s/" % n))
        open(out, "w", encoding="utf8", newline="\n").write(s)
        print(n, len(s), flush=True)


def more_pages(depts):
    """Lists split over several pages (?pageNumber=2, 3 ...): save <Page>-p<N>.html until Next is disabled."""
    nxt = re.compile(r'class="page-link ?(disabled)?\s*" href="[^"]*pageNumber=(\d+)">Next<')
    for d in depts:
        for p in pages(d):
            n = 1
            path = os.path.join(HERE, "official", d, (p or "index") + ".html")
            while True:
                s = open(path, encoding="utf8").read()
                m = nxt.search(s)
                if not m or m.group(1):
                    break
                n += 1
                path = os.path.join(HERE, "official", d, "%s-p%d.html" % (p, n))
                if not (os.path.exists(path) and os.path.getsize(path) > 0):
                    open(path, "w", encoding="utf8", newline="\n").write(
                        body(get("https://www.nitrkl.ac.in/%s/%s?pageNumber=%d" % (d, p, n))))
                    print(d, p, "page", n, flush=True)
                    time.sleep(0.4)
                if n > 200:
                    raise SystemExit("too many pages: %s %s" % (d, p))


def seminar_details(depts):
    """Each seminar's own page (abstract, contact): save <Page>-s<i>.html in list order."""
    for d in depts:
        for p in ("Seminars", "ClosedSeminars"):
            files = sorted((f for f in os.listdir(os.path.join(HERE, "official", d))
                            if f == p + ".html" or f.startswith(p + "-p")),
                           key=lambda f: int(re.search(r"-p(\d+)", f).group(1)) if "-p" in f else 1)
            links = []
            for f in files:
                links += re.findall(r'href="(/%s/ViewSeminar\?id=[^"]+)"' % d,
                                    open(os.path.join(HERE, "official", d, f), encoding="utf8").read())
            for i, u in enumerate(links):
                out = os.path.join(HERE, "official", d, "%s-s%d.html" % (p, i))
                if os.path.exists(out) and os.path.getsize(out) > 0:
                    continue
                try:
                    s = body(get("https://www.nitrkl.ac.in" + u.replace("&amp;", "&")))
                except urllib.error.HTTPError as e:
                    s = "<!--HTTP %d-->" % e.code
                open(out, "w", encoding="utf8", newline="\n").write(s)
                print(d, p, "seminar", i, flush=True)
                time.sleep(0.3)


def placement(depts):
    """The placement figures the department home page draws as a chart: placement.json, one entry per year and programme."""
    import json
    import urllib.parse
    for d in depts:
        out = os.path.join(HERE, "official", d, "placement.json")
        if os.path.exists(out):
            continue
        s = open(os.path.join(HERE, "official", d, "index.html"), encoding="utf8").read()
        sel = lambda i: re.findall(r"<option>(.*?)</option>", re.search(r'<select id="%s">(.*?)</select>' % i, s, flags=re.S).group(1))
        rows = []
        for y in sel("ddlacyr"):
            for g in sel("ddlprog"):
                data = urllib.parse.urlencode({"ProgYear": y, "ProgName": g, "DepCode": d}).encode()
                req = urllib.request.Request("https://www.nitrkl.ac.in/%s/GetChartData/" % d, data=data,
                                             headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    j = json.loads(r.read().decode("utf8"))
                rows.append({"year": y, "programme": g, "offers": j["offers"], "minimum": j["minimum"],
                             "median": j["median"], "average": j["average"], "maximum": j["maximum"]})
                time.sleep(0.3)
        with open(out, "w", encoding="utf8", newline="\n") as f:
            json.dump(rows, f, indent=1)
        print(d, "placement", len(rows), flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    step = args.pop(0) if args and args[0] in ("pages", "more", "seminars", "placement", "hubs") else "pages"
    {"pages": main, "more": more_pages, "seminars": seminar_details, "placement": placement, "hubs": hubs}[step](args or DEPTS)
