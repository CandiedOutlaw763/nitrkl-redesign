"""Checks for the Safety and Security, Planning and Development and Telephone Exchange pages. Every check compares the
built page with the official content saved in tools/tsu/official/.
Run from the repo root: python -m unittest discover tools/tsu"""
import html as H
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))

import tsu  # noqa: E402

PAGES = tsu.all_pages()
OFF = "https://www.nitrkl.ac.in"
SS, PD, TE = "/SafetySecurity/", "/PlanningDevelopment/", "/TelephoneExchange/"
ALL = [SS, SS + "Members/", PD + "About/", PD + "Administration/", PD + "Archives/", PD + "Projects/", TE, TE + "OurTeam/"]
RELATED = {
    SS: [(SS, "About"), (SS + "Members/", "Members")],
    TE: [(TE, "About"), (TE + "OurTeam/", "Our Team")],
    PD: [(PD + "About/", "About Estate"), (PD + "Administration/", "Administration and Staffs"), ("/Institute/BWC/", "Works Committee"),
         (PD + "Projects/", "Projects"), (PD + "Archives/", "Archives"), ("/Institute/CampusMap/", "NITR Campus Plan"),
         ("/PurchaseSection/Tenders/", "Tenders"), (OFF + PD + "CMS/", "Online Complaint Register"),
         (OFF + PD + "VendorRegistration/", "Online Vendor Registration")],
}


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


def b(rel):
    return body(PAGES[rel])


def unit(rel):
    return next(u for u in (SS, PD, TE) if rel.startswith(u))


class Shared(unittest.TestCase):
    def test_eight_pages(self):
        self.assertEqual(sorted(PAGES), sorted(ALL))

    def test_related_links_in_official_order(self):
        for rel in ALL:
            with self.subTest(rel):
                bb, want = b(rel), RELATED[unit(rel)]
                self.assertIn("/assets/site/curriculum.css", PAGES[rel])
                self.assertEqual(re.findall(r'<a class="cx-rl-a" href="([^"]+)"', bb), [h for h, t in want])
                self.assertEqual([words(t) for t in re.findall(r'<span class="cx-rl-t">(.*?)</span>', bb)], [t for h, t in want])
                self.assertEqual(re.findall(r'<a class="cx-rl-a" href="([^"]+)" aria-current="page"', bb), [rel])

    def test_titles_follow_the_official_pages(self):
        titles = [re.search(r'<h1 id="ipTitle">(.*?)</h1>', PAGES[r]).group(1) for r in ALL]
        self.assertEqual(titles, ["Safety and Security", "Members", "Planning and Development", "Administration and Staffs",
                                  "Archives", "Projects", "Telephone Exchange", "Our Team"])

    def test_unique_ids(self):
        for rel in ALL:
            ids = re.findall(r'\sid="([^"]+)"', PAGES[rel])
            with self.subTest(rel):
                self.assertEqual(len(ids), len(set(ids)))

    def test_images_are_tracked_with_exact_case(self):
        tracked = set(subprocess.run(["git", "-C", ROOT, "ls-files", "nitrkl"], capture_output=True, text=True,
                                     encoding="utf8").stdout.splitlines())
        for rel in ALL:
            p = PAGES[rel]
            hero = re.search(r"--ip-hero:url\('([^']+)'\)", p).group(1)
            for src in [hero] + re.findall(r'<img [^>]*src="([^"]+)"', body(p)):
                with self.subTest(rel, src=src):
                    self.assertIn("nitrkl" + src, tracked)

    def test_official_banner_for_planning_and_telephone(self):
        # nitrkl.ac.in shows /assets/images/about-banner.jpg on these pages: the same photo as lawngarden-banner.webp
        for rel in ALL[2:]:
            with self.subTest(rel):
                self.assertIn("--ip-hero:url('/assets/images/lawngarden-banner.webp')", PAGES[rel])

    def test_official_banner_for_safety_and_security(self):
        # nitrkl.ac.in shows /assets/images/security.webp on the Safety and Security page (fetched on the user's yes)
        for rel in ALL[:2]:
            with self.subTest(rel):
                self.assertIn("--ip-hero:url('/assets/images/security-banner.webp')", PAGES[rel])


