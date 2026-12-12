"""GIGW 5.1.6 (and DBIM checklist 31, thumbnails under 100 KB) for our pages that are not written by a builder in tools/ (faculty profiles, Research, CIPR, Purchase
and Works, Job Openings and the rest): adds '(PDF, 1.2 MB)' inside every file link in the page body that does not
already say its size, the same way shell.wrap() does for built pages. Safe to run again: sized links are skipped.

Usage: python tools/curriculum/sizepages.py nitrkl/A/index.html nitrkl/B/index.html ...   (or --from FILE)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shell  # noqa: E402


def body_span(s):
    a = s.find('id="ipBody"')
    if a > 0:
        a = s.index(">", a) + 1
        return a, s.index('<div class="ip-wrap ip-foot">', a)
    a = s.find("<main")
    return (s.index(">", a) + 1, s.index("</main>", a)) if a >= 0 else (None, None)


def run(paths):
    changed = 0
    for p in paths:
        s = open(p, encoding="utf8").read()
        a, b = body_span(s)
        if a is None:
            continue
        t = s[:a] + shell.outside(shell.sized(shell.thumbs(s[a:b]))) + s[b:]
        if t != s:
            open(p, "w", encoding="utf8", newline="").write(t)
            changed += 1
    return changed


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--from"]:
        args = [l.strip() for l in open(args[1], encoding="utf8") if l.strip()]
    print("pages changed:", run(args))
