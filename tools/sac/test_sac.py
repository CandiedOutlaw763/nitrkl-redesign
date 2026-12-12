"""Checks the Student Activity Centre pages against the official copies.
Run from the repo root: python -m unittest discover tools/sac"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sac  # noqa: E402

PAGES = {rel: sac.page(rel) for rel, *_ in sac.PAGES}


def body(rel):
    s = PAGES[rel]
    return s[s.index('id="ipBody"'):s.index("ip-foot")]


def in_order(test, text, order):
    at = [text.find(t) for t in order]
    test.assertNotIn(-1, at, [t for t, i in zip(order, at) if i < 0])
    test.assertEqual(at, sorted(at))


class About(unittest.TestCase):
    def test_official_order(self):
        in_order(self, body("/SAC/"), ["Along with academic excellence, NIT Rourkela promotes extra-curricular activities",
                                       "serve students, faculty, staff, alumni, and guests.", ">The Four Societies</h2>",
                                       "Technical Society", "Games and Sports Society", "Film and Music Society",
                                       "Literary and Cultural Society", ">President SAC</h2>", "Dillip Kumar Pradhan",
                                       ">Office Address</h2>", "<b>Student Activity Center</b>",
                                       "<span>National Institute of Technology Rourkela</span><span>Odisha - 769008</span>",
                                       "0661-246-2160", "sac@nitrkl.ac.in"])

    def test_society_tiles_link_our_pages(self):
        self.assertEqual(re.findall(r'<li><a href="(/SAC/[A-Z]+/)"><i', body("/SAC/")),
                         ["/SAC/TE/", "/SAC/GS/", "/SAC/FM/", "/SAC/LC/"])
        self.assertEqual(re.findall(r'href="tel:([^"]+)"', body("/SAC/")), ["+916612462729", "+916612462160"])


class Societies(unittest.TestCase):
    def test_games_and_sports_in_official_order(self):
        in_order(self, body("/SAC/GS/"), ["Physical Education and Sports is", ">Objectives</h2>",
                                          "To encourage the students to participate in games and sports activities.",
                                          ">Activities</h2>", "equipped fitness centre",
                                          ">The Society conducts various activities like</h2>",
                                          "Organizing tournaments in various games for Teaching and Non-Teaching Staff.",
                                          ">Clubs</h2>", ">Vice President</h2>", "Mohd Khalid Gul", "Aditya Kumar Das"])
        self.assertEqual(body("/SAC/GS/").count('<ul class="dp-list">'), 2)

    def test_official_duplicate_is_kept(self):
        self.assertEqual(body("/SAC/GS/").count("<b class=\"cx-pp-n\">Aditya Kumar Das</b>"), 2)

    def test_vice_presidents(self):
        want = {"/SAC/TE/": ["Dibyakanta Seth", "Jogesh Chandra Dash"], "/SAC/FM/": ["Sivaraman J.", "Anupam Mishra"],
                "/SAC/LC/": ["Prateek Khatri", "Adyasha Swayamsiddha Amanta"]}
        for rel, names in want.items():
            self.assertEqual(re.findall(r'<b class="cx-pp-n">(.*?)</b>', body(rel)), names, rel)
        self.assertEqual(re.findall(r'href="tel:([^"]+)"', body("/SAC/FM/")), ["+916612462290"])

    def test_text(self):
        self.assertIn("with eighteen Satellite Clubs under its auspices", body("/SAC/TE/"))
        in_order(self, body("/SAC/LC/"), ["India has a long history in the performing arts.", "organizes the NITRUTSAV every spring",
                                          "Celebrity NITE every year"])
        self.assertIn("conducting a weeklong film festival once in a year", body("/SAC/FM/"))

    def test_empty_official_lists_say_so(self):
        for rel, *_ in sac.SOCIETIES:
            self.assertIn("The official page lists no clubs at present.", body(rel))
        self.assertIn("The official page lists no events at present.", body("/SAC/Events/"))


class AllPages(unittest.TestCase):
    def test_basics(self):
        for rel, title, *_ in sac.PAGES:
            s = PAGES[rel]
            self.assertEqual(s.count("<h1"), 1, rel)
            self.assertIn("<title>%s | NIT Rourkela</title>" % title, s)
            self.assertIn('href="https://www.nitrkl.ac.in%s"' % rel, s)
            self.assertIn("--ip-hero:url('%s')" % sac.HERO, s)

    def test_photos_are_local(self):
        for rel in PAGES:
            for src in re.findall(r'<img[^>]+src="([^"]+)"', body(rel)):
                self.assertTrue(os.path.exists(os.path.join(sac.SITE, src.lstrip("/"))), src)

    def test_management_is_left_alone(self):
        self.assertNotIn("/SAC/Management/", [r for r, *_ in sac.PAGES])

    def test_written_pages_are_current(self):
        for rel, s in PAGES.items():
            with open(os.path.join(sac.SITE, rel.strip("/"), "index.html"), encoding="utf8") as f:
                self.assertEqual(f.read(), s, rel)


if __name__ == "__main__":
    unittest.main()
