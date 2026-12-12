"""Checks the built Engineering department pages against the official pages saved in official/.
Run from the repo root after building: python -m unittest discover tools/departments"""
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import departments as D  # noqa: E402

SITE = D.SITE


def page(base):
    with open(os.path.join(SITE, base.strip("/"), "index.html"), encoding="utf8") as f:
        return f.read()


def body(base):
    s = page(base)
    a = s.index('<div class="ip-body" id="ipBody">')
    return s[a:s.index('<div class="ip-wrap ip-foot">')]


def tracked():
    out = subprocess.run(["git", "-C", D.ROOT, "ls-files", "nitrkl"], capture_output=True, text=True, encoding="utf8").stdout
    return set("/" + l[len("nitrkl/"):] for l in out.splitlines())


def raw_count(d, p, pattern):
    return sum(len(re.findall(pattern, D.left(s))) for s in D.all_pages(d, p))


class Pages(unittest.TestCase):
    def test_every_department_has_its_22_pages(self):
        for d, name in D.ALL:
            for p, title, *_ in D.PAGES:
                s = page(D.url(d, p))
                want = name if p == "" else title
                self.assertIn("<title>%s | NIT Rourkela</title>" % D.esc(want), s, (d, p))
                self.assertIn('<h1 id="ipTitle">%s</h1>' % D.esc(want), s, (d, p))

    def test_listed_in_redesigned(self):
        have = D._read(D.LIST).split()
        for d, _ in D.ALL:
            for p, *_ in D.PAGES:
                self.assertIn(D.url(d, p), have)
        self.assertIn("/Academic/Engineering/", have)
        self.assertIn("/Academic/Science/", have)

    def test_ids_unique_and_no_leftovers(self):
        for d, _ in D.ALL:
            for p, *_ in D.PAGES:
                s = page(D.url(d, p))
                ids = re.findall(r'\bid="([^"]+)"', s)
                dup = sorted(set(i for i in ids if ids.count(i) > 1))
                self.assertEqual(dup, [], (d, p))
                b = body(D.url(d, p))
                for bad in (">None<", "None</", "{'", "&amp;amp;", "No Records Found"):
                    self.assertNotIn(bad, b, (d, p, bad))

    def test_one_current_page_in_the_side_menu(self):
        for d, _ in D.ALL:
            for p, *_ in D.PAGES:
                s = page(D.url(d, p))
                side = re.search(r'<aside class="ip-side".*?</aside>', s, flags=re.S).group(0)
                n = side.count('aria-current="page"')
                self.assertEqual(n, 0 if p in D.PARENT else 1, (d, p))
                if p in D.PARENT:
                    self.assertIn('class="dp-here" href="%s"' % D.url(d, D.PARENT[p]), side, (d, p))

    def test_images_are_tracked_with_exact_case(self):
        have = tracked()
        bases = ["/Academic/Engineering/", "/Academic/Science/"] + [D.url(d, p) for d, _ in D.ALL for p, *_ in D.PAGES]
        for base in bases:
            s = page(base)
            srcs = re.findall(r'<img[^>]+src="(/[^"]+)"', body(base))
            srcs += re.findall(r"--ip-hero:url\('(/[^']+)'\)", s)
            for src in srcs:
                self.assertIn(src, have, (base, src))

    def test_internal_links_lead_somewhere(self):
        for d, _ in D.ALL:
            for p, *_ in D.PAGES:
                for h in re.findall(r'href="(/[^"#?]*)', body(D.url(d, p))):
                    path = os.path.join(SITE, h.strip("/"))
                    ok = os.path.isfile(path) or os.path.isfile(os.path.join(path, "index.html"))
                    self.assertTrue(ok, (d, p, h))


