"""Checks the two ANRF - PAIR SAHEE Consortium pages against the official copies.
Run from the repo root: python -m unittest discover tools/cor -p "test_pair.py" """
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pair  # noqa: E402

PAGES = pair.pages()


def body(rel):
    s = PAGES[rel]
    return s[s.index('id="ipBody"'):s.index("ip-foot")]


MAIN, CONC = body(pair.MAIN), body(pair.CONC)


def in_order(test, b, order):
    """Each text appears after the one before it."""
    at = 0
    for t in order:
        i = b.find(t, at)
        test.assertNotEqual(i, -1, "%r not found after position %d" % (t, at))
        at = i + len(t)


class Consortium(unittest.TestCase):
    def test_official_text_in_official_order(self):
        in_order(self, MAIN, [
            "Consortium of Technologies for Sustainable Agriculture, Health, Energy and Environment",
            "<b>07</b><span>Partner Institutions</span>", ">Advancing Research Through Partnership</h2>",
            "serves as the hub institution for a network of seven partner institutions",
            ">Four Themes, One Sustainable Vision</h2>", "Sustainable Agriculture", "Healthcare &amp; Medical Technologies",
            "Energy Technologies", "Environmental Sustainability", "Innovative Solid Waste Management",
            ">One Hub. Seven Spokes.</h2>", "Hub Institution", "Sambalpur University", "Fakir Mohan University",
            ">Leadership &amp; Research Governance</h2>", "Swadesh Kumar Pratihar", "Himanshu Bhushan Sahu",
            "Pankaj Kumar Sa", "Sk. Md. Equeenuddin", ">Spoke Principal Investigators &amp; Co-Leadership</h2>",
            "Amaresh Mishra", "Prakash Chandra Mishra", "ANRF + NIT Rourkela Research Impact Conclave 2026"])

    def test_counts(self):
        self.assertEqual(MAIN.count('<li class="pr-theme '), 4)
        self.assertEqual(MAIN.count('<li class="pr-inst pr-inst--hub">'), 1)
        self.assertEqual(MAIN.count('<li class="pr-inst">'), 7)
        self.assertEqual(MAIN.count('<li class="pr-lead">'), 2)
        self.assertEqual(MAIN.count('<li class="pr-tl '), 4)
        # theme leads and deputies as official: 2 + 2 + 3 + 2 (Himanshu Bhushan Sahu also leads theme 4; kept)
        self.assertEqual(MAIN.count('<li class="pr-tp">'), 9)
        self.assertEqual(MAIN.count('<li class="pr-pi">'), 7)

    def test_links(self):
        # NIT Rourkela profiles open our copies; the spoke institutions and their people go to their own sites
        self.assertIn('href="/CR/~skpratihar/"', MAIN)
        self.assertIn('href="/ER/~equeen/"', MAIN)
        self.assertNotIn('href="https://www.nitrkl.ac.in/CR/', MAIN)
        self.assertIn('href="https://fmuniversity.nic.in/facultyalldetails?faculty_id=49"', MAIN)
        self.assertEqual(MAIN.count("(external site)"), 8 + 7)
        self.assertEqual(MAIN.count('href="%s"' % pair.CONC), 2)
        # every link that leaves the institute's sites asks first (GIGW 5.4.4); nitrkl.ac.in links do not
        self.assertEqual(MAIN.count('class="pr-ext outside-link"'), 14)
        self.assertIn('class="pr-ext" href="https://www.nitrkl.ac.in/"', MAIN)

    def test_photos(self):
        srcs = re.findall(r'<img[^>]+src="([^"]+)"', MAIN)
        self.assertEqual(len([s for s in srcs if "/faculty/" in s]), 2 + 9 + 6)  # Ashish Ghosh's photo is on another site
        self.assertIn('<span class="pr-face pr-face-i" aria-hidden="true">AG</span>', MAIN)


