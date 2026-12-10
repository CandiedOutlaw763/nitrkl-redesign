"""Links the shared polish layer (assets/site/polish.css + polish.js) into the pages of our own redesigned sections:
Transcript, TIIR, HPC, Industrial Consultancy, Research, CIPR, Faculty and Staff, SRICCE, Purchase and Works, Job Openings.
Faculty profile pages (/<DEPT>/~id/) and other teams' pages are left alone. Safe to run again after any section rebuild:
python tools/polish/apply.py"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")
LIST = os.path.join(ROOT, "tools", "redesigned.txt")
OURS = re.compile(r"^/(AIIR|TIIR|HPCRkl|Resources/IndustrialConsultancy|Research|CIPR|FacultyStaff|SRICCE|PurchaseSection|Career)/")
CSS = '<link href="/assets/site/polish.css" rel="stylesheet"/>'
JS = '<script src="/assets/site/polish.js" defer></script>'


def targets():
    with open(LIST, encoding="utf8") as f:
        rels = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    seen, out = set(), []
    for rel in rels:
        if OURS.match(rel) and "~" not in rel and rel not in seen:
            seen.add(rel)
            out.append(rel)
    return out


def polish_html(page):
    add = "".join(x + "\n" for x in (CSS, JS) if x not in page)
    if not add:
        return page
    i = page.index("</head>")
    return page[:i] + add + page[i:]


def main():
    changed = 0
    for rel in targets():
        path = os.path.join(SITE, rel.strip("/"), "index.html")
        with open(path, encoding="utf8") as f:
            page = f.read()
        new = polish_html(page)
        if new != page:
            with open(path, "w", encoding="utf8", newline="") as f:
                f.write(new)
            changed += 1
    print("%d pages, %d updated" % (len(targets()), changed))


if __name__ == "__main__":
    main()
