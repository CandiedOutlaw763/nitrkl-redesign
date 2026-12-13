"""Checks for the remaining Academic menu pages: Regulations, Calendar, Time Table, Holidays, Certificate Courses,
Scholarships and Financial Assistance, Academic Office and Academic Forms. Every check compares the built page with the
official content saved in tools/academic/official/. Run from the repo root: python -m unittest discover tools/academic"""
import html as H
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))

import academic  # noqa: E402

PAGES = academic.all_pages()
OFF = "https://www.nitrkl.ac.in"


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        return f.read()


def words(s):
    s = re.sub(r"<!--.*?-->|<script.*?</script>|<template.*?</template>", " ", s, flags=re.S)
    s = H.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s).strip()


def body(page):
    a = page.index('<div class="ip-body" id="ipBody">')
    return page[a:page.index('<div class="ip-wrap ip-foot">')]


def page(rel):
    return PAGES[rel]


def hrefs(s):
    return re.findall(r'href="([^"]+)"', s)


def pdfs(name):
    return [OFF + h for h in re.findall(r'href="(/docs/[^"]+\.pdf)"', official(name))]


class Initials(unittest.TestCase):
    def test_titles_are_not_initials(self):
        for name, want in [("Mr. Tamal Reja", "TR"), ("Prof. Vikas Bhatia", "VB"), ("Dr. Soumen Ray", "SR"),
                           ("Dr Priyanka Singh", "PS"), ("Mrs. A. K. Das", "AD"), ("Ms. Rita", "R"), ("Er. B. Sahu", "BS"),
                           ("Shri Ram Prasad", "RP"), ("Jalandhar Pradhan", "JP"), ("Prasanna", "P")]:
            self.assertEqual(academic.initials(name), want, name)


class Shared(unittest.TestCase):
    def test_eight_pages(self):
        self.assertEqual(sorted(PAGES), sorted([
            "/Academic/AcademicRegulations/", "/Academic/AcademicCalendar/", "/Academic/AcademicTimeTable/",
            "/Academic/Holidays/", "/Academic/Certificate-Courses/", "/Student/Scholarships_Financial_Assistance/",
            "/Academic/AcademicOffice/", "/Student/Forms/"]))

    def test_shell_photo_and_related_links(self):
        for rel, p in PAGES.items():
            with self.subTest(rel):
                self.assertIn("/assets/site/curriculum.css", p)
                self.assertRegex(p, r"--ip-hero:\s*url\('/assets/images/[^']+'\)")
                b = body(p)
                self.assertIn('id="cxRelH">Related Links</h2>', b)
                cur = re.findall(r'<a class="cx-rl-a" href="([^"]+)" aria-current="page"', b)
                if rel != "/Academic/Certificate-Courses/":
                    self.assertEqual(cur, [rel])

    def test_related_links_follow_the_official_list(self):
        rel_links = re.findall(r'<a class="cx-rl-a" href="([^"]+)"', body(page("/Academic/Holidays/")))
        self.assertEqual(rel_links, ["/Academic/AcademicRegulations/", "/Academic/AcademicCalendar/",
                                     "/Academic/AcademicTimeTable/", "/Academic/Holidays/", "/Academic/CurriculaSyllabi/",
                                     "/Student/Forms/", "/Academic/AcademicOffice/"])
        sch = re.findall(r'<a class="cx-rl-a" href="([^"]+)"', body(page("/Student/Scholarships_Financial_Assistance/")))
        self.assertEqual(sch[0], "/Student/WhyNITR/")
        self.assertEqual(len(sch), 8)

    def test_tables_are_real(self):
        for rel, p in PAGES.items():
            for t in re.findall(r"<table.*?</table>", body(p), flags=re.S):
                with self.subTest(rel):
                    self.assertIn("<caption", t)
                    self.assertIn('scope="col"', t)

    def test_unique_ids(self):
        for rel, p in PAGES.items():
            ids = re.findall(r'\sid="([^"]+)"', p)
            with self.subTest(rel):
                self.assertEqual(len(ids), len(set(ids)))


