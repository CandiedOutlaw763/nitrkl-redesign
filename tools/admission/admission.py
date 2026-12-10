"""Builds the Admission page (/Academic/Admission/) in the Students/Academic look shared with Curricula and Syllabi.
Keeps the official page's four parts in order: rankings beside the gate photo, the four admission links, the quote.
Run from the repo root: python tools/admission/admission.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "curriculum"))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")
LIST = os.path.join(ROOT, "tools", "redesigned.txt")
REL = "/Academic/Admission/"

from shell import esc, wrap  # noqa: E402

# (number, ordinal suffix, line under it) copied from the official page; the first item has no number
RANKS = [
    (None, None, "Institution of National Importance", "status by Ministry of Education, Government of India"),
    ("13", "th", None, "in Engineering (NIRF 2025)"),
    ("2", "nd", None, "amongst all NIT in Engineering (NIRF 2025)"),
    ("7", "th", None, "in Architecture (NIRF 2025)"),
    ("9", "th", None, "in Sustainable Development Goals (SDG) NIRF 2025"),
    ("30", "th", None, "in research category (NIRF 2025)"),
    ("78", "th", None, "QS Asia University Ranking - 2025 (Southren East-Asia University)"),
    ("191", "th", None, "Times Higher Education Asia University Ranking - 2025"),
]

CARDS = [
    ("/Academic/UGProgramme/", "Undergraduate", "Programmes", "gallery3.webp"),
    ("/Academic/PGProgramme/", "Postgraduate", "Programmes", "gallery7.webp"),
    ("/Academic/ResearchProgramme/", "Research", "Programmes", "gallery5.webp"),
    ("/InternationalStudent/", "International", "Students", "gallery9.webp"),
]

GATE = "/media/assets/images/engineering-about.jpg.webp"


def rank_item(n, suf, lead, line):
    if n is None:
        return ('<li class="cx-rank cx-rank--lead"><b class="cx-rank-n">%s</b> <span>%s</span></li>'
                % (esc(lead), esc(line)))
    return ('<li class="cx-rank"><b class="cx-rank-n"><span class="cx-rank-w">Ranked </span>%s<sup>%s</sup></b> <span>%s</span></li>'
            % (n, suf, esc(line)))


def body_html():
    ranks = "".join(rank_item(*r) for r in RANKS)
    legacy = ('<section class="cx-sec cx-legacy" aria-labelledby="cxLegH">'
              '<h2 class="cx-h2" id="cxLegH"><span class="cx-kick">A legacy built on</span> quality and excellence</h2>'
              '<div class="cx-legacy-g"><ul class="cx-ranks">%s</ul>'
              '<img class="cx-gate" src="%s" alt="Main gate of NIT Rourkela" width="640" height="480" loading="lazy" decoding="async"/>'
              '</div></section>' % (ranks, GATE))
    cards = "".join('<li><a class="cx-lv" href="%s"><span class="cx-lv-img" style="background-image:url(\'/assets/images/%s\')"></span>'
                    '<span class="cx-lv-t"><b>%s</b><span>%s</span><span class="cx-lv-more">Explore</span></span></a></li>'
                    % (href, img, esc(t), esc(s), ) for href, t, s, img in CARDS)
    details = ('<section class="cx-sec cx-adm" aria-labelledby="cxAdmH"><h2 class="cx-h2" id="cxAdmH">Admission Details</h2>'
               '<ul class="cx-lvs cx-go">%s</ul></section>' % cards)
    quote = ('<figure class="cx-quote"><blockquote><p>Engineering is not only about making things work, '
             'but about making things work better.</p></blockquote><figcaption>Henry Petroski</figcaption></figure>')
    return legacy + details + quote


def page_html():
    return wrap(REL, "Admission",
                "Admission to undergraduate, postgraduate and research programmes at NIT Rourkela, an Institution of "
                "National Importance, and admission for international students.",
                "Undergraduate, postgraduate and research programmes, and admission for international students.",
                body_html(), source="https://www.nitrkl.ac.in/Academic/Admission/", photo="/assets/images/campus.jpeg",
                keywords="NIT Rourkela admission, undergraduate, postgraduate, Ph.D., international students, NIRF ranking")


def main():
    path = os.path.join(SITE, REL.strip("/"), "index.html")
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(page_html())
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    if REL not in have:
        with open(LIST, "a", encoding="utf8", newline="\n") as f:
            f.write(REL + "\n")
    print("wrote", path)


if __name__ == "__main__":
    main()
