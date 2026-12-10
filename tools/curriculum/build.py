"""Builds the Curricula and Syllabi explorer: data files, then pages.
Run from the repo root: python tools/curriculum/build.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SITE = os.path.normpath(os.path.join(HERE, "..", "..", "nitrkl"))
LIST = os.path.normpath(os.path.join(HERE, "..", "redesigned.txt"))

from emit import emit_all  # noqa: E402
from pages import write_pages  # noqa: E402


def main():
    print(emit_all(SITE))
    pages = write_pages(SITE)
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    new = [rel for rel in pages if rel not in have]
    if new:
        with open(LIST, "a", encoding="utf8", newline="\n") as f:
            f.write("".join(rel + "\n" for rel in new))
    print("%d pages, %d added to redesigned.txt" % (len(pages), len(new)))


if __name__ == "__main__":
    main()
