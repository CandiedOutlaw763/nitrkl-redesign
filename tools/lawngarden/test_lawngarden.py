"""Checks for the Lawn and Garden pages: About, Activities, Important Documents and Committee Members. Every check
compares the built page with the official content saved in tools/lawngarden/official/.
Run from the repo root: python -m unittest discover tools/lawngarden"""
import html as H
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))

import lawngarden  # noqa: E402

PAGES = lawngarden.all_pages()
LG = "/LawnGarden/"
SUBS = ["", "Activities/", "Documents/", "Members/"]
OFF = "https://www.nitrkl.ac.in"


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        return re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)


def words(s):
    s = re.sub(r"<!--.*?-->|<script.*?</script>|<template.*?</template>", " ", s, flags=re.S)
    s = H.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s).strip()


def body(page):
    a = page.index('<div class="ip-body" id="ipBody">')
    return page[a:page.index('<div class="ip-wrap ip-foot">')]


def b(sub):
    return body(PAGES[LG + sub])


class Shared(unittest.TestCase):
    def test_four_pages(self):
        self.assertEqual(sorted(PAGES), sorted(LG + s for s in SUBS))

    def test_related_links_in_official_order(self):
        for sub in SUBS:
            with self.subTest(sub):
                bb = b(sub)
                self.assertIn("/assets/site/curriculum.css", PAGES[LG + sub])
                self.assertEqual(re.findall(r'<a class="cx-rl-a" href="([^"]+)"', bb), [LG + s for s in SUBS])
                self.assertEqual([words(t) for t in re.findall(r'<span class="cx-rl-t">(.*?)</span>', bb)],
                                 ["About", "Activities", "Documents", "Committee Members"])
                self.assertEqual(re.findall(r'<a class="cx-rl-a" href="([^"]+)" aria-current="page"', bb), [LG + sub])

    def test_titles_follow_the_official_pages(self):
        titles = [re.search(r'<h1 id="ipTitle">(.*?)</h1>', PAGES[LG + s]).group(1) for s in SUBS]
        self.assertEqual(titles, ["Lawn and Garden", "Activities", "Important Documents", "Committee Members"])

    def test_unique_ids(self):
        for sub in SUBS:
            ids = re.findall(r'\sid="([^"]+)"', PAGES[LG + sub])
            with self.subTest(sub):
                self.assertEqual(len(ids), len(set(ids)))

    def test_images_are_tracked_with_exact_case(self):
        tracked = set(subprocess.run(["git", "-C", ROOT, "ls-files", "nitrkl"], capture_output=True, text=True,
                                     encoding="utf8").stdout.splitlines())
        for sub in SUBS:
            p = PAGES[LG + sub]
            hero = re.search(r"--ip-hero:url\('([^']+)'\)", p).group(1)
            for src in [hero] + re.findall(r'<img [^>]*src="([^"]+)"', body(p)):
                with self.subTest(sub, src=src):
                    self.assertIn("nitrkl" + src, tracked)


class About(unittest.TestCase):
    def test_both_official_paragraphs_kept(self):
        text = words(b(""))
        paras = [words(p) for p in re.findall(r"<p>(.*?)</p>", official("index"), flags=re.S)]
        self.assertEqual(len(paras), 2)
        for p in paras:
            self.assertIn(p, text)

    def test_professor_in_charge(self):
        s = b("")
        self.assertIn('id="lgPic">Professor in charge</h2>', s)
        self.assertIn("Amit Biswas", s)
        self.assertIn("Associate Professor &amp; PIC", s)
        self.assertIn('href="tel:+916612462285"', s)
        self.assertIn('href="mailto:amitb79@nitrkl.ac.in"', s)
        self.assertIn('src="/media/docs/Faculty/Photo/1070846.jpeg.thumb.webp"', s)


class Activities(unittest.TestCase):
    def test_duties_in_official_order(self):
        want = [words(li) for li in re.findall(r"<li>(.*?)</li>", official("Activities"), flags=re.S)]
        got = [words(li) for li in re.findall(r'<li class="lg-duty">(.*?)</li>', b("Activities/"), flags=re.S)]
        self.assertEqual(len(want), 5)
        self.assertEqual(got, want)
        self.assertIn("Lawn and garden committee performs following activities.", words(b("Activities/")))

    def test_every_recent_activity_with_date_text_and_pdf(self):
        off = official("Activities")
        want = []
        for c in re.split(r'<div class="testi-wrap', off)[1:]:
            title = words(re.search(r'<div class="desc">(.*?)</div>', c, flags=re.S).group(1))
            when = re.search(r"<span>(.*?)</span>", c)
            pdf = OFF + re.search(r'href="([^"]+\.pdf)"', c).group(1)
            want.append((title, words(when.group(1)) if when else "", pdf))
        s = b("Activities/")
        got = []
        for c in re.findall(r'<li class="lg-ev[^"]*">(.*?)</li>', s, flags=re.S):
            title = words(re.search(r'<h[34] class="lg-ev-t">(.*?)</h[34]>', c, flags=re.S).group(1))
            when = re.search(r'<time datetime="[\d-]+">(.*?)</time>', c)
            pdf = H.unescape(re.search(r'<a class="lg-ev-pdf" href="([^"]+)"', c).group(1))
            got.append((title, words(when.group(1)) if when else "", pdf))
        self.assertEqual(len(want), 9)
        self.assertEqual(got, want)

    def test_descriptions_kept(self):
        text = words(b("Activities/"))
        for d in re.findall(r'<div class="designation">\s*([^<]*?)\s*<a ', official("Activities")):
            with self.subTest(d[:30]):
                self.assertIn(words(d), text)

    def test_grouped_by_year_newest_first(self):
        years = re.findall(r'<h3 class="lg-yr" id="lgY(\d{4})">', b("Activities/"))
        self.assertEqual(years, ["2020", "2019", "2018", "2017"])

    def test_missing_official_photos_get_a_placeholder(self):
        s = b("Activities/")
        self.assertEqual(s.count('class="lg-ev-p lg-ev-p--none"'), 2)   # AlumniPlantation.png and Coconut.png are 404 officially
        self.assertEqual(len(re.findall(r'<img class="lg-ev-p"', s)), 7)


class Documents(unittest.TestCase):
    def test_both_documents(self):
        got = [(H.unescape(h), words(t)) for h, t in
               re.findall(r'<a class="cx-doc" href="([^"]+)">.*?<span class="cx-doc-t">(.*?)</span>', b("Documents/"), flags=re.S)]
        self.assertEqual(got, [(OFF + "/docs/LG/Rules/Lawn and Garden penalty.pdf", "Lawn and Garden penalty"),
                               (OFF + "/docs/LG/Rules/MaintenanceofPremisesofQuarters.pdf", "Quarter premise maintenance")])


class Members(unittest.TestCase):
    def test_says_none_are_listed_and_points_to_the_professor_in_charge(self):
        self.assertEqual(words(official("Members")), "")
        s = b("Members/")
        self.assertIn('class="cx-empty"', s)
        self.assertIn("No committee members are listed right now", s)
        self.assertIn('href="mailto:amitb79@nitrkl.ac.in"', s)
        self.assertIn('href="/LawnGarden/"', s)


if __name__ == "__main__":
    unittest.main()
