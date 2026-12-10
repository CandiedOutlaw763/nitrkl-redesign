"""Checks for the Academic Programmes pages (Undergraduate, Postgraduate, Research).
Run from the repo root: python -m unittest discover tools/programmes"""
import html as H
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")

import programmes  # noqa: E402

PAGES = programmes.all_pages()
UG, PG, RES = (PAGES["/Academic/%s/" % p] for p in ("UGProgramme", "PGProgramme", "ResearchProgramme"))


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        return f.read()


def words(s):
    """Visible text of some html as one normalised string."""
    s = re.sub(r"<!--.*?-->|<script.*?</script>|<template.*?</template>", " ", s, flags=re.S)
    s = H.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s).strip()


def body(page):
    a = page.index('<div class="ip-body" id="ipBody">')
    return page[a:page.index('<div class="ip-wrap ip-foot">')]


def groups(page):
    return re.findall(r'<details class="cx-tile cx-prog"[^>]*><summary><span class="cx-tile-t">([^<]*)</span>', page)


class Programmes(unittest.TestCase):
    def test_three_pages(self):
        self.assertEqual(sorted(PAGES), ["/Academic/PGProgramme/", "/Academic/ResearchProgramme/", "/Academic/UGProgramme/"])
        self.assertIn("<title>Undergraduate Programme | NIT Rourkela</title>", UG)
        self.assertIn("<title>Postgraduate Programme | NIT Rourkela</title>", PG)
        self.assertIn("<title>Research Programme | NIT Rourkela</title>", RES)

    def test_programme_groups_in_official_order(self):
        self.assertEqual(groups(UG), ["B.Tech.", "B.Arch.", "Integrated M.Sc.", "B.Tech. M.Tech Dual Degree"])
        self.assertEqual(groups(PG), ["M.Tech.", "MBA", "MA", "M.Sc.", "Executive MBA", "Part-Time M.Tech.", "MURP"])
        self.assertEqual(groups(RES), ["Ph.D.", "M.Tech.(Res)", "Post.Doc.", "Executive Ph.D."])

    def test_every_official_row_is_kept_in_order(self):
        for name, page in (("UGProgramme", UG), ("PGProgramme", PG), ("ResearchProgramme", RES)):
            progs = re.sub(r'<table class="table table-bordered datatable">.*?</table>', "", official(name), flags=re.S)
            src = re.findall(r"<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>", progs, flags=re.S)
            got = re.findall(r'<tr><th scope="row">(.*?)</th><td>(.*?)</td>', page)
            self.assertEqual([(words(a), words(b)) for a, b in got], [(words(a), words(b)) for a, b in src], name)
            self.assertGreater(len(got), 20, name)

    def test_all_official_text_is_on_the_page(self):
        for name, page in (("UGProgramme", UG), ("PGProgramme", PG), ("ResearchProgramme", RES)):
            text = words(body(page))
            for piece in re.split(r"<[^>]+>", official(name)):
                piece = re.sub(r"\s+", " ", H.unescape(piece)).strip(" :")
                if len(piece) > 2 and piece not in ("View",):
                    self.assertIn(piece, text, name)

    def test_syllabus_links_go_straight_to_the_curriculum_pages(self):
        with open(os.path.join(SITE, "_q", "curriculum", "programmes.json"), encoding="utf8") as f:
            slug = {p[0]: p[1] for p in json.load(f)}
        for name, page in (("UGProgramme", UG), ("PGProgramme", PG)):
            ids = [int(i) for i in re.findall(r'href="/Academic/Curriculum/\?id=(\d+)"', official(name))]
            links = re.findall(r'<a class="cx-syl" href="([^"]*)"', page)
            self.assertEqual(links, ["/Academic/Curriculum/%s/" % slug[i] if i in slug else "/Academic/Curriculum/?id=%d" % i for i in ids])
            for href in links:
                self.assertTrue(os.path.exists(os.path.join(SITE, href.strip("/").split("?")[0], "index.html")), href)
        self.assertNotIn('class="cx-syl"', RES)

    def test_text_after_a_list_stays_one_paragraph_with_its_link(self):
        self.assertIn('<p>(For detailed and updated eligibility conditions, candidates are advised to visit the JoSAA website: '
                      '<a href="https://josaa.nic.in">https://josaa.nic.in</a>)</p>', UG)

    def test_official_order_of_parts(self):
        self.assertLess(UG.index("Basis of Admission"), UG.index("UG Programmes offered by the Institute"))
        self.assertLess(PG.index("PG Programmes offered by the Institute"), PG.index("Admission to M. Tech Programmes"))
        self.assertLess(RES.index("Research Programmes offered by the Institute"), RES.index("Admission to Ph.D. Programmes"))

    def test_two_stage_selection_becomes_steps(self):
        for page, n in ((UG, 0), (PG, 1), (RES, 1)):
            steps = re.findall(r'<ol class="cx-steps">(.*?)</ol>', page, flags=re.S)
            self.assertEqual(len(steps), n)
            for s in steps:
                self.assertEqual(re.findall(r"<b>(Stage [^<]*)</b>", s), ["Stage I – Shortlisting", "Stage II – Final Selection"])

    def test_fellowship_table_is_a_real_table(self):
        t = re.search(r'<table class="cx-t cx-t--text cx-t--fel">(.*?)</table>', RES, flags=re.S).group(1)
        self.assertIn("<caption>", t)
        self.assertEqual(re.findall(r'<th scope="col">([^<]*)</th>', t), ["Program", "Eligibility", "Duration", "Rate of Fellowship"])
        self.assertIn('rowspan="2"', t)
        self.assertIn("Rs. 37,000/- p.m.", t)

    def test_related_links_as_cards(self):
        for rel, page in PAGES.items():
            cards = re.findall(r'<a class="cx-lv" href="([^"]*)"( aria-current="page")?', page)
            self.assertEqual([c[0] for c in cards], ["/Academic/UGProgramme/", "/Academic/PGProgramme/", "/Academic/ResearchProgramme/", "/InternationalStudent/"])
            self.assertEqual([c[0] for c in cards if c[1]], [rel])

    def test_shell(self):
        for rel, page in PAGES.items():
            self.assertEqual(page.count("/assets/site/curriculum.css"), 1, rel)
            self.assertIn('Last reviewed <time datetime="2026-12-10">', page)
            self.assertIn('href="https://www.nitrkl.ac.in%s" id="ipSource"' % rel, page)
            self.assertNotIn("data-viewer", page)
            self.assertNotIn("<h5", page)

    def test_no_off_palette_colours(self):
        allowed = {"#771d1d", "#a72626", "#d75151", "#faaaaa", "#fcdada", "#ffffff", "#ebeaea", "#150202", "#c6c6c6", "#8e8e8e", "#606060"}
        for rel, page in PAGES.items():
            used = set(c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", body(page)))
            self.assertLessEqual(used, allowed, rel)

    def test_photos_are_in_git(self):
        tracked = set(subprocess.run(["git", "-C", ROOT, "ls-files", "-z", "nitrkl"], capture_output=True, check=True)
                      .stdout.decode("utf8").split("\0"))
        for rel, page in PAGES.items():
            photos = re.findall(r"url\('(/[^']+)'\)", page)
            self.assertGreaterEqual(len(photos), 5, rel)
            for p in photos:
                self.assertIn("nitrkl" + p, tracked, p)

    def test_internal_links_exist(self):
        missing = set()
        for page in PAGES.values():
            for href in re.findall(r'href="(/[^"#?]*)', page):
                path = os.path.join(SITE, href.lstrip("/"))
                if not (os.path.exists(path) or os.path.exists(os.path.join(path, "index.html"))):
                    missing.add(href)
        self.assertEqual(missing, set())


if __name__ == "__main__":
    unittest.main()
