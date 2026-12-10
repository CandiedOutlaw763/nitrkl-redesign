"""Writes the explorer's data files under nitrkl/_q/curriculum/ and points the programme entries of the
site search (nitrkl/_q/search.json) at the new programme pages."""
import json
import os
import shutil

from parse import load_programmes, load_syllabi, read_json


def _dump(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def appearances(programmes):
    """{sid: (first course dict seen, [[programme id, semester or 0], ...])} in programme and semester order."""
    out = {}
    for p in programmes:
        groups = [(s["n"], s["courses"]) for s in p["semesters"]] + [(0, l["courses"]) for l in p["lists"]]
        for n, courses in groups:
            for c in courses:
                if c["sid"] is None:
                    continue
                first, where = out.setdefault(c["sid"], (c, []))
                if [p["id"], n] not in where:
                    where.append([p["id"], n])
    return out


def emit_all(site):
    q = os.path.join(site, "_q")
    out = os.path.join(q, "curriculum")
    if os.path.isdir(out):
        shutil.rmtree(out)
    programmes = load_programmes(site)
    syllabi = load_syllabi(site)
    seen = appearances(programmes)

    _dump(os.path.join(out, "programmes.json"),
          [[p["id"], p["slug"], p["name"], p["level"], p["years"], p["dept_code"]] for p in programmes])
    for p in programmes:
        _dump(os.path.join(out, "p", "%d.json" % p["id"]),
              {"id": p["id"], "slug": p["slug"], "name": p["name"], "level": p["level"],
               "sems": [[s["n"], [[c["sid"], c["code"], c["name"]] for c in s["courses"]]] for s in p["semesters"]]})

    _dump(os.path.join(out, "courses.json"), {
        "p": {str(p["id"]): [p["name"], p["level"], p["slug"]] for p in programmes},
        "c": [[sid, c["code"], c["name"], c["ltp"], c["credits"], where] for sid, (c, where) in sorted(seen.items())],
    })

    buckets = {}
    for sid, s in syllabi.items():
        rec = dict(s)
        c, where = seen.get(sid, (None, []))
        if c:  # the official tables name every course, including those whose syllabus page says "not found"
            for k in ("code", "name", "ltp", "credits"):
                rec[k] = rec[k] or c[k]
        rec["in"] = where
        buckets.setdefault(sid % 256, {})[str(sid)] = rec
    for k, b in buckets.items():
        _dump(os.path.join(out, "syl", "b%d.json" % k), b)

    by_id = {p["id"]: p for p in programmes}
    by_url = {"/Academic/Curriculum/%s/" % p["slug"]: p for p in programmes}
    search_path = os.path.join(q, "search.json")
    search = read_json(search_path)
    updated = 0
    for e in search:  # repeatable: a rebuild finds the entries again by their new address
        p = by_id[int(e["u"].split("=", 1)[1])] if e["u"].startswith("/Academic/Curriculum/?id=") else by_url.get(e["u"])
        if p:
            e["u"] = "/Academic/Curriculum/%s/" % p["slug"]
            e["t"] = "%s, %s" % (p["name"], p["level"])
            updated += 1
    _dump(search_path, search)

    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(out) for f in fs)
    print("curriculum data: %.1f MB" % (size / 1048576))
    return {"programmes": len(programmes), "courses": len(seen), "syllabi": len(syllabi), "search_updated": updated}