class Data(unittest.TestCase):
    def test_lists_keep_every_official_entry(self):
        for d, _ in D.ALL:
            for p, (kind, *_x) in D.LISTS.items():
                if not D.official(d, p):
                    self.assertIn("This list is not on the official website", body(D.url(d, p)), (d, p))
                    continue
                if kind == "seminar":
                    want = raw_count(d, p, r'<div class="events-short')
                    got = body(D.url(d, p)).count('class="dp-li dp-sem"')
                else:
                    want = raw_count(d, p, r'<div class="continuing-education-list">') - raw_count(d, p, r"No Records Found")
                    got = body(D.url(d, p)).count('class="dp-pj"' if kind == "project" else 'class="dp-li"')
                self.assertEqual(got, want, (d, p))

    def test_paged_lists_were_followed(self):
        # Civil Engineering's closed projects run over four official pages
        self.assertTrue(os.path.exists(os.path.join(HERE, "official", "CE", "ClosedProjects-p4.html")))
        self.assertEqual(len(D.projects("CE", "ClosedProjects")), raw_count("CE", "ClosedProjects", r'<div class="continuing-education-list">'))

    def test_seminar_details_are_attached(self):
        for d, _ in D.ALL:
            for p in ("Seminars", "ClosedSeminars"):
                items = D.seminars(d, p)
                with_detail = sum(1 for it in items if any(k == "Abstract" for k, _ in it["detail"]))
                self.assertEqual(body(D.url(d, p)).count('<details class="dp-sem-d">'),
                                 sum(1 for it in items if it["detail"]), (d, p))
                self.assertGreaterEqual(sum(1 for it in items if it["detail"]), with_detail)

    def test_people_counts(self):
        for d, _ in D.ALL:
            fac = raw_count(d, "Faculty", r'<div class="fac-item card">')
            self.assertEqual(body(D.url(d, "Faculty")).count('<li class="fs-person"'), fac, d)
            named = [x for x in D.people(d, "Staffs") if x["name"]]
            self.assertEqual(body(D.url(d, "Staffs")).count('<li class="fs-person"'), len(named), d)

    def test_faculty_cards_link_to_profiles(self):
        for d, _ in D.ALL:
            for h in re.findall(r'<a class="fs-go" href="([^"]+)"', body(D.url(d, "Faculty"))):
                self.assertTrue(h.startswith("/%s/~" % d) or h.startswith("https://www.nitrkl.ac.in/"), (d, h))

    def test_labs_and_groups(self):
        for d, _ in D.ALL:
            self.assertEqual(body(D.url(d, "Laboratory")).count('<li class="dp-lab"'),
                             raw_count(d, "Laboratory", r'<div class="testi-item\b'), d)
            groups = D.research_groups(d)
            b = body(D.url(d, "ResearchGroup"))
            self.assertEqual(b.count('<section class="cx-sec dp-grp"'), len(groups), d)
            self.assertEqual(b.count('<li class="dp-pc">'), raw_count(d, "ResearchGroup", r'<div class="testi-item1\b'), d)

    def test_official_duplicates_are_kept(self):
        g = dict(D.research_groups("CE"))
        names = [x["name"] for x in g["Group 1 : Concrete Materials and Structural Integrity"]]
        self.assertEqual(names.count("Karthikeyan M"), 2)

    def test_programmes_table_has_every_row(self):
        for d, _ in D.ALL:
            head, rows = D.academic_programmes(d)
            self.assertEqual(body(D.url(d, "AcademicProgram")).count("<tr><th scope=\"row\">"), len(rows), d)

    def test_curricula_link_to_our_programme_pages(self):
        for d, _ in D.ALL:
            cur = D.curricula(d)
            self.assertTrue(cur, d)
            b = body(D.url(d, "CuricullaSyllabi"))
            self.assertEqual(b.count('class="dp-cur"'), len(cur), d)
            for label, pid, prog in cur:
                self.assertIsNotNone(prog, (d, label))
                self.assertTrue(os.path.isfile(os.path.join(SITE, "Academic", "Curriculum", prog["slug"], "index.html")))

    def test_curriculum_address_forwards_every_official_id(self):
        s = body(D.url("CE", "Curriculum"))
        m = json.loads(D.H.unescape(re.search(r'data-map="([^"]+)"', s).group(1)))
        self.assertEqual(m["3"], "/Academic/Curriculum/civil-engineering-btech/")
        self.assertEqual(len(m), len(D.curricula("CE")))

    def test_placement_tables(self):
        for d, _ in D.ALL:
            rows = D.placement(d)
            self.assertTrue(rows, d)
            b = body(D.url(d))
            years = sorted(set(r["year"] for r in rows))
            self.assertEqual(b.count('class="dp-yb"'), len(years), d)
            self.assertEqual(len(re.findall(r'<div class="cx-tw dp-pl" id="dpPl\d+" hidden>', b)), len(years) - 1, d)
        ce = [r for r in D.placement("CE") if r["year"] == "2024-25" and r["programme"] == "B.Tech."][0]
        self.assertEqual((ce["offers"], ce["minimum"], ce["median"], ce["average"], ce["maximum"]), (62, 4.0, 8.5, 9.83, 31.0))
        self.assertIn("<td>62</td><td>4</td><td>8.5</td><td>9.83", body("/CE/"))

    def test_home_has_head_of_department_and_numbers(self):
        for d, _ in D.ALL:
            h = D.home_parts(d)
            b = body(D.url(d))
            self.assertTrue(h["hod"].get("name"), d)
            self.assertIn(D.esc(h["hod"]["name"]), b, d)
            self.assertEqual(b.count("<li><b>"), len(h["stats"]) + sum(1 for _ in re.finditer(r"dp-chips", b)), d)
        self.assertIn('href="tel:+916612462301"', body("/CE/"))
        self.assertIn('href="mailto:hod-ce@nitrkl.ac.in"', body("/CE/"))

    def test_about_keeps_every_paragraph(self):
        for d, _ in D.ALL:
            if D.about_broken(d):  # official About is an error page: the home page's About, Vision and Mission stand in
                b = body(D.url(d, "About"))
                for part in ("about", "vision", "mission"):
                    self.assertIn(D.words(D.home_parts(d)[part])[:80], D.words(b), (d, part))
                self.assertIn('class="dp-note"', b)
                continue
            s = D.official(d, "About")
            want = [D.words(x) for x in re.findall(r"<p>(.*?)</p>", s, flags=re.S) if D.words(x)]
            b = D.words(body(D.url(d, "About")))
            for w in want:
                self.assertIn(w[:80], b, (d, w[:40]))

    def test_planning_and_architecture(self):
        self.assertNotIn('href="/PA/"', body("/Academic/Engineering/").split('class="dp-hubs"')[1])  # not one of the 14 hub cards
        h = D.home_parts("PA")
        self.assertEqual([lv for lv, _, _ in h["progs"]], ["Undergraduate", "Post-graduate", "Research", "Executive Programmes"])
        self.assertIn("To be counted among the best schools of Planning and Architecture", h["vision"])
        self.assertTrue(h["mission"].endswith("conservation and aesthetics.</li></ul>"), h["mission"][-80:])  # stops before the programmes
        self.assertIn("/media/assets/images/slides/DepartmentSlides/ar-", page("/PA/"))
        self.assertIn('<link rel="canonical" href="https://www.nitrkl.ac.in/PA/About"/>', page("/PA/About/"))
        self.assertIn('<a href="/PA/">Planning and Architecture</a>', page("/PA/About/"))

    def test_humanities(self):
        self.assertTrue(D.about_broken("HS"))  # the official About page is an error page
        about = page("/HS/About/")
        self.assertIn('<link rel="canonical" href="https://www.nitrkl.ac.in/HS/About"/>', about)
        self.assertIn('<a href="/HS/">Humanities and Social Sciences</a>', about)
        self.assertIn("To be at the forefront of novel thoughts", about)
        self.assertIn('src="/media/assets/images/about-hss.jpg.webp"', body("/HS/"))
        self.assertIn("/Academic/Curriculum/development-studies-ma/", body("/HS/CuricullaSyllabi/"))

    def test_management(self):
        self.assertTrue(D.about_broken("SM"))
        self.assertIn('<link rel="canonical" href="https://www.nitrkl.ac.in/SM/About"/>', page("/SM/About/"))
        self.assertIn("To be recognized as a premier business school", page("/SM/About/"))
        self.assertIn("No officers or staff are listed", body("/SM/Staffs/"))  # the official page lists no one
        self.assertIn("No laboratories are listed", body("/SM/Laboratory/"))
        cur = body("/SM/CuricullaSyllabi/")
        for slug in ("school-of-management-mba", "school-of-management-executive-mba"):
            self.assertIn("/Academic/Curriculum/%s/" % slug, cur)

    def test_science_hub(self):
        b = body("/Academic/Science/")
        self.assertEqual(re.findall(r'<a class="dp-hub" href="/([A-Z]{2})/"', b), ["CY", "ER", "LS", "MA", "PH"])
        for n in ("354 +", "388 +", "384 +", "86 +", "Carl Sagan"):
            self.assertIn(n, b)
        self.assertIn("5 departments, from Chemistry to Physics and Astronomy.", page("/Academic/Science/"))
        self.assertIn("<title>Science | NIT Rourkela</title>", page("/Academic/Science/"))
        self.assertIn("--ip-hero:url('/media/assets/images/b-science1.jpg.webp')", page("/Academic/Science/"))  # official banner
        self.assertIn('src="/media/assets/images/science-about.jpg.webp"', b)
        self.assertIn('<li>Academic</li><li>Departments</li><li aria-current="page">Science</li>', page("/Academic/Science/"))

    def test_hub(self):
        b = body("/Academic/Engineering/")
        self.assertEqual(len(re.findall(r'<a class="dp-hub" href="/[A-Z]{2}/"', b)), 14)
        for n in ("4350 +", "1144 +", "1015 +", "292 +"):
            self.assertIn(n, b)
        self.assertIn("Henry Petroski", b)

    def test_empty_official_pages_say_so(self):
        b = body("/CE/ResearchScholars/")
        self.assertIn("No research scholars are listed", b)
        self.assertIn("No laboratories are listed", body("/MA/Laboratory/"))
        self.assertIn("Nothing here at the moment", body("/CE/Conferences/"))


if __name__ == "__main__":
    unittest.main()
