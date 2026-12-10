"""Tests for tools/curriculum/parse.py, run against the real saved official data.
Run: python -m unittest discover tools/curriculum"""
import glob
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SITE = os.path.normpath(os.path.join(HERE, "..", "..", "nitrkl"))

from parse import read_json, load_programmes, parse_syllabus  # noqa: E402

P = {p["id"]: p for p in load_programmes(SITE)}
SYL = {}
for f in glob.glob(os.path.join(SITE, "_q", "syllabus", "b*.json")):
    SYL.update({int(k): v for k, v in read_json(f).items()})


class Programmes(unittest.TestCase):
    def test_count(self):
        self.assertEqual(len(P), 89)

    def test_biomedical(self):
        p = P[1]
        self.assertEqual((p["name"], p["level"], p["years"], p["dept_code"]), ("Biomedical Engineering", "B.Tech.", 4, "BM"))
        self.assertEqual(p["slug"], "biomedical-engineering-btech")
        self.assertEqual([len(s["courses"]) for s in p["semesters"]], [8, 8, 7, 8, 4, 5, 3, 1])
        self.assertEqual(sum(float(c["credits"]) for s in p["semesters"] for c in s["courses"]), 98)
        c = p["semesters"][0]["courses"][0]
        self.assertEqual(c, {"code": "EC1000", "name": "Basic Electronics Engineering", "ltp": "3-0-0", "credits": "3", "sid": 5682, "lab": False})
        self.assertEqual(sum(c["lab"] for s in p["semesters"] for c in s["courses"]), 19)

    def test_no_semester_programmes(self):
        self.assertEqual(sorted(i for i, p in P.items() if not p["semesters"]),
                         [163, 164, 165, 166, 167, 168, 169, 170, 172, 184, 185, 186, 187, 188, 194, 196, 197, 198])

    def test_slugs_unique(self):
        self.assertEqual(len({p["slug"] for p in P.values()}), 89)

    def test_part_time_slug(self):
        self.assertEqual(P[164]["slug"], "geotechnical-engineering-mtech-part-time")

    def test_lists_kept(self):
        self.assertTrue(any(l["title"] == "List of Elective Courses" for l in P[1]["lists"]))


class Syllabi(unittest.TestCase):
    def test_ma1003(self):
        s = parse_syllabus(8243, SYL[8243])
        self.assertEqual((s["code"], s["name"], s["ltp"], s["credits"], s["nature"]), ("MA1003", "Mathematics - I", "3-0-0", "3", "Theory"))
        self.assertEqual([(m["n"], m["hours"], m["title"]) for m in s["modules"]],
                         [(1, 16, "Differential Calculus"), (2, 10, "Integral Calculus"), (3, 10, "Vector Calculus")])
        self.assertIn("Rolle’s Theorem", s["modules"][0]["text"])
        self.assertEqual(len(s["outcomes"]), 5)
        self.assertTrue(s["outcomes"][0].startswith("CO1:"))
        self.assertEqual(len(s["objectives"]), 4)

    def test_all_syllabi_parse(self):
        self.assertEqual(len(SYL), 3644)
        parsed = [parse_syllabus(k, v) for k, v in SYL.items()]
        self.assertTrue(all(s["code"] for s in parsed if s["found"]))
        # the official site itself answers "Course Syllabus Not Found!!" for these
        self.assertEqual(sum(not s["found"] for s in parsed), 925)

    def test_numbered_rows_become_modules(self):
        rec = {"t": "XX1000: Test", "b": '<h2 id="syllabus">Syllabus</h2><table><tr><td>Module 1 :</td><td><p>Module I: Basics (8 hours) Text one</p></td></tr>'
                                         '<tr><td>Module 2 :</td><td><p>Second part</p></td></tr></table>'}
        s = parse_syllabus(1, rec)
        self.assertEqual([(m["n"], m["hours"], m["title"], m["text"]) for m in s["modules"]],
                         [(1, 8, "Basics", "Text one"), (2, None, "", "Second part")])

    def test_unsplittable_module_text_kept(self):
        rec = {"t": "XX1000: Test", "b": '<p><b>Subject {L-T-P / C} :</b> XX1000 : Test { 3-0-0 / 3}</p><h2 id="syllabus">Syllabus</h2>'
                                         '<table><tr><td>Module 1 :</td><td><p>Plain text without hours</p></td></tr></table>'}
        s = parse_syllabus(1, rec)
        self.assertEqual(s["modules"], [])
        self.assertEqual(s["raw_syllabus"], "Plain text without hours")


if __name__ == "__main__":
    unittest.main()


class Rebuild(unittest.TestCase):
    def test_departments_survive_a_rebuilt_hub(self):
        # after a build the hub is our own page; departments must still resolve for every programme
        again = {p["id"]: p for p in load_programmes(SITE)}
        self.assertTrue(all(p["dept_code"] and p["dept"] for p in again.values()))
        self.assertEqual(again[1]["dept_code"], "BM")