class SafetySecurity(unittest.TestCase):
    def test_sections_in_official_order(self):
        want = [words(h) for h in re.findall(r"<h5[^>]*>(.*?)</h5>", official("SafetySecurity"), flags=re.S)]
        got = [words(h) for h in re.findall(r'<h2 class="cx-h2" id="ss\w+">(.*?)</h2>', b(SS), flags=re.S)]
        self.assertEqual(len(want), 9)
        self.assertEqual(got[:9], want)
        self.assertEqual(got[9:], ["Head of Unit", "Office Address"])

    def test_every_official_line_kept(self):
        off, text = official("SafetySecurity"), words(b(SS))
        norm = lambda x: re.sub(r"\s*:\s*", " ", x).rstrip(".")   # rules and contacts become tiles: compare words, not colons
        for li in re.findall(r"<li>(.*?)</li>", off, flags=re.S):
            with self.subTest(li[:30]):
                self.assertIn(norm(words(li)), norm(text))
        for line in ["NIT Rourkela has developed an efficient security system.",
                     "Any major criminal incident or case requiring police cover must be reported to the local police",
                     "All employees, students, and residents must carry their Institute ID Card",
                     "These are time-bound and serve only for entry permission.",
                     "All residents, students, and visitors must follow these rules:",
                     "Security is a shared responsibility. Your timely cooperation and reporting help keep NIT Rourkela safe for everyone."]:
            with self.subTest(line[:30]):
                self.assertIn(line, text)

    def test_passes_as_cards(self):
        got = [words(t) for t in re.findall(r'<h3 class="ss-pass-t">(.*?)</h3>', b(SS), flags=re.S)]
        self.assertEqual(got, ["Identity Cards", "Temporary Passes", "Daily & Group Passes", "Vehicle Passes"])

    def test_guidelines_as_rule_tiles(self):
        got = [words(t) for t in re.findall(r'<h3 class="ss-rule-t">(.*?)</h3>', b(SS), flags=re.S)]
        self.assertEqual(got, ["Speed Limit", "Driving Age", "No Alcohol in Public", "No Drugs", "No Open Fires",
                               "No Poaching or Fishing", "Noise Discipline"])

    def test_duty_room_and_head_of_unit_reachable(self):
        s = b(SS)
        self.assertIn('class="hc-sos ss-sos"', s)
        self.assertGreaterEqual(s.count('href="tel:+918455006698"'), 2)
        self.assertGreaterEqual(s.count('href="mailto:hou-ss@nitrkl.ac.in"'), 2)

    def test_head_of_unit_and_office(self):
        s = b(SS)
        self.assertIn("Ananta Charan Pradhan", s)
        self.assertIn("Professor &amp; HOU", s)
        self.assertIn('href="tel:+916612462735"', s)
        self.assertIn('href="mailto:pradhana@nitrkl.ac.in"', s)
        self.assertIn('src="/media/docs/Faculty/Photo/1141151.jpeg.webp"', s)
        self.assertIn('<address class="hc-addr"><b>Safety and Security</b>', s)

    def test_members_office_staff(self):
        s = b(SS + "Members/")
        self.assertIn('id="ssStaff">Office Staff</h2>', s)
        self.assertIn("Deepak Kumar", s)
        self.assertIn("Senior Assistant", s)
        self.assertIn('href="mailto:kumard@nitrkl.ac.in"', s)
        self.assertIn('src="/media/docs/Employee/Photo/4231465.jpg.webp"', s)


