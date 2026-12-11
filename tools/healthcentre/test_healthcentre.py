"""Checks for the Health Centre pages: About, Facilities, Specialist Doctors, Referral Hospitals/Services, OPD Timings,
Medical Advisory Committee, Our Team and Emergency Contacts. Every check compares the built page with the official
content saved in tools/healthcentre/official/. Run from the repo root: python -m unittest discover tools/healthcentre"""
import html as H
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))

import healthcentre  # noqa: E402

PAGES = healthcentre.all_pages()
HC = "/HealthCentre/"
SUBS = ["", "Facilities/", "Doctors/", "Referral/", "OPD/", "Medical/", "OurTeam/", "EmergencyContacts/"]
TITLES = ["About", "Facilities", "Specialist Doctors", "Referral Hospitals/Services", "OPD Timings",
          "Medical Advisory Committee", "Our Team", "Emergency Contacts"]
FILES = ["index", "Facilities", "Doctors", "Referral", "OPD", "Medical", "OurTeam", "EmergencyContacts"]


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
    return body(PAGES[HC + sub])


def rows(s):
    return [[words(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, flags=re.S)]
            for r in re.findall(r"<tr[^>]*>(.*?)</tr>", s, flags=re.S)]


def paragraphs(name):
    return [words(p) for p in re.findall(r"<p>(.*?)(?=</p>|<p>)", official(name), flags=re.S) if words(p)]


class Shared(unittest.TestCase):
    def test_eight_pages(self):
        self.assertEqual(sorted(PAGES), sorted(HC + s for s in SUBS))

    def test_shell_photo_and_related_links_in_official_order(self):
        for sub in SUBS:
            with self.subTest(sub):
                p = PAGES[HC + sub]
                self.assertIn("/assets/site/curriculum.css", p)
                self.assertRegex(p, r"--ip-hero:\s*url\('/assets/images/[^']+'\)")
                bb = body(p)
                self.assertIn('id="cxRelH">Related Links</h2>', bb)
                links = re.findall(r'<a class="cx-rl-a" href="([^"]+)"', bb)
                self.assertEqual(links, [HC + s for s in SUBS])
                titles = [words(t) for t in re.findall(r'<span class="cx-rl-t">(.*?)</span>', bb)]
                self.assertEqual(titles, TITLES)
                self.assertEqual(re.findall(r'<a class="cx-rl-a" href="([^"]+)" aria-current="page"', bb), [HC + sub])

    def test_every_official_paragraph_is_kept(self):
        for sub, name in zip(SUBS, FILES):
            text = words(b(sub))
            for para in paragraphs(name):
                with self.subTest(sub, para=para[:40]):
                    self.assertIn(para, text)

    def test_tables_are_real(self):
        for sub in SUBS:
            for t in re.findall(r"<table.*?</table>", b(sub), flags=re.S):
                with self.subTest(sub):
                    self.assertIn("<caption", t)
                    self.assertIn('scope="col"', t)

    def test_unique_ids(self):
        for sub in SUBS:
            ids = re.findall(r'\sid="([^"]+)"', PAGES[HC + sub])
            with self.subTest(sub):
                self.assertEqual(len(ids), len(set(ids)))

    def test_photos_are_tracked_with_exact_case(self):
        tracked = set(subprocess.run(["git", "-C", ROOT, "ls-files", "nitrkl"], capture_output=True, text=True,
                                     encoding="utf8").stdout.splitlines())
        for sub in SUBS:
            p = PAGES[HC + sub]
            hero = re.search(r"--ip-hero:url\('([^']+)'\)", p).group(1)
            for src in [hero] + re.findall(r'<img class="cx-pp-p" src="([^"]+)"', body(p)):
                with self.subTest(sub, src=src):
                    self.assertIn("nitrkl" + src, tracked)
                    self.assertNotIn("blank", src)


