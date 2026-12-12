"""Checks the Centre for Extra Academic Activity page against the official copy.
Run from the repo root: python -m unittest discover tools/eaa"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eaa  # noqa: E402

PAGE = eaa.page()
BODY = PAGE[PAGE.index('id="ipBody"'):PAGE.index("ip-foot")]


class CentreForExtraAcademicActivity(unittest.TestCase):
    def test_official_text_in_official_order(self):
        order = ["Extra academic activities play a crucial role in both personal and professional growth",
                 "can open doors to career opportunities and lasting relationships.",
                 "Value-added courses are essential for enhancing both personal and professional development",
                 "fostering a mind-set of continuous improvement.",
                 ">Head of Centre</h2>", "Ramesh Kumar Mohapatra", "Associate Professor &amp; HOC",
                 ">Office Address</h2>", "<b>Centre for Extra Academic Activity</b>",
                 "National Institute of Technology Rourkela", "Odisha, India, 769008", "chairmaneaa@nitrkl.ac.in"]
        at = [BODY.find(t) for t in order]
        self.assertNotIn(-1, at, [t for t, i in zip(order, at) if i < 0])
        self.assertEqual(at, sorted(at))

    def test_card_headings_come_from_the_official_bold_words(self):
        self.assertIn(">Extra Academic Activities</h2>", BODY)
        self.assertIn(">Value-Added Courses</h2>", BODY)

    def test_tags_are_the_ones_the_official_text_names(self):
        tags = re.findall(r'<li class="eaa-tag">(.*?)</li>', BODY)
        self.assertEqual(tags, ["NCC", "Physical Education", "Yoga", "NSS or volunteer work",
                                "data science", "digital marketing", "project management"])

    def test_phone_and_mail_links(self):
        self.assertEqual(re.findall(r'href="tel:([^"]+)"', BODY), ["+916612462366", "+916612462366"])
        self.assertEqual(re.findall(r'href="mailto:([^"]+)"', BODY),
                         ["mohapatrark@nitrkl.ac.in", "chairmaneaa@nitrkl.ac.in"])
        self.assertIn(">0661-246-2366</a>", BODY)  # the office number as officially written

    def test_photos_are_local_and_tracked(self):
        srcs = re.findall(r'<img[^>]+src="([^"]+)"', BODY)
        self.assertEqual(srcs, ["/media/docs/Faculty/Photo/1110954.jpg.webp"])
        for src in srcs:
            self.assertTrue(os.path.exists(os.path.join(eaa.SITE, src.lstrip("/"))), src)
        self.assertIn("--ip-hero:url('%s')" % eaa.HERO, PAGE)

    def test_page_basics(self):
        self.assertEqual(PAGE.count("<h1"), 1)
        self.assertIn("<title>Centre for Extra Academic Activity | NIT Rourkela</title>", PAGE)
        self.assertIn('href="https://www.nitrkl.ac.in/EAA/"', PAGE)
        ids = re.findall(r'\bid="([^"]+)"', PAGE)
        self.assertEqual(len(ids), len(set(ids)))

    def test_written_page_is_current(self):
        with open(os.path.join(eaa.SITE, "EAA", "index.html"), encoding="utf8") as f:
            self.assertEqual(f.read(), PAGE)


if __name__ == "__main__":
    unittest.main()