class PlanningAbout(unittest.TestCase):
    def test_every_paragraph_kept(self):
        off, text = official("PlanningDevelopment_About"), words(b(PD + "About/"))
        main = off[:off.index('id="myBtn"')]
        main = main[:main.rindex("<a ")]   # up to the "Read more" link
        main = re.sub(r"<ol>.*?</ol>|<h[45][^>]*>.*?</h[45]>", " ", main, flags=re.S)
        chunks = [words(c) for c in re.split(r"<p>|</p>|<br\s*/?>", main)]
        chunks = [c for c in chunks if c]
        self.assertEqual(len(chunks), 11)   # 3 paragraphs, then the Electrical Division text
        for c in chunks:
            with self.subTest(c[:30]):
                self.assertIn(c, text)

    def test_two_divisions_named(self):
        self.assertEqual(re.findall(r'<li class="pd-div">(.*?)</li>', b(PD + "About/")), ["Civil", "Electrical"])

    def test_scope_of_service_in_order(self):
        off = official("PlanningDevelopment_About")
        want = [words(li) for li in re.findall(r"<li>(.*?)</li>", off, flags=re.S)]
        ol = re.search(r'<ol class="pd-scope">(.*?)</ol>', b(PD + "About/"), flags=re.S).group(1)
        self.assertEqual([words(li) for li in re.findall(r"<li>(.*?)</li>", ol, flags=re.S)], want)
        self.assertEqual(len(want), 5)

    def test_power_in_numbers(self):
        got = [(words(n), words(t)) for n, t in
               re.findall(r'<li class="pd-fact"><b>(.*?)</b> <span>(.*?)</span></li>', b(PD + "About/"), flags=re.S)]
        self.assertEqual(got, [("9.350 MVA", "installed transformer capacity"),
                               ("11", "33 kV substations in 10 locations"),
                               ("2212.5 kVA", "from 6 standby diesel generators"),
                               ("1023.83 kWP", "rooftop solar on academic buildings"),
                               ("3.5 MVA", "permitted maximum demand"),
                               ("33500 kWH", "average use a day")])

    def test_head_of_unit_and_office(self):
        s = b(PD + "About/")
        self.assertIn("Pradip Sarkar", s)
        self.assertIn('href="tel:+916612462013"', s)
        self.assertIn('src="/media/docs/Faculty/Photo/1090934.jpeg.webp"', s)
        self.assertIn('<address class="hc-addr"><b>Estate Management</b>', s)
        self.assertIn('href="tel:+916612462070"', s)
        self.assertGreaterEqual(s.count('href="mailto:dean-pd@nitrkl.ac.in"'), 2)


class PlanningAdministration(unittest.TestCase):
    def test_not_the_blocked_page(self):
        p = PAGES[PD + "Administration/"]
        self.assertNotIn("Unauthorized", p)
        self.assertIn('<link rel="canonical" href="https://www.nitrkl.ac.in/PlanningDevelopment/Administration/"/>', p)
        self.assertIn('<li aria-current="page">Administration and Staffs</li>', p)
        self.assertIn('<a href="/PlanningDevelopment/Administration/" aria-current="page">', p)
        self.assertNotIn('<a href="/PlanningDevelopment/About/" aria-current="page">', p)

    def test_says_the_list_cannot_be_shown_and_who_to_contact(self):
        s = b(PD + "Administration/")
        self.assertIn('class="cx-empty"', s)
        self.assertIn('href="mailto:dean-pd@nitrkl.ac.in"', s)
        self.assertIn('href="tel:+916612462070"', s)
        self.assertIn('href="/Institute/BWC/"', s)


class PlanningArchives(unittest.TestCase):
    def official_rows(self):
        out = []
        for item in re.split(r'<div class="accordion-item">', official("PlanningDevelopment_Archives"))[1:]:
            name = words(re.search(r"<button[^>]*>(.*?)</button>", item, flags=re.S).group(1))
            for sec, tab in re.findall(r'<h2 class="heading">(.*?)</h2>\s*<table.*?<tbody>(.*?)</tbody>', item, flags=re.S):
                for label, href in re.findall(r'<td>(.*?)</td>\s*<td[^>]*>\s*<a href="([^"]+)"', tab, flags=re.S):
                    out.append((name, words(sec), words(label), OFF + href))
        return out

    def test_buildings_in_official_order_with_counts(self):
        got = [(words(n), int(c)) for n, c in
               re.findall(r'<summary class="pd-b-s"><span class="pd-b-n">(.*?)</span> <span class="pd-b-c">(\d+) files?</span>',
                          b(PD + "Archives/"), flags=re.S)]
        self.assertIn('<span class="pd-b-c">1 file</span>', b(PD + "Archives/"))
        self.assertEqual(got, [("GOLDEN JUBILEE BUILDING", 47), ("KENDRIYA VIDYALAYA NIT ROURKELA", 32),
                               ("LECTURE HALL COMPLEX A", 2), ("LECTURE HALL COMPLEX B", 1), ("BIOMEDICAL BUILDING", 2),
                               ("ELECTRICAL SCIENCE BUILDING", 2), ("VIKRAM SARABHAI HAL OF RESIDENCES", 7),
                               ("FACULTY RESIDENCES (84 NoS)", 2)])

    def test_every_file_kept_in_order(self):
        want = self.official_rows()
        got = []
        for det in re.findall(r'<details class="pd-b".*?</details>', b(PD + "Archives/"), flags=re.S):
            name = words(re.search(r'<span class="pd-b-n">(.*?)</span>', det).group(1))
            for cap, tb in re.findall(r"<caption>(.*?)</caption>.*?<tbody>(.*?)</tbody>", det, flags=re.S):
                for label, href in re.findall(r'<th scope="row">(.*?)</th>.*?<a class="pd-f" href="([^"]+)"', tb, flags=re.S):
                    got.append((name, words(cap).split(": ", 1)[1], words(label), H.unescape(href)))
        self.assertEqual(len(want), 95)
        self.assertEqual(got, want)

    def test_file_type_shown_and_link_names_unique(self):
        s = b(PD + "Archives/")
        kinds = re.findall(r'<td class="pd-k">(.*?)</td>', s)
        self.assertEqual(len(kinds), 95)
        self.assertEqual(sorted(set(kinds)), ["$ET", "DWG", "EDB", "JPEG", "JPG", "PDF", "RAR"])
        names = [words(a) for a in re.findall(r'<a class="pd-f" href="[^"]+">(.*?)</a>', s, flags=re.S)]
        self.assertEqual(len(names), len(set(names)))