class Regulations(unittest.TestCase):
    def test_all_six_documents_in_order(self):
        b = body(page("/Academic/AcademicRegulations/"))
        got = [h for h in hrefs(b) if h.endswith(".pdf")]
        self.assertEqual(got, pdfs("AcademicRegulations"))
        got = [words(t) for t in re.findall(r'<span class="cx-doc-t">(.*?)</span>', b)]
        self.assertEqual(got, ["B.Tech., B.Arch., Int.M.Sc. (5 yr), B.Tech. M.Tech. Dual Degree (5 yr) Summarized",
                               "M.Tech. Summarized", "Ph.D. and Executive Ph.D.", "Student Activity Rules and Regulations",
                               "Model Constitution for Halls of Residence", "Student Disciplinary Manual"])


class Calendar(unittest.TestCase):
    def test_every_calendar_in_a_session_table(self):
        b = body(page("/Academic/AcademicCalendar/"))
        t = re.search(r'<table class="cx-t cx-t--text cx-t--cal".*?</table>', b, flags=re.S).group(0)
        self.assertEqual(sorted(h for h in hrefs(t)), sorted(pdfs("AcademicCalendar")))
        self.assertEqual(re.findall(r'<th scope="row">([^<]+)</th>', t), ["2026-27", "2025-26", "2024-25", "2023-24", "2022-23"])
        for col in ["B.Tech., B.Arch., Dual Degree, Int. M.Sc.", "M.Sc., MA, MBA, M.Tech", "Ph.D., M.Tech. (by Research)"]:
            self.assertIn(col, words(t))

    def test_current_session_first(self):
        b = body(page("/Academic/AcademicCalendar/"))
        now = re.search(r'<ul class="cx-now">.*?</ul>', b, flags=re.S).group(0)
        self.assertEqual(len(re.findall(r"<li", now)), 3)
        self.assertTrue(all("/2026-27/" in h for h in hrefs(now)))


class TimeTable(unittest.TestCase):
    def test_every_time_table_by_session_and_semester(self):
        b = body(page("/Academic/AcademicTimeTable/"))
        t = re.search(r'<table class="cx-t cx-t--text cx-t--cal".*?</table>', b, flags=re.S).group(0)
        self.assertEqual(sorted(hrefs(t)), sorted(pdfs("AcademicTimeTable")))
        rows = re.findall(r'<th scope="row">([^<]+)</th>', t)
        self.assertEqual(rows[0], "2026-27")
        self.assertEqual(rows[-1], "2014-15")
        self.assertEqual(len(rows), 13)
        first = re.search(r"<tr><th scope=\"row\">2026-27</th>.*?</tr>", t, flags=re.S).group(0)
        self.assertIn("Not published", first)

    def test_autumn_link_goes_to_the_autumn_pdf(self):
        t = body(page("/Academic/AcademicTimeTable/"))
        row = re.search(r"<tr><th scope=\"row\">2025-26</th>(.*?)</tr>", t, flags=re.S).group(1)
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S)
        self.assertIn("07082025113730108", cells[0])
        self.assertIn("03012026115853159", cells[1])


