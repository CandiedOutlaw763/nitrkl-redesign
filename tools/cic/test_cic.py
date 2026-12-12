"""Checks the Computer and Informatics Centre pages against the official copies.
Run from the repo root: python -m unittest discover tools/cic"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cic  # noqa: E402

PAGES = {rel: cic.page(rel) for rel, *_ in cic.PAGES}


def body(rel):
    s = PAGES[rel]
    return s[s.index('id="ipBody"'):s.index("ip-foot")]


def in_order(test, text, order):
    at = [text.find(t) for t in order]
    test.assertNotIn(-1, at, [t for t, i in zip(order, at) if i < 0])
    test.assertEqual(at, sorted(at))


class About(unittest.TestCase):
    def test_text_forms_and_sections(self):
        b = body("/CIC/")
        in_order(self, b, ["The institute computer centre is equipped with most modern", "Antivirus server, etc.",
                           ">Forms</h2>", "Download User Account request form", "Download HPC Account Request Form",
                           "Download workshop / conference booking form", "Download Form for setting Internet port",
                           ">The Centre</h2>"])
        self.assertIn('href="https://www.nitrkl.ac.in/docs/CC/User%20Account%20request%20form.pdf"', b)
        self.assertEqual(re.findall(r'<a href="(/CIC/[A-Za-z]+/)"', b), [r for r, _, _ in cic.SECTIONS])


class Pages(unittest.TestCase):
    def test_infrastructure_keeps_every_official_line(self):
        b = body("/CIC/Infrastructure/")
        self.assertEqual(b.count("<li>"), 16)
        self.assertEqual(b.count("<li>Storage Area network (SAN) with 100TB storage.</li>"), 2)  # as officially listed
        self.assertNotIn("<h2", b)

    def test_hpc_quantities(self):
        items = cic.hpc_items()
        self.assertEqual([i[1] for i in items][:4], ["HPC (4 Teraflops)", "HPC (36 Teraflops)", "Servers", "Storage"])
        self.assertEqual(len(items), 14)
        self.assertEqual(items[0][2][1], ("Compute Node (Intel Xeon 2.0 GHz, two CPU 16 cores, 64GB)", 32))
        self.assertEqual(items[4][2], [("SAN Switch (48 ports) – CISCO MDS 9148 multilayer fabric switch", 2)])
        self.assertEqual(items[5][2][0], ("Extreme Networks Summit X460-G2-24t-10GE4", 3))  # written {3}, no spaces
        self.assertIn("Library Server: Dspace, Koha", body("/CIC/HPC/"))

    def test_network_nesting_and_text(self):
        b = body("/CIC/Network/")
        in_order(self, b, ["campus-wide Network infrastructure", "more than 17000 nodes", "Internet connectivity:",
                           "<li>Vodafone Idea – 2Gbps</li>", "<b>ISP Link Load Balancer:</b> Two number of ARRAY",
                           '<ul class="dp-list cic-list cic-cols"><li><b>Firewall &amp; Policy Based Routing</b>',
                           "<b>L3 Core Switch-1 no.</b><br/>Make: Extreme<br/>Model: Black Diamond X8 (BD X8)",
                           "Extreme AP 460i (outdoor)"])
        self.assertNotIn("<h2", b)

    def test_data_centre(self):
        b = body("/CIC/DataCentre/")
        in_order(self, b, ["Computer center provides the following facilities:-", '<a href="https://softwarevault.nitrkl.ac.in/">'
                           "Software Vault</a>", "<li>MATLAB</li>", "<li>Extreme WingS</li>"])
        self.assertEqual(b.count("cic-cols"), 2)

    def test_laboratory(self):
        b = body("/CIC/Laboratory/")
        self.assertIn("<li><b>9</b><span>laboratories</span></li><li><b>607</b><span>PCs</span></li>"
                      "<li><b>12</b><span>projectors</span></li>", b)
        self.assertEqual(re.findall(r'<th scope="row">([^<]*)', b), ["108", "109", "110", "208", "209", "210", "310", "308",
                                                                    "309", ""])
        self.assertIn("<td>Vertiv UPS 40 KVA</td><td class=\"cx-n\">4</td>", b)
        self.assertIn("<td>Thin client</td><td>—</td><td class=\"cx-n\">164</td>", b)

    def test_fms(self):
        b = body("/CIC/FMS/")
        in_order(self, b, ["Smart Planet IT Solutions Pvt. Ltd.", "Mr. Kailash Swain", "Black Box Ltd.", "Mr. Dilip Panda",
                           "Hepta Infotech", "Mr. Swadheen Swadesh"])

    def test_team(self):
        b = body("/CIC/Team/")
        in_order(self, b, [">Head of Centre</h2>", "Manmath Narayan Sahoo", "Associate Professor &amp; HOC",
                           ">Officers</h2>", "Snehasish Parhi", "Senior Scientific Officer", ">Technical Assistants</h2>",
                           "Shibasankar Dandapat", "Assistant [SG-I]"])
        self.assertEqual(re.findall(r'href="tel:([^"]+)"', b), ["+916612462364", "+916612462672", "+916612462066"])
        self.assertIn(">0661-2462672</a>", b)  # officially "0661 246 0661-2462672": the stray prefix dropped


class AllPages(unittest.TestCase):
    def test_basics(self):
        for rel, title, *_ in cic.PAGES:
            s = PAGES[rel]
            self.assertEqual(s.count("<h1"), 1, rel)
            self.assertIn("<title>%s | NIT Rourkela</title>" % title, s)
            self.assertIn('href="https://www.nitrkl.ac.in%s"' % rel, s)
            self.assertIn("--ip-hero:url('%s')" % cic.HERO, s)
            ids = re.findall(r'\bid="([^"]+)"', s)
            self.assertEqual(len(ids), len(set(ids)), rel)
            self.assertEqual(body(rel).count("<table"), body(rel).count("<caption>"), rel)

    def test_photos_are_local(self):
        for rel in PAGES:
            for src in re.findall(r'<img[^>]+src="([^"]+)"', body(rel)):
                self.assertTrue(os.path.exists(os.path.join(cic.SITE, src.lstrip("/"))), src)

    def test_written_pages_are_current(self):
        for rel, s in PAGES.items():
            with open(os.path.join(cic.SITE, rel.strip("/"), "index.html"), encoding="utf8") as f:
                self.assertEqual(f.read(), s, rel)


if __name__ == "__main__":
    unittest.main()