class PlanningProjects(unittest.TestCase):
    def test_every_project_with_its_photo(self):
        want = re.findall(r'<img src="([^"]+)"\s*/?>\s*<h6[^>]*>(.*?)</h6>', official("PlanningDevelopment_Projects"), flags=re.S)
        got = re.findall(r'<img class="pd-pj-p" src="([^"]+)"[^>]*/>\s*<figcaption>(.*?)</figcaption>', b(PD + "Projects/"))
        self.assertEqual(len(want), 12)
        self.assertEqual([(s, H.unescape(t)) for s, t in got], [("/media" + s + ".webp", words(t)) for s, t in want])


class Telephone(unittest.TestCase):
    def test_all_paragraphs_kept(self):
        text = words(b(TE))
        ps = [words(p) for p in re.findall(r"<p>(.*?)</p>", official("TelephoneExchange"), flags=re.S)]
        self.assertEqual(len(ps), 3)
        for p in ps:
            self.assertIn(p, text)

    def test_exchange_in_numbers(self):
        got = [(words(n), words(t)) for n, t in
               re.findall(r'<li class="pd-fact"><b>(.*?)</b> <span>(.*?)</span></li>', b(TE), flags=re.S)]
        self.assertEqual(got, [("10,000", "lines the exchange can handle"), ("1,000", "IP extensions"),
                               ("2,000", "analog extensions")])

    def test_two_sections_of_the_exchange(self):
        got = [words(t) for t in re.findall(r'<h3 class="te-lim-t">(.*?)</h3>', b(TE), flags=re.S)]
        self.assertEqual(got, ["LIM-1", "LIM-2"])

    def test_dialler_reads_its_rules_from_the_official_text(self):
        s = b(TE)
        m = re.search(r'<form class="te-dial" id="teDial" data-direct="([^"]*)" data-in="([^"]*)" data-out="([^"]*)" hidden>', s)
        self.assertTrue(m)
        self.assertEqual(m.groups(), ("2345", "0661-246", "+91-661-246"))
        self.assertIn('<input id="teExt" inputmode="numeric" maxlength="4" pattern="[0-9]{4}" autocomplete="off"', s)
        self.assertIn('aria-live="polite"', s)

    def test_head_of_unit_and_office(self):
        s = b(TE)
        self.assertIn("Sudipta Maity", s)
        self.assertIn('href="tel:+916612462475"', s)
        self.assertIn('href="mailto:maitysudipta@nitrkl.ac.in"', s)
        self.assertIn('<address class="hc-addr"><b>Telephone Exchange</b>', s)
        self.assertIn('href="tel:+916612465999"', s)

    def test_team_by_role_in_official_order(self):
        s = b(TE + "OurTeam/")
        heads = [words(h) for h in re.findall(r'<h2 class="cx-h2" id="te\w+">(.*?)</h2>', s)]
        self.assertEqual(heads, ["Head of Unit", "Officers", "Technical Staffs"])
        names = [words(n) for n in re.findall(r'<b class="cx-pp-n">(.*?)</b>', s)]
        self.assertEqual(names, ["Sudipta Maity", "Debendranath Behera", "Bijay Kumar Behera", "Jogeswar Majhi", "Soumya Ranjan Sahoo"])
        self.assertEqual(s.count('class="cx-pp-p cx-pp-i"'), 2)   # blank official photos become initials
        self.assertIn("Technician [SG-II]", s)
        self.assertIn('href="mailto:sahoosr@nitrkl.ac.in"', s)


if __name__ == "__main__":
    unittest.main()