class About(unittest.TestCase):
    def test_facts_from_the_official_text(self):
        facts = [words(x) for x in re.findall(r'<li class="hc-fact">(.*?)</li>', b(""), flags=re.S)]
        self.assertEqual(facts, ["7 days a week, 365 days a year", "5 full-time doctors",
                                 "3 visiting specialist doctors", "About 50,000 patients a year"])

    def test_head_of_centre_and_office_address(self):
        s = b("")
        self.assertIn('id="hcHead">Head of Centre</h2>', s)
        self.assertIn('id="hcAddr">Office Address</h2>', s)
        self.assertIn("Sameer Patnaik", s)
        self.assertIn("Medical Officer &amp; HOU", s)
        self.assertIn('href="tel:+916612462117"', s)
        self.assertIn('href="mailto:patnaiks@nitrkl.ac.in"', s)
        self.assertIn('src="/media/docs/Employee/Photo/2141191.jpg.webp"', s)
        addr = words(re.search(r'<address class="hc-addr">(.*?)</address>', s, flags=re.S).group(1))
        self.assertEqual(addr, "Health Centre National Institute of Technology Rourkela Odisha, India, 769008 Phone 0661-246-2114")
        self.assertIn('href="tel:+916612462114"', s)

    def test_emergency_numbers_on_the_front_page(self):
        s = b("")
        self.assertIn('href="tel:+918455006697"', s)
        self.assertIn('href="tel:+918455006696"', s)
        self.assertIn('href="/HealthCentre/EmergencyContacts/"', s)


class Facilities(unittest.TestCase):
    def test_every_facility_in_official_order(self):
        want = [words(h).rstrip(":").strip() for h in re.findall(r"<h5[^>]*>(.*?)</h5>", official("Facilities"), flags=re.S)]
        got = [words(h) for h in re.findall(r'<h3 class="hc-fac-t">(.*?)</h3>', b("Facilities/"), flags=re.S)]
        self.assertEqual(len(want), 6)
        self.assertEqual(got, want)

    def test_round_the_clock_services_are_marked(self):
        marked = [words(h) for h in re.findall(r'<li class="hc-fac hc-fac--24">.*?<h3 class="hc-fac-t">(.*?)</h3>',
                                                  b("Facilities/"), flags=re.S)]
        self.assertEqual(marked, ["24-Hour Pharmacy Store", "24-Hour Ambulance Services", "24-Hour Emergency Medical Helpline"])


class Doctors(unittest.TestCase):
    def test_schedule_table_matches_official(self):
        t = re.search(r"<table.*?</table>", b("Doctors/"), flags=re.S).group(0)
        self.assertEqual(rows(t), rows(official("Doctors")))

    def test_week_strip_marks_the_visiting_days(self):
        days = re.findall(r'<li class="hc-day( hc-day--on)?" data-day="(\d)">(.*?)</li>', b("Doctors/"), flags=re.S)
        self.assertEqual([d[1] for d in days], ["1", "2", "3", "4", "5", "6", "0"])
        on = {d[1]: words(d[2]) for d in days if d[0]}
        self.assertEqual(sorted(on), ["2", "3", "6"])
        self.assertIn("Dr. S. N. Mohapatra", on["2"])
        self.assertIn("Dr. R. C. Nanda", on["3"])
        self.assertIn("Dr. Rupali Biswal", on["6"])


class Referral(unittest.TestCase):
    def test_both_hospital_tables_match_official(self):
        mine = re.findall(r"<table.*?</table>", b("Referral/"), flags=re.S)
        theirs = re.findall(r"<table.*?</table>", official("Referral"), flags=re.S)
        self.assertEqual(len(mine), 2)
        for m, t in zip(mine, theirs):
            self.assertEqual(rows(m)[1:], rows(t)[1:])
        caps = [words(c) for c in re.findall(r"<caption[^>]*>(.*?)</caption>", b("Referral/"), flags=re.S)]
        self.assertEqual(caps, ["Tie-up Hospitals within Rourkela", "Tie-up Hospitals outside Rourkela"])

    def test_counts_and_cash_payment_flag(self):
        s = b("Referral/")
        self.assertIn('class="hc-cash"', s)
        self.assertEqual(s.count('class="hc-cash"'), 1)
        self.assertIn("5 hospitals", words(s))
        self.assertIn("11 hospitals", words(s))

    def test_curly_quotes_survive(self):
        self.assertIn("“Arogya Kavach”", words(b("Referral/")))


