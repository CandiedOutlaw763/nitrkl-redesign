"""Tests for tools/curriculum/emit.py, run on a temporary copy of the site data."""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SITE = os.path.normpath(os.path.join(HERE, "..", "..", "nitrkl"))

from emit import emit_all  # noqa: E402
from parse import read_json  # noqa: E402


class Emit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        q = os.path.join(cls.tmp, "_q")
        os.makedirs(os.path.join(cls.tmp, "Academic", "CurriculaSyllabi"))
        shutil.copy(os.path.join(SITE, "Academic", "CurriculaSyllabi", "index.html"), os.path.join(cls.tmp, "Academic", "CurriculaSyllabi"))
        for d in ("academic-curriculum", "syllabus"):
            shutil.copytree(os.path.join(SITE, "_q", d), os.path.join(q, d))
        for f in ("academic-curriculum.json", "search.json"):
            shutil.copy(os.path.join(SITE, "_q", f), q)
        cls.counts = emit_all(cls.tmp)
        cls.q = q
        cls.courses = read_json(os.path.join(q, "curriculum", "courses.json"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_counts(self):
        self.assertEqual(self.counts["programmes"], 89)
        self.assertEqual(self.counts["syllabi"], 3644)
        self.assertEqual(self.counts["search_updated"], 89)

    def test_every_table_sid_in_courses(self):
        sids = {row[0] for row in self.courses["c"]}
        for p in read_json(os.path.join(self.q, "curriculum", "programmes.json")):
            pj = read_json(os.path.join(self.q, "curriculum", "p", "%d.json" % p[0]))
            for _, rows in pj["sems"]:
                for r in rows:
                    self.assertIn(r[0], sids)

    def test_ma1003_taught_in_26(self):
        row = next(r for r in self.courses["c"] if r[0] == 8243)
        self.assertEqual(row[1:5], ["MA1003", "Mathematics - I", "3-0-0", "3"])
        self.assertEqual(len({a[0] for a in row[5]}), 26)

    def test_syllabus_bucket_has_context(self):
        b = read_json(os.path.join(self.q, "curriculum", "syl", "b%d.json" % (8243 % 256)))
        rec = b["8243"]
        self.assertEqual(rec["code"], "MA1003")
        self.assertIn([1, 1], rec["in"])

    def test_not_found_syllabus_named_from_tables(self):
        b = read_json(os.path.join(self.q, "curriculum", "syl", "b%d.json" % (7936 % 256)))
        rec = b["7936"]
        self.assertFalse(rec["found"])
        if rec["in"]:
            self.assertTrue(rec["code"] and rec["name"])

    def test_search_rewritten(self):
        s = read_json(os.path.join(self.q, "search.json"))
        self.assertEqual(len(s), 10067)
        self.assertFalse(any(e["u"].startswith("/Academic/Curriculum/?id=") for e in s))
        e = next(e for e in s if e["u"] == "/Academic/Curriculum/biomedical-engineering-btech/")
        self.assertEqual(e["t"], "Biomedical Engineering, B.Tech.")
        self.assertTrue(e["x"].startswith("Biomedical Engineering (B.Tech. - 4yrs) Programme Outcomes"))


if __name__ == "__main__":
    unittest.main()
