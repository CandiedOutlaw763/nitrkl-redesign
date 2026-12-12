"""Checks the Centres of Research pages built from the shared centre template against the official copies.
Run from the repo root: python -m unittest discover tools/cor -p "test_centre.py" """
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import centre  # noqa: E402


def body(name):
    s = centre.page(name)
    return s[s.index('id="ipBody"'):s.index("ip-foot")]


def in_order(test, b, order):
    """Each text appears after the one before it."""
    at = 0
    for t in order:
        i = b.find(t, at)
        test.assertNotEqual(i, -1, "%r not found after position %d" % (t, at))
        at = i + len(t)


class Bioinformatics(unittest.TestCase):
    B = body("BIC")

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Centre For Bioinformatics and Computational Biology",
            "funded by the Department of Biotechnology-Ministry of Science &amp; Technology-Government of India",
            "to define novel therapeutics.", ">Research Focus</h2>", "<li>Big Data Analysis</li>",
            "<li>Computer-Aided Drug Designing</li>", ">Principal Investigator and Coordinator</h2>", "Mukesh Kumar Gupta",
            ">Co-Principal Investigators &amp; Co-Coordinators</h2>", "Pankaj Kumar Sa", "Sambit Bakshi"])

    def test_people(self):
        self.assertEqual(self.B.count('<li class="cx-pp">'), 3)
        self.assertEqual(self.B.count('<ul class="cx-people cx-people--lead">'), 1)
        # the official card lists the PI's number twice; kept as official
        self.assertEqual(re.findall(r'href="tel:([^"]+)"', self.B), ["+916612462294"] * 2 + ["+916612462362", "+916612462371"])
        self.assertIn('href="mailto:PankajKSa@nitrkl.ac.in"', self.B)
        self.assertIn('<ul class="cor-tags">', self.B)
        self.assertEqual(len(re.findall(r"<li>", self.B[self.B.index("cor-tags"):])), 5)


class ComputerVision(unittest.TestCase):
    B = body("CVPR")

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Computer Vision &amp; Pattern Recognition", "Image has become convenient input",
            "integrating the developed methods with real world applications.", ">Research Focus</h2>",
            "<li>Visual Surveillance</li>", "<li>Action, Event, and Emotion Recognition</li>", "<li>Video Summarization</li>",
            "<li>Semantic Scene Segmentation</li>", ">Activities</h2>", "sponsored by SERB, Sept 2014 - Sept 2016.",
            "[ICACNI]", ">Datasets</h2>", 'available here. <a href="https://website.nitrkl.ac.in/CS/Datasets.aspx">View Datasets</a>',
            ">Principal Investigator and Coordinator</h2>", "Banshidhar Majhi",
            ">Co-Principal Investigators &amp; Co-Coordinators</h2>", "Samit Ari", "Bibhuti Bhusan Biswal", "Sambit Bakshi"])

    def test_counts(self):
        # the official two-column Research Focus becomes one row of 9 tags
        tags = self.B[self.B.index('<ul class="cor-tags">'):]
        self.assertEqual(len(re.findall(r"<li>", tags[:tags.index("</ul>")])), 9)
        self.assertEqual(self.B.count('<li class="cx-pp">'), 14)
        self.assertEqual(len(re.findall(r'href="tel:', self.B)), 15)  # the PI's number twice, as official


class TribalStudies(unittest.TestCase):
    B = body("CETS")

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Centre of Excellence for Tribal Studies", "declared as a Centre of Excellence for Tribal Studies",
            "Some of the criteria for selection of Centres of Excellence are:</p>",
            "<li>Excellent application-oriented research background of the Department.</li>",
            "<li>Appropriate networking with similar institutions.</li>", "sanctioned Rs. 1, 31, 66000/-",
            "betterment of the tribal communities of our country.</p>", ">Research Focus</h2>", "<li>Health and Education</li>",
            "<li>Impact of Tribal Sub-Plan Schemes on Tribal Communities</li>", ">Principal Investigator and Coordinator</h2>",
            "Seemita Mohanty", ">Co-Principal Investigators &amp; Co-Coordinators</h2>", "Ramakrishna Biswal",
            "Narayan Sethi", "Jalandhar Pradhan"])

    def test_counts(self):
        tags = self.B[self.B.index('<ul class="cor-tags">'):]
        self.assertEqual(len(re.findall(r"<li>", tags[:tags.index("</ul>")])), 8)
        self.assertEqual(self.B.count('<li class="cx-pp">'), 4)
        self.assertEqual(len(re.findall(r'href="tel:', self.B)), 3)  # the official PI card has no phone


class Shared(unittest.TestCase):
    def test_photos_are_local(self):
        for name in centre.CENTRES:
            for src in re.findall(r'<img[^>]+src="([^"]+)"', body(name)):
                self.assertTrue(os.path.exists(os.path.join(centre.SITE, src.lstrip("/"))), (name, src))

    def test_page_basics(self):
        for name, (title, *_rest) in centre.CENTRES.items():
            s = centre.page(name)
            self.assertEqual(s.count("<h1"), 1, name)
            self.assertIn("<title>%s | NIT Rourkela</title>" % centre.esc(title), s)
            self.assertIn('href="https://www.nitrkl.ac.in/Academic/%s/"' % name, s)
            ids = re.findall(r'\bid="([^"]+)"', s)
            self.assertEqual(len(ids), len(set(ids)), name)
            hs = [int(x) for x in re.findall(r"<h([2-6])", body(name))]
            self.assertTrue(all(b <= a + 1 for a, b in zip([1] + hs, hs)), name)

    def test_written_pages_are_current(self):
        for name in centre.CENTRES:
            with open(os.path.join(centre.SITE, "Academic", name, "index.html"), encoding="utf8") as f:
                self.assertEqual(f.read(), centre.page(name), name)


if __name__ == "__main__":
    unittest.main()