class Conclave(unittest.TestCase):
    def test_official_text_in_official_order(self):
        in_order(self, CONC, [
            "Synergy for Sustainability", "15–16 October 2026", ">A platform for research, innovation, connect, collaborate &amp; impact</h2>",
            "SARAL AI Hands-on Session", ">Best Poster Awards</h2>", "Final jury decisions will be binding.", "<b>Inspire</b>",
            ">Themes for impact</h2>", "AI-driven animal welfare", ">A joint initiative of two premier institutions</h2>",
            "Anusandhan National Research Foundation", ">Conclave Speakers</h2>", "Dr. Shivkumar Kalyanaraman",
            "Pradeep Kumar Behera", ">Two days of research and dialogue.</h2>", "Registration", "Closing Ceremony",
            ">Venue &amp; accommodation</h2>",
            "769008", "first come first serve basis", ">Frequently asked questions.</h2>", "Who can participate?",
            ">Get in Touch</h2>", '"mailto:pair@nitrkl.ac.in"'])

    def test_schedule(self):
        self.assertEqual(CONC.count('<table class="cx-t cx-t--text pr-sched">'), 2)
        self.assertEqual(CONC.count("<caption>"), 2)
        self.assertEqual(len(re.findall(r'<tr><th scope="row"', CONC)), 16)
        self.assertIn("<td>Session VII</td>", CONC)
        self.assertIn('<span class="pr-s-note">(Best Poster Award)</span>', CONC)
        self.assertEqual(CONC.count("Speaker: Dipak Khule"), 1)

    def test_people_and_documents(self):
        self.assertEqual(CONC.count('<li class="pr-sp">'), 6)
        self.assertEqual(len(re.findall(r'href="https://www\.nitrkl\.ac\.in/PAIR/Conclave2026/assets/[^"]+\.pdf"', CONC)), 5)
        self.assertEqual(CONC.count("https://www.google.com/maps/search/?api=1&amp;query="), 4)
        # every download says its format and size (GIGW 5.1.6)
        self.assertEqual(re.findall(r'class="pr-doc-m">\(([^)]+)\)', CONC),
                         ["PDF, 48 KB"] * 4 + ["PDF, 832 KB", "JPG, 7.7 MB"])
        self.assertNotIn('href="https://guesthouse.nitrkl.ac.in/" class', CONC)
        self.assertIn('class="pr-inl" href="https://guesthouse.nitrkl.ac.in/"', CONC)

    def test_marked_as_a_past_event(self):
        """GIGW 5.1.8: the Conclave (15-16 October 2026) is over, so the page is kept as a record, says so,
        and no longer asks anyone to register."""
        self.assertIn('<p class="pr-past">This event was held on 15–16 October 2026.</p>', CONC)
        for gone in ("Register Now", "Open Registration Form", "docs.google.com/forms", 'id="prReg"', 'href="#prReg"',
                     "Be part of the conversation.", "How can I register?", "Registration Form"):
            self.assertNotIn(gone, CONC)
        self.assertIn('href="#prProg">View Programme</a>', CONC)
        self.assertIn('<span class="pr-eyebrow">Past Event</span>', MAIN)
        self.assertNotIn("Featured Event", MAIN)

    def test_nothing_moves(self):
        for t in ("<video", "<iframe", "countdown", "autoplay"):
            self.assertNotIn(t, PAGES[pair.CONC])


class Both(unittest.TestCase):
    def test_photos_are_local(self):
        for b in (MAIN, CONC):
            for src in re.findall(r'<img[^>]+src="([^"]+)"', b):
                self.assertTrue(os.path.exists(os.path.join(pair.SITE, src.lstrip("/"))), src)

    def test_page_basics(self):
        for rel, title in ((pair.MAIN, "ANRF - PAIR SAHEE Consortium"), (pair.CONC, "Research Impact Conclave 2026")):
            s = PAGES[rel]
            self.assertEqual(s.count("<h1"), 1)
            self.assertIn("<title>%s | NIT Rourkela</title>" % title, s)
            ids = re.findall(r'\bid="([^"]+)"', s)
            self.assertEqual(len(ids), len(set(ids)), rel)
            b = body(rel)
            hs = [int(x) for x in re.findall(r"<h([2-6])", b)]
            self.assertTrue(all(b2 <= a + 1 for a, b2 in zip([1] + hs, hs)), rel)

    def test_written_pages_are_current(self):
        for rel, s in PAGES.items():
            with open(os.path.join(pair.SITE, rel.strip("/"), "index.html"), encoding="utf8") as f:
                self.assertEqual(f.read(), s, rel)


if __name__ == "__main__":
    unittest.main()
