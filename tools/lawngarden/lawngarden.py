"""Builds the Lawn and Garden pages from the official content saved in tools/lawngarden/official/, in the look shared
with the Academic and Health Centre pages: About, Activities, Important Documents and Committee Members.
Keeps the official order and wording (both About paragraphs are kept as the official page has them). Recent activities
become a timeline by year with their photos and reports; the committee page, empty on the official site, says so.
Run from the repo root: python tools/lawngarden/lawngarden.py"""
import os
import re
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "curriculum"))
sys.path.insert(0, os.path.join(HERE, "..", "academic"))
sys.path.insert(0, os.path.join(HERE, "..", "healthcentre"))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")
LIST = os.path.join(ROOT, "tools", "redesigned.txt")

from shell import esc, wrap  # noqa: E402
from academic import related, tracked, words  # noqa: E402
from healthcentre import intro, person, sec, testi  # noqa: E402

OFF = "https://www.nitrkl.ac.in"
LG = "/LawnGarden/"
PHOTO = "/assets/images/lawngarden-banner.webp"  # the official Lawn and Garden banner (about-banner.jpg on nitrkl.ac.in)
RELATED = [(LG, "About"), (LG + "Activities/", "Activities"), (LG + "Documents/", "Documents"), (LG + "Members/", "Committee Members")]
LEAF = ('<svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true" focusable="false"><path fill="currentColor" '
        'd="M20 3c-7.5 0-13 3.6-14.6 9.4-.5 1.8-.5 3.6 0 5.2L3 20l1.4 1.4 2.4-2.4c1.6.5 3.4.5 5.2 0C17.4 17.4 21 12 21 4.5V3h-1zm-8.6 '
        '14.2c-1 .3-2 .3-3 .1l6.3-6.3-1.4-1.4-6.3 6.3c-.2-1-.2-2 .1-3C8.4 8.7 12.6 5.6 19 5c-.6 6.4-3.7 10.6-7.6 12.2z"/></svg>')


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        return re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)


def in_git():
    """Every tracked file under nitrkl/, as site paths without the leading slash (exact letter case)."""
    out = subprocess.run(["git", "-C", ROOT, "ls-files", "nitrkl/media"], capture_output=True, text=True, encoding="utf8").stdout
    return set(l[len("nitrkl/"):] for l in out.splitlines())


def absu(h):
    return OFF + h if h.startswith("/") else h


def pic_in_charge():
    s = official("index")
    return testi(re.search(r'<div class="testi-wrap.*', s, flags=re.S).group(0))


# ---------- About ----------
def about():
    s = official("index")
    ps = [words(p) for p in re.findall(r"<p>(.*?)</p>", s, flags=re.S)]
    src, name, lines = pic_in_charge()
    title = words(re.search(r"<h4[^>]*>(.*?)</h4>", s, flags=re.S).group(1))
    return (intro(ps[0]) + "".join('<p class="lg-p">%s</p>' % esc(p) for p in ps[1:])
            + sec("lgPic", title, '<ul class="cx-people cx-people--lead">%s</ul>' % person(src, name, lines, tracked())))


# ---------- Activities ----------
def activities():
    s = official("Activities")
    lead = words(re.search(r"<p>(.*?)</p>", s, flags=re.S).group(1))
    duties = [words(li) for li in re.findall(r"<li>(.*?)</li>", s, flags=re.S)]
    have = in_git()
    feat, years = [], {}
    for c in re.split(r'<div class="testi-wrap', s)[1:]:
        src = re.search(r'<img src="([^"]+)"', c).group(1)
        title = words(re.search(r'<div class="desc">(.*?)</div>', c, flags=re.S).group(1))
        when = re.search(r"<span>(.*?)</span>", c)
        desc = words(re.search(r'<div class="designation">\s*([^<]*?)\s*<a ', c).group(1))
        pdf = absu(re.search(r'href="([^"]+\.pdf)"', c).group(1))
        local = "media" + src + ".webp"
        img = ('<img class="lg-ev-p" src="/%s" alt="" width="96" height="96" loading="lazy"/>' % local if local in have else
               '<span class="lg-ev-p lg-ev-p--none">%s</span>' % LEAF)
        if when:
            d = datetime.strptime(words(when.group(1)), "%B %d, %Y")
            t = '<time datetime="%s">%s</time>' % (d.strftime("%Y-%m-%d"), esc(words(when.group(1))))
        h = "h4" if when else "h3"
        li = ('<li class="lg-ev%s">%s<div class="lg-ev-b"><%s class="lg-ev-t">%s</%s>%s<p>%s</p>'
              '<a class="lg-ev-pdf" href="%s">Read the report<span class="cx-vh"> on %s</span> '
              '<abbr title="Portable Document Format">PDF</abbr></a></div></li>'
              % ("" if when else " lg-ev--feat", img, h, esc(title), h, t if when else "", esc(desc), esc(pdf), esc(title)))
        if when:
            years.setdefault(d.year, []).append(li)
        else:
            feat.append(li)
    timeline = "".join('<div class="lg-yr-g"><h3 class="lg-yr" id="lgY%d">%d</h3><ul class="lg-evs">%s</ul></div>' % (y, y, "".join(v))
                       for y, v in sorted(years.items(), reverse=True))
    rec = words(re.search(r'<h2 class="heading">(.*?)</h2>', s, flags=re.S).group(1))
    return (intro(lead)
            + '<ol class="lg-duties">%s</ol>' % "".join('<li class="lg-duty">%s</li>' % esc(d) for d in duties)
            + sec("lgRec", rec, '<ul class="lg-evs lg-evs--feat">%s</ul><div class="lg-tl">%s</div>' % ("".join(feat), timeline)))


