"""Checks for the shared polish layer (campus photo header, fade-in on every scroll, hover lift) on our own sections.
Run from the repo root: python -m unittest discover tools/polish"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")

import apply  # noqa: E402

CSS = '<link href="/assets/site/polish.css" rel="stylesheet"/>'
JS = '<script src="/assets/site/polish.js" defer></script>'


def read(rel):
    with open(os.path.join(SITE, rel.strip("/"), "index.html"), encoding="utf8") as f:
        return f.read()


class Polish(unittest.TestCase):
    def test_targets_are_our_section_pages_only(self):
        t = apply.targets()
        self.assertEqual(len(t), 64)
        for rel in ("/AIIR/Transcript/", "/TIIR/", "/HPCRkl/", "/Resources/IndustrialConsultancy/", "/Research/Seminars/",
                    "/CIPR/", "/FacultyStaff/Faculty/", "/SRICCE/", "/PurchaseSection/", "/Career/"):
            self.assertIn(rel, t)
        for rel in t:
            self.assertNotIn("~", rel)
            self.assertTrue(os.path.exists(os.path.join(SITE, rel.strip("/"), "index.html")), rel)

    def test_link_and_script_added_once_before_head_ends(self):
        page = "<html><head><link href=\"/assets/site/inner.css\" rel=\"stylesheet\"/>\n</head><body></body></html>"
        once = apply.polish_html(page)
        self.assertEqual(once.count(CSS), 1)
        self.assertEqual(once.count(JS), 1)
        self.assertLess(once.index(CSS), once.index("</head>"))
        self.assertEqual(apply.polish_html(once), once)

    def test_every_target_page_has_the_layer(self):
        for rel in apply.targets():
            page = read(rel)
            self.assertEqual(page.count(CSS), 1, rel)
            self.assertEqual(page.count(JS), 1, rel)
            self.assertRegex(page, r"--ip-hero:url\('[^']+'\)", rel)

    def test_other_pages_are_untouched(self):
        for rel in ("/Institute/AboutNITR/", "/Academic/Admission/", "/CSE/~bmajhi/", "/"):
            path = os.path.join(SITE, rel.strip("/"), "index.html")
            if os.path.exists(path):
                self.assertNotIn("polish.css", read(rel), rel)

    def test_polish_css_uses_dbim_colours_only(self):
        with open(os.path.join(SITE, "assets", "site", "polish.css"), encoding="utf8") as f:
            css = f.read()
        allowed = {"#771d1d", "#a72626", "#d75151", "#faaaaa", "#fcdada", "#ffffff", "#ebeaea", "#150202", "#c6c6c6", "#8e8e8e", "#606060"}
        self.assertLessEqual(set(c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", css)), allowed)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("@media print", css)


if __name__ == "__main__":
    unittest.main()
