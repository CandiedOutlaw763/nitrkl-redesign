"""Checks the Centre for Automation Technology page against the official copy.
Run from the repo root: python -m unittest discover tools/cat"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cat  # noqa: E402

PAGE = cat.page()
BODY = PAGE[PAGE.index('id="ipBody"'):PAGE.index("ip-foot")]


class CentreForAutomationTechnology(unittest.TestCase):
    def test_official_text_in_official_order(self):
        order = ["The Automation Cell at the National Institute of Technology Rourkela, established in 2008",
                 "The centre leverages cutting-edge automation technologies",
                 "To emerge as a national brand", "To enhance the accuracy, transparency",
                 "ERP software designing", "Consultancy", "Supporting MSMEs in setting up online presence",
                 "Training officers of Government and private sectors",
                 "Anup Nandy", "Manas Ranjan Pattanayak", "Brajendra Kumar Behera", "Tapan Kumar Pattanaik",
                 "Sauravranjan Sarangi", "Chiranjib Chowdhury", "\"mailto:cat@nitrkl.ac.in\""]
        at = [BODY.find(t) for t in order]
        self.assertNotIn(-1, at, [t for t, i in zip(order, at) if i < 0])
        self.assertEqual(at, sorted(at))

    def test_mission_before_vision_as_officially(self):
        self.assertLess(BODY.index(">Mission</h2>"), BODY.index(">Vision</h2>"))

    def test_milestones_from_the_official_text(self):
        self.assertIn("<b>2008</b>", BODY)
        self.assertIn("<b>2023</b>", BODY)

    def test_people_sections_and_count(self):
        for h in ("Head of Centre", "Scientific Officers", "Technical Assistants"):
            self.assertIn(">%s</h2>" % h, BODY)
        self.assertEqual(BODY.count('<li class="cx-pp">'), 6)

    def test_phone_numbers(self):
        tels = re.findall(r'href="tel:([^"]+)"', BODY)
        self.assertEqual(tels, ["+916612462370", "+916612462751", "+916612462752", "+916612462753",
                                "+916612462756", "+916612462757"])
        self.assertEqual(cat.phone("0661 246 0661-2462752"), "0661-2462752")  # the officer line with a stray prefix

    def test_photos_are_local_and_tracked(self):
        for src in re.findall(r'<img[^>]+src="([^"]+)"', BODY):
            self.assertTrue(os.path.exists(os.path.join(cat.SITE, src.lstrip("/"))), src)
        self.assertIn("--ip-hero:url('%s')" % cat.HERO, PAGE)

    def test_contact_line(self):
        self.assertIn("If you want our service, please contact:</p>", BODY)
        self.assertIn('href="mailto:cat@nitrkl.ac.in"', BODY)

    def test_page_basics(self):
        self.assertEqual(PAGE.count("<h1"), 1)
        self.assertIn("<title>Centre for Automation Technology | NIT Rourkela</title>", PAGE)
        self.assertIn('href="https://www.nitrkl.ac.in/CAT/"', PAGE)
        ids = re.findall(r'\bid="([^"]+)"', PAGE)
        self.assertEqual(len(ids), len(set(ids)))

    def test_written_page_is_current(self):
        with open(os.path.join(cat.SITE, "CAT", "index.html"), encoding="utf8") as f:
            self.assertEqual(f.read(), PAGE)


if __name__ == "__main__":
    unittest.main()