class Holidays(unittest.TestCase):
    def test_every_holiday_with_its_date(self):
        off = official("Holidays")
        rows = re.findall(r"<tr>(.*?)</tr>", off, flags=re.S)[1:]
        self.assertGreater(len(rows), 20)
        b = body(page("/Academic/Holidays/"))
        t = re.search(r'<table class="cx-t cx-t--text cx-t--hol".*?</table>', b, flags=re.S).group(0)
        self.assertEqual(len(re.findall(r"<tr data-date=", t)), len(rows))
        for r in rows:
            cells = [words(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
            self.assertIn(cells[1], words(t))
            self.assertIn(cells[2], words(t))
        self.assertIn("Holiday List for 2026-27", words(b))

    def test_rows_carry_iso_dates_for_the_next_holiday(self):
        b = body(page("/Academic/Holidays/"))
        self.assertIn('<tr data-date="2026-01-26">', b)
        self.assertIn('id="cxNext" hidden', b)


class CertificateCourses(unittest.TestCase):
    def test_says_none_are_listed_and_points_to_continuing_education(self):
        b = body(page("/Academic/Certificate-Courses/"))
        self.assertIn("No certificate courses are listed", words(b))
        self.assertIn('href="/Research/ContinuingEducation/"', b)


class Scholarships(unittest.TestCase):
    def setUp(self):
        self.off = official("Scholarships_Financial_Assistance")
        self.b = body(page("/Student/Scholarships_Financial_Assistance/"))

    def test_every_scheme_in_official_order(self):
        names = [words(n) for n in re.findall(r'<button class="accordion-button[^"]*"[^>]*>(.*?)</button>', self.off, flags=re.S)]
        self.assertGreater(len(names), 30)
        got = [words(n) for n in re.findall(r'<summary><span class="cx-tile-t">(.*?)</span>', self.b, flags=re.S)]
        self.assertEqual(got, names)

    def test_every_detail_link_is_a_link(self):
        urls = set(re.findall(r"https?://[^\s\"<>‘’“”�]+", self.off))
        urls = {u.rstrip(".,") for u in urls if "nitrkl.ac.in" not in u}
        got = set(h.strip() for h in hrefs(self.b))
        missing = sorted(u for u in urls if u.strip() not in got)
        self.assertEqual(missing, [])

    def test_eligibility_and_benefits_kept(self):
        self.assertIn("100% Annual Tuition Fee Coverage", words(self.b))
        self.assertIn("Widows of deceased Armed Forces personnel", words(self.b))
        self.assertEqual(self.b.count("<dt>Eligibility Criteria</dt>"), len(re.findall(r"<summary>", self.b)))

    def test_alumni_scholarships_and_how_to_apply(self):
        t = re.search(r'<table class="cx-t cx-t--text cx-t--alum".*?</table>', self.b, flags=re.S).group(0)
        self.assertEqual(len(re.findall(r"<tr><td", t)), 8)
        self.assertIn("NITROAA Endowment Scholarship", words(t))
        path = re.search(r'<ol class="cx-path">.*?</ol>', self.b, flags=re.S).group(0)
        self.assertEqual(words(path).split(" "), ["NITRis", "Academic", "Scholarships", "Apply", "Scholarship"])

    def test_search_box_is_labelled(self):
        self.assertRegex(self.b, r'<label for="cxFind">[^<]+</label>')
        self.assertIn('data-cx-find="#cxSchs > details"', self.b)


class Office(unittest.TestCase):
    def setUp(self):
        self.off = official("AcademicOffice")
        self.b = body(page("/Academic/AcademicOffice/"))

    def test_groups_in_official_order(self):
        self.assertEqual(re.findall(r'<h2 class="cx-h2" id="og\d+">([^<]+)</h2>', self.b),
                         ["Dean", "Associate Dean", "Deputy/Assistant Registrar", "Office Staff"])

    def test_every_person_with_mail_and_phone(self):
        names = [n.strip() for n in re.findall(r'<span class="name">([^<]+)</span>', self.off)]
        self.assertEqual(len(names), 18)
        got = [words(n) for n in re.findall(r'<b class="cx-pp-n">(.*?)</b>', self.b)]
        self.assertEqual(got, names)
        for m in re.findall(r"fa-envelope\"></i>\s*([^<\s]+)", self.off):
            self.assertIn('href="mailto:%s"' % m, self.b)
        for t in re.findall(r"fa-phone\"></i>\s*([0-9-]+)", self.off):
            self.assertIn('href="tel:+91%s"' % t.lstrip("0").replace("-", ""), self.b)

    def test_photos_exist_with_exact_case(self):
        tracked = set(subprocess.run(["git", "ls-files", "nitrkl/media/docs"], cwd=ROOT, capture_output=True,
                                     text=True).stdout.split())
        srcs = re.findall(r'<img [^>]*src="([^"]+)"', self.b)
        self.assertGreater(len(srcs), 10)
        for s in srcs:
            self.assertIn("nitrkl" + s, tracked)
        self.assertNotIn("blank", " ".join(srcs))


class Forms(unittest.TestCase):
    def test_every_form_with_number_and_pdf(self):
        off = official("Forms")
        codes = [c.strip() for c in re.findall(r'<span class="sub-text">([^<]*)</span>', off)]
        titles = [words(t) for t in re.findall(r'<h4 class="smalltitle"[^>]*>(.*?)</h4>', off, flags=re.S)]
        self.assertEqual(len(titles), 19)
        b = body(page("/Student/Forms/"))
        t = re.search(r'<table class="cx-t cx-t--text cx-t--forms".*?</table>', b, flags=re.S).group(0)
        rows = re.findall(r"<tr data-q=.*?</tr>", t, flags=re.S)
        self.assertEqual(len(rows), 19)
        for r, c, ti, h in zip(rows, codes, titles, pdfs("Forms")):
            self.assertIn(ti, words(r))
            self.assertIn(c if c.strip("-") else "Not numbered", words(r))
            self.assertIn('href="%s"' % h, r)


if __name__ == "__main__":
    unittest.main()