class OPD(unittest.TestCase):
    def test_both_timings(self):
        s = b("OPD/")
        got = [words(x) for x in re.findall(r'<li class="hc-hrs"[^>]*>(.*?)</li>', s, flags=re.S)]
        self.assertEqual(got, ["Monday to Saturday 9:00 AM – 8:00 PM", "Sunday, National & Institute Holidays 9:00 AM – 12:00 Noon."])

    def test_open_now_has_hours_and_holidays(self):
        s = b("OPD/")
        m = re.search(r'<p class="hc-open" id="hcOpen" data-week="([^"]+)" data-holiday="([^"]+)" data-holidays="([^"]+)" hidden></p>', s)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "09:00-20:00")
        self.assertEqual(m.group(2), "09:00-12:00")
        dates = m.group(3).split()
        self.assertIn("2026-12-25", dates)
        self.assertIn("2026-10-22", dates)   # inside the 21 to 23 October range
        self.assertTrue(all(re.fullmatch(r"\d{4}-\d\d-\d\d", d) for d in dates))


class Medical(unittest.TestCase):
    def test_chairman_card(self):
        s = b("Medical/")
        self.assertIn('id="hcChair">Chairman</h2>', s)
        self.assertIn("Chandan Kumar Sahoo", s)
        self.assertIn('href="mailto:sahooc@nitrkl.ac.in"', s)
        self.assertIn('href="tel:+916612462802"', s)
        self.assertIn('src="/media/docs/Faculty/Photo/1090925.jpg.webp"', s)


class OurTeam(unittest.TestCase):
    def test_doctors_in_official_order(self):
        s = b("OurTeam/")
        names = [words(n) for n in re.findall(r'<b class="cx-pp-n">(.*?)</b>', s)]
        self.assertEqual(names, ["Champak Bhattacharyya", "Sameer Patnaik", "Soumya Ranjan Behera", "Anirban Ghosh",
                                 "Savitri Bala Munda", "Kapil Kumar Meena"])
        self.assertEqual(re.findall(r'href="mailto:([^"]+)"', s),
                         ["bhattacharyyac@nitrkl.ac.in", "patnaiks@nitrkl.ac.in", "beherasr@nitrkl.ac.in", "meenakk@nitrkl.ac.in"])
        self.assertEqual(s.count('<img class="cx-pp-p"'), 3)
        self.assertEqual(s.count("cx-pp-i"), 3)

    def test_support_staff_from_the_official_text(self):
        got = [(words(n), words(t)) for n, t in
               re.findall(r'<li class="hc-staff"><b>(.*?)</b><span>(.*?)</span></li>', b("OurTeam/"), flags=re.S)]
        self.assertEqual(got, [("2", "Lady Nursing Staff"), ("2", "Dressers"), ("1", "Office Assistant"),
                               ("1", "Attendant"), ("1", "Cleaning person")])


class Emergency(unittest.TestCase):
    def test_two_call_tiles(self):
        got = [(h, words(t)) for h, t in re.findall(r'<a class="hc-call" href="tel:([^"]+)">(.*?)</a>', b("EmergencyContacts/"), flags=re.S)]
        self.assertEqual(got, [("+918455006697", "24-Hour Emergency Medical Helpline +91 84550 06697 Tap to call"),
                               ("+918455006696", "24-Hour Ambulance Helpline +91 84550 06696 Tap to call")])


if __name__ == "__main__":
    unittest.main()
