"""Checks the Career Development Centre pages against the official copies.
Run from the repo root: python -m unittest discover tools/cdc"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdc  # noqa: E402

PAGES = {rel: cdc.page(rel) for rel, *_ in cdc.PAGES}


def body(rel):
    s = PAGES[rel]
    return s[s.index('id="ipBody"'):s.index("ip-foot")]


def in_order(test, text, order):
    at = [text.find(t) for t in order]
    test.assertNotIn(-1, at, [t for t, i in zip(order, at) if i < 0])
    test.assertEqual(at, sorted(at))


class About(unittest.TestCase):
    def test_official_order(self):
        in_order(self, body("/CDC/"), ["The Career Development Centre of National Institute of Technology, Rourkela, headed by",
                                       "pre-placement talks, written test, group discussion, interviews etc.",
                                       ">Head of Centre</h2>", "Surajit Das", "Professor", ">Office Address</h2>",
                                       "<b>Career Development Centre</b>", "Odisha, India, 769008", "0661-246-2180",
                                       "Fax 0661-246-4840", "placements@nitrkl.ac.in"])

    def test_links(self):
        b = body("/CDC/")
        self.assertEqual(re.findall(r'href="tel:([^"]+)"', b), ["+916612462684", "+919556425605", "+916612462180"])
        self.assertIn('<a href="/LS/~surajit/">Surajit Das</a>', b)  # our copy of his profile
        self.assertIn("Also on WhatsApp", b)


class ToOurRecruiters(unittest.TestCase):
    def test_official_order(self):
        in_order(self, body("/CDC/Message/"), [">From Director’s Desk</h2>", "it is my pleasure to welcome you to this beautiful campus",
                                               "We look forward to a warm and enduring relationship.",
                                               ">From Head’s (CDC) Desk</h2>", "conducting campus selection",
                                               "Expecting our interaction to grow over the years to come.",
                                               ">Facility Extended</h2>", "Conference Hall", "extend necessary hospitality"])

    def test_photos(self):
        self.assertEqual(re.findall(r'<img[^>]+src="([^"]+)"', body("/CDC/Message/")),
                         ["/media/assets/images/director-about.jpg.webp", "/media/docs/Faculty/Photo/1090924.jpg.webp"])


class AdministrativeStaff(unittest.TestCase):
    def test_people(self):
        b = body("/CDC/AdministrativeStaff/")
        in_order(self, b, ["Jogiya Dhanwar", "Superintendent [SG-II]", "Harihara Mohapatra", "Anil Kumar Pramanik",
                           "Office Attendant SG-II"])
        self.assertEqual(b.count('<li class="cx-pp">'), 3)
        self.assertEqual(re.findall(r'href="tel:([^"]+)"', b), ["+916612462300"])  # the stray prefix dropped
        self.assertEqual(cdc.phone("0661 246 0661-2462300"), "0661-2462300")
        self.assertNotIn("<img", b)  # official photos are the blank picture: initials instead


class ContactUs(unittest.TestCase):
    def test_official_order(self):
        b = body("/CDC/ContactUs/")
        in_order(self, b, [">Career Development Centre Contacts</h2>", "Surajit Das", "Professor &amp; HOC",
                           ">Faculty Coordinator</h2>", "Shrishailayya Mallikarjunayya Hiremath", "Binit Kumar", "Arun Kumar",
                           "Rachna Sehrawat", "Kumud Kant Mehta", "Manas Kumar Bera", ">Placement Co-ordinators</h2>",
                           "lists no placement co-ordinators"])
        self.assertEqual(b.count('<li class="cx-pp">'), 7)

    def test_mobile_icon_designations_stay_designations(self):
        b = body("/CDC/ContactUs/")
        self.assertNotIn("tel:+91Associate", b)
        self.assertIn('href="tel:+919438503621"', b)


class Statistics(unittest.TestCase):
    YEARS = ["2024-25", "2023-24", "2022-23", "2021-22", "2020-21", "2019-20", "2018-19", "2017-18"]
    TOTALS = [1290, 1335, 1554, 1310, 925, 909, 988, 1016]

    def test_year_list(self):
        b = body("/CDC/Statistics/")
        self.assertEqual(re.findall(r'href="/CDC/PlacementStatistics/\?id=([^"]+)"', b), self.YEARS)
        self.assertEqual([int(n) for n in re.findall(r"(\d+) job offers", b)], self.TOTALS)

    def test_yearly_page_has_every_year_first_shown(self):
        b = body("/CDC/PlacementStatistics/")
        self.assertEqual(re.findall(r'data-year="([^"]+)"', b), self.YEARS)
        self.assertEqual(b.count('class="cdc-year"'), 8)
        self.assertEqual(b.count('class="cdc-year" id="cdcYear0" aria-labelledby="cdcY0">'), 1)  # newest shown
        self.assertEqual(b.count(" hidden>"), 7)
        self.assertIn('data-dp-query="id"', b)

    def test_official_figures_and_totals(self):
        st = cdc.year_stats("2024-25")
        self.assertEqual(st["programmes"][0][:3], ("B.Tech.", 783, 875))
        self.assertEqual(st["programmes"][0][3][0], ("Biotechnology and Medical Engineering", 31, 33))
        self.assertEqual((st["total"], st["sector_total"]), (1290, 1290))
        self.assertEqual(cdc.year_stats("2017-18")["sector_total"], 1015)  # as officially printed, not recomputed
        b = body("/CDC/PlacementStatistics/")
        self.assertIn('<th scope="row">Software IT</th><td class="cx-n">258</td><td class="cx-n">271', b)

    def test_tables_have_captions_and_scopes(self):
        b = body("/CDC/PlacementStatistics/")
        self.assertEqual(b.count("<table"), b.count("<caption>"))
        self.assertEqual(b.count("<table"), 8 * 2 + sum(len(cdc.year_stats(y)["programmes"]) for y in self.YEARS))


class AllPages(unittest.TestCase):
    def test_basics(self):
        for rel, title, *_ in cdc.PAGES:
            s = PAGES[rel]
            self.assertEqual(s.count("<h1"), 1, rel)
            self.assertIn("<title>%s | NIT Rourkela</title>" % title, s)
            self.assertIn('href="https://www.nitrkl.ac.in%s"' % rel, s)
            self.assertIn("--ip-hero:url('%s')" % cdc.HERO, s)
            ids = re.findall(r'\bid="([^"]+)"', s)
            self.assertEqual(len(ids), len(set(ids)), rel)

    def test_breadcrumbs_match_the_official_ones(self):
        for rel, title, *_ in cdc.PAGES:
            self.assertIn('<li><a href="/">Home</a></li><li>Academic</li><li>Career Development Centre</li>'
                          '<li aria-current="page">%s</li>' % title, PAGES[rel], rel)

    def test_photos_are_local(self):
        for rel in PAGES:
            for src in re.findall(r'<img[^>]+src="([^"]+)"', body(rel)):
                self.assertTrue(os.path.exists(os.path.join(cdc.SITE, src.lstrip("/"))), src)

    def test_brochure_is_left_alone(self):
        self.assertNotIn("/CDC/Brochure/", [r for r, *_ in cdc.PAGES])

    def test_written_pages_are_current(self):
        for rel, s in PAGES.items():
            with open(os.path.join(cdc.SITE, rel.strip("/"), "index.html"), encoding="utf8") as f:
                self.assertEqual(f.read(), s, rel)


if __name__ == "__main__":
    unittest.main()
