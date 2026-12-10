"""Tests for tools/curriculum/pages.py: the generated HTML, checked as text."""
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SITE = os.path.normpath(os.path.join(HERE, "..", "..", "nitrkl"))

from parse import load_programmes  # noqa: E402
from pages import all_pages  # noqa: E402

PAGES = all_pages(SITE)  # {site-relative folder: html}
P = {p["id"]: p for p in load_programmes(SITE)}
BIO = PAGES["/Academic/Curriculum/biomedical-engineering-btech/"]
PT = PAGES["/Academic/Curriculum/%s/" % P[164]["slug"]]
HUB = PAGES["/Academic/CurriculaSyllabi/"]
FWD = PAGES["/Academic/Curriculum/"]


def semester_sections(html):
    return re.findall(r'<section class="cx-semtab".*?</section>', html, flags=re.S)


class Programme(unittest.TestCase):
    def test_page_count(self):
        self.assertEqual(len(PAGES), 92)

    def test_biomedical_semesters(self):
        self.assertEqual(len(semester_sections(BIO)), 8)
        self.assertEqual(BIO.count("<caption>Semester"), 8)

    def test_biomedical_numbers(self):
        self.assertIn("Credits in the plan", BIO)
        self.assertRegex(BIO, r'<span class="cx-num-n">98</span>')
        self.assertEqual(sum(s.count('<span class="cx-lab">Lab</span>') for s in semester_sections(BIO)), 19)

    def test_syllabus_link(self):
        self.assertIn("/Academic/Syllabus/?id=1&amp;sid=5682", BIO)

    def test_reviewed_and_no_viewer(self):
        for html in (BIO, HUB, FWD, PAGES["/Academic/Syllabus/"]):
            self.assertIn('Last reviewed <time datetime="2026-12-10">', html)
            self.assertNotIn("data-viewer", html)

    def test_no_semester_programme(self):
        self.assertNotIn("cx-sems", PT)
        self.assertNotIn("Credits in the plan", PT)
        self.assertIn("List of Elective Courses", PT)


class Hub(unittest.TestCase):
    def test_programme_tiles(self):
        self.assertEqual(HUB.count('class="cx-pl"'), 89)

    def test_departments(self):
        self.assertEqual(len(re.findall(r'<details class="cx-tile cx-dept"', HUB)), 20)

    def test_departments_come_first(self):
        self.assertLess(HUB.index('id="depts"'), HUB.index('id="cxLvH"'))
        self.assertLess(HUB.index('id="cxLvH"'), HUB.index('id="cxProgH"'))

    def test_department_lists_btech_first(self):
        cs = re.search(r'<details class="cx-tile cx-dept" id="dept-CS".*?</details>', HUB, flags=re.S).group(0)
        names = re.findall(r'<span class="cx-pl-l">([^<]*)</span><span class="cx-pl-n">([^<]*)</span>', cs)
        self.assertEqual(names[:3], [("B.Tech. · 4 years", "Artificial Intelligence"), ("B.Tech. · 4 years", "Computer Science and Engineering"),
                                     ("M.Tech. · 2 years", "Computer Science")])

    def test_short_names_are_searchable(self):
        ai = re.search(r'<li class="cx-pl"[^>]*data-q="([^"]*)"[^>]*><a href="/Academic/Curriculum/artificial-intelligence-btech/"', HUB).group(1)
        cse = re.search(r'<li class="cx-pl"[^>]*data-q="([^"]*)"[^>]*><a href="/Academic/Curriculum/computer-science-and-engineering-btech/"', HUB).group(1)
        self.assertIn(" ai ", " %s " % ai)
        self.assertIn(" cse ", " %s " % cse)

    def test_programmes_a_to_z(self):
        lst = re.search(r'<ul class="cx-plist" id="cxList">(.*?)</ul>', HUB, flags=re.S).group(1)
        names = re.findall(r'<span class="cx-pl-n">([^<]*)</span>', lst)
        self.assertEqual(len(names), 89)
        self.assertEqual(names, sorted(names, key=str.lower))
        self.assertEqual(names[0], "Applied Geology")

    def test_departments_a_to_z(self):
        depts = re.findall(r'<details class="cx-tile cx-dept"[^>]*><summary><span class="cx-dc">[^<]*</span><span class="cx-tile-t">([^<]*)</span>', HUB)
        self.assertEqual(len(depts), 20)
        self.assertEqual(depts, sorted(depts, key=str.lower))

    def test_forwarder_map(self):
        m = re.search(r"var m=\{(.*?)\};", FWD).group(1)
        self.assertEqual(len(re.findall(r'"\d+":', m)), 89)


class Photos(unittest.TestCase):
    def test_hero_photos(self):
        self.assertIn("--ip-hero:url('/assets/images/campus.jpeg')", HUB)
        self.assertIn("--ip-hero:url('/assets/images/gallery3-hd.webp')", BIO)  # B.Tech.
        self.assertIn("--ip-hero:url('/assets/images/gallery8-hd.webp')", PT)   # part-time M.Tech.
        self.assertIn("--ip-hero:url('/assets/images/academicbg.webp')", PAGES["/Academic/Syllabus/"])

    def test_level_cards(self):
        self.assertEqual(HUB.count('class="cx-lv"'), 6)
        self.assertIn('href="?level=btech#cxProgH"', HUB)

    def test_photos_exist_with_exact_case(self):
        tracked = set(subprocess.run(["git", "-C", SITE, "ls-files", "-z", "assets/images"], capture_output=True).stdout.decode().split("\0"))
        for rel, html in PAGES.items():
            for img in re.findall(r"url\('?/(assets/images/[^')]+)", html):
                self.assertIn(img, tracked, rel)


class AllPages(unittest.TestCase):
    def test_no_off_palette_colours(self):
        for rel, html in PAGES.items():
            for bad in ("#4a0f0f", "#fdf3f3", "#2f5d50", "#8a4a14"):
                self.assertNotIn(bad, html.lower(), rel)

    def test_internal_links_exist(self):
        missing = set()
        for rel, html in PAGES.items():
            for href in re.findall(r'href="(/[^"#?]*)', html):
                path = os.path.join(SITE, href.lstrip("/"))
                if href in PAGES or os.path.exists(path) or os.path.exists(os.path.join(path, "index.html")):
                    continue
                missing.add(href)
        self.assertEqual(missing, set())


if __name__ == "__main__":
    unittest.main()