# ---------- Important Documents ----------
def documents():
    s = official("Documents")
    docs = re.findall(r'<h4 class="smalltitle">(.*?)</h4>.*?href="([^"]+)"', s, flags=re.S)
    lis = "".join('<li><a class="cx-doc" href="%s"><span class="cx-doc-i" aria-hidden="true">PDF</span>'
                  '<span class="cx-doc-t">%s</span><span class="cx-doc-m">Download<span class="cx-vh"> (PDF)</span></span></a></li>'
                  % (esc(absu(h)), esc(words(t))) for t, h in docs)
    return '<section class="cx-sec"><ul class="cx-docs">%s</ul></section>' % lis


# ---------- Committee Members (the official page has no one listed) ----------
def members():
    assert not words(official("Members")), "the official page lists members now: build it"
    src, name, lines = pic_in_charge()
    mail = [v for k, v in lines if k == "mail"][0]
    return ('<section class="cx-sec" aria-labelledby="lgM1"><div class="cx-empty"><h2 class="cx-h2" id="lgM1">'
            'No committee members are listed right now</h2>'
            '<p>The official Committee Members page has no names on it at the moment. For anything about the lawns, gardens '
            'and trees on campus, write to the Professor in charge, %s, at <a href="mailto:%s">%s</a>.</p>'
            '<p><a class="cx-btn cx-btn--solid" href="%s">About the Lawn and Garden committee</a></p>'
            '</div></section>' % (esc(name), esc(mail), esc(mail), LG))


PAGES = [
    (LG, "Lawn and Garden",
     "The Lawn and Garden committee of NIT Rourkela looks after the vegetation, trees and gardens of the campus.",
     "The committee that looks after the trees, lawns and gardens of the campus since 2003.", about),
    (LG + "Activities/", "Activities",
     "What the NIT Rourkela Lawn and Garden committee does, and its plantation drives and garden projects with reports.",
     "What the committee does, and its plantation drives and garden projects over the years.", activities),
    (LG + "Documents/", "Important Documents",
     "Lawn and Garden rules of NIT Rourkela: penalties and maintenance of quarter premises, as PDFs.",
     "Rules on penalties and on looking after the premises of quarters.", documents),
    (LG + "Members/", "Committee Members",
     "Members of the Lawn and Garden committee of NIT Rourkela.",
     "Who sits on the Lawn and Garden committee.", members),
]


def all_pages():
    pages = {}
    for rel, title, desc, lede, build in PAGES:
        body = build() + related(RELATED, rel)
        pages[rel] = wrap(rel, title, desc, lede, body, source=OFF + rel, photo=PHOTO,
                          keywords="NIT Rourkela, Lawn and Garden, %s, campus, trees, plantation" % title)
    return pages


def main():
    pages = all_pages()
    for rel, page in pages.items():
        with open(os.path.join(SITE, rel.strip("/"), "index.html"), "w", encoding="utf8", newline="\n") as f:
            f.write(page)
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    new = [rel for rel in pages if rel not in have]
    if new:
        with open(LIST, "a", encoding="utf8", newline="\n") as f:
            f.write("".join(rel + "\n" for rel in new))
    print("%d pages, %d added to redesigned.txt" % (len(pages), len(new)))


if __name__ == "__main__":
    main()
