"""Checks the Centre for Digital Education Technology page against the official copy.
Run from the repo root: python -m unittest discover tools/cdet"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdet  # noqa: E402

PAGE = cdet.page()
BODY = PAGE[PAGE.index('id="ipBody"'):PAGE.index("ip-foot")]


class CentreForDigitalEducationTechnology(unittest.TestCase):
    def test_official_text_in_official_order(self):
        order = [">Mission</h2>", "To empower engineering education through innovative digital technologies",
                 ">Vision</h2>", "To be a leading hub for advancing digital education", ">Objectives</h2>",
                 "Facilitate Online and Blended Courses.", "Promote Research and Innovation in EdTech",
                 ">Head of Centre</h2>", "Sambit Bakshi", "Associate Professor &amp; HOC", ">Office Staff</h2>",
                 "Hrusikesh Das", "Ashwinee Kumar Mohanta", "Umesh Chandra Pati", "Ajit Kumar Majhi", "Avijit Pattnaik",
                 "If you want our service, please contact us at:</p>", '"mailto:cdet@nitrkl.ac.in"']
        at = [BODY.find(t) for t in order]
        self.assertNotIn(-1, at, [t for t, i in zip(order, at) if i < 0])
        self.assertEqual(at, sorted(at))

    def test_objectives_count(self):
        self.assertEqual(len(re.findall(r"<li>", BODY[BODY.index("cdet-objs"):BODY.index("</ol>")])), 11)

    def test_people(self):
        self.assertEqual(BODY.count('<li class="cx-pp">'), 6)
        self.assertEqual(re.findall(r'href="tel:([^"]+)"', BODY), ["+916612462371"])
        # official photos: the head's, the blank picture four times (initials instead), and one staff photo
        self.assertEqual(re.findall(r'<img class="cx-pp-p" src="([^"]+)"', BODY),
                         ["/media/docs/Faculty/Photo/1151213.jpg.webp", "/media/docs/Employee/Photo/3251590.jpg.webp"])

    def test_photos_are_local(self):
        for src in re.findall(r'<img[^>]+src="([^"]+)"', BODY):
            self.assertTrue(os.path.exists(os.path.join(cdet.SITE, src.lstrip("/"))), src)
        self.assertIn("--ip-hero:url('%s')" % cdet.HERO, PAGE)

    def test_page_basics(self):
        self.assertEqual(PAGE.count("<h1"), 1)
        self.assertIn("<title>Centre for Digital Education Technology | NIT Rourkela</title>", PAGE)
        self.assertIn('href="https://www.nitrkl.ac.in/CDET/"', PAGE)
        ids = re.findall(r'\bid="([^"]+)"', PAGE)
        self.assertEqual(len(ids), len(set(ids)))

    def test_written_page_is_current(self):
        with open(os.path.join(cdet.SITE, "CDET", "index.html"), encoding="utf8") as f:
            self.assertEqual(f.read(), PAGE)


if __name__ == "__main__":
    unittest.main()
