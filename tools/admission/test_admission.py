"""Checks for the Admission page builder. Run from the repo root: python -m unittest discover tools/admission"""
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")

import admission  # noqa: E402

PAGE = admission.page_html()


def text(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


class Admission(unittest.TestCase):
    def test_rankings_in_official_order(self):
        items = re.findall(r'<li class="cx-rank[^"]*">(.*?)</li>', PAGE, flags=re.S)
        self.assertEqual([text(i) for i in items], [
            "Institution of National Importance status by Ministry of Education, Government of India",
            "Ranked 13th in Engineering (NIRF 2025)",
            "Ranked 2nd amongst all NIT in Engineering (NIRF 2025)",
            "Ranked 7th in Architecture (NIRF 2025)",
            "Ranked 9th in Sustainable Development Goals (SDG) NIRF 2025",
            "Ranked 30th in research category (NIRF 2025)",
            "Ranked 78th QS Asia University Ranking - 2025 (Southren East-Asia University)",
            "Ranked 191th Times Higher Education Asia University Ranking - 2025",
        ])

    def test_four_admission_cards_link_to_the_same_pages(self):
        cards = re.findall(r'<a class="cx-lv" href="([^"]*)"[^>]*>.*?<b>([^<]*)</b><span>([^<]*)</span>', PAGE, flags=re.S)
        self.assertEqual(cards, [
            ("/Academic/UGProgramme/", "Undergraduate", "Programmes"),
            ("/Academic/PGProgramme/", "Postgraduate", "Programmes"),
            ("/Academic/ResearchProgramme/", "Research", "Programmes"),
            ("/InternationalStudent/", "International", "Students"),
        ])

    def test_sections_in_official_order(self):
        a = PAGE.index("quality and excellence")
        b = PAGE.index("Admission Details")
        c = PAGE.index("Henry Petroski")
        self.assertLess(a, b)
        self.assertLess(b, c)

    def test_quote(self):
        q = re.search(r'<figure class="cx-quote">(.*?)</figure>', PAGE, flags=re.S).group(1)
        self.assertIn("Engineering is not only about making things work, but about making things work better.", text(q))
        self.assertIn("<figcaption>Henry Petroski</figcaption>", q)

    def test_shell(self):
        self.assertIn("<title>Admission | NIT Rourkela</title>", PAGE)
        self.assertIn('Last reviewed <time datetime="2026-12-10">', PAGE)
        self.assertIn('href="https://www.nitrkl.ac.in/Academic/Admission/" id="ipSource"', PAGE)
        self.assertEqual(PAGE.count("/assets/site/curriculum.css"), 1)
        self.assertNotIn("data-viewer", PAGE)
        self.assertNotIn("qoute-red", PAGE)

    def test_photos_are_in_git(self):
        tracked = set(subprocess.run(["git", "-C", ROOT, "ls-files", "-z", "nitrkl"], capture_output=True, check=True)
                      .stdout.decode("utf8").split("\0"))
        photos = re.findall(r"url\('(/[^']+)'\)", PAGE) + re.findall(r'<img[^>]*src="(/[^"]+)"', PAGE)
        self.assertGreaterEqual(len(photos), 5)
        for p in photos:
            self.assertIn("nitrkl" + p, tracked, p)

    def test_internal_links_exist(self):
        missing = set()
        for href in re.findall(r'href="(/[^"#?]*)', PAGE):
            path = os.path.join(SITE, href.lstrip("/"))
            if not (os.path.exists(path) or os.path.exists(os.path.join(path, "index.html"))):
                missing.add(href)
        self.assertEqual(missing, set())


if __name__ == "__main__":
    unittest.main()
