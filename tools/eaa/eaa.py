"""Builds the Centre for Extra Academic Activity page (/EAA/) from the official copy saved in tools/eaa/official/, in the
look shared with the Academic, Health Centre and department pages. Keeps the official order and wording: the two
paragraphs (extra academic activities, value-added courses), then Head of Centre and Office Address side by side.
Run from the repo root: python tools/eaa/eaa.py"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "curriculum"))
sys.path.insert(0, os.path.join(HERE, "..", "academic"))
sys.path.insert(0, os.path.join(HERE, "..", "healthcentre"))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")
LIST = os.path.join(ROOT, "tools", "redesigned.txt")

from shell import esc, wrap  # noqa: E402
from academic import tracked, words  # noqa: E402
from healthcentre import person, sec, tel, testi  # noqa: E402

OFF = "https://www.nitrkl.ac.in"
REL = "/EAA/"
HERO = "/assets/images/gallery6-hd.webp"  # a campus photo (the official banner is not in our copy)
# per paragraph: card id, icon, and where in the official sentence the named activities / fields are
CARDS = [("eaaAct", "people", r"Engaging in (.*?) fosters"),
         ("eaaVac", "mortarboard", r"emerging fields such as (.*?)\.")]


def official():
    with open(os.path.join(HERE, "official", "EAA.html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    return s[s.index('<div class="item-left">'):s.index('<div class="item-right">')]


def title(phrase):
    """'Value-added courses' -> 'Value-Added Courses'."""
    return re.sub(r"(^|[\s-])([a-z])", lambda m: m.group(1) + m.group(2).upper(), phrase)


def tags(text, pattern):
    """The items the official sentence names: 'NCC, Physical Education, Yoga, and NSS or volunteer work' -> 4 items."""
    found = re.search(pattern, text).group(1)
    return [t for t in re.split(r",\s*(?:and\s+|or\s+)?|\s+and\s+", found) if t]


def parts():
    s = official()
    paras = []
    for p in re.findall(r"<p>(.*?)</p>", s, flags=re.S):
        paras.append((words(re.search(r"<b>(.*?)</b>", p, flags=re.S).group(1)), words(p)))
    cards = [testi(c) for c in re.split(r'<div class="testi-wrap', s)[1:]]
    heads = [words(h) for h in re.findall(r'<h4 class="heading">(.*?)</h4>', s, flags=re.S)]
    return paras, heads, cards


def address(name, lines):
    out = "<b>%s</b>" % esc(name)
    for kind, v in lines:
        if kind == "d":
            out += "<span>%s</span>" % esc(v)
        elif kind == "tel":
            out += '<a href="tel:%s"><span class="cx-vh">Phone </span>%s</a>' % (tel(v), esc(v))
        else:
            out += '<a href="mailto:%s"><span class="cx-vh">Email </span>%s</a>' % (esc(v), esc(v))
    return '<address class="hc-addr">%s</address>' % out


def body():
    paras, heads, cards = parts()
    out = ['<div class="dp-vm eaa-vm">']
    for (cid, icon, pattern), (bold, text) in zip(CARDS, paras):
        out.append('<section class="dp-vm-c" aria-labelledby="%s"><h2 class="cx-h2" id="%s"><i class="bi bi-%s" '
                   'aria-hidden="true"></i>%s</h2><div class="cx-txt"><p>%s</p></div><ul class="eaa-tags" '
                   'aria-label="Named in the text">%s</ul></section>'
                   % (cid, cid, icon, esc(title(bold)), esc(text),
                      "".join('<li class="eaa-tag">%s</li>' % esc(t) for t in tags(text, pattern))))
    out.append("</div>")
    (src, name, lines), (_, oname, olines) = cards
    src = re.sub(r"^https?://(www\.)?nitrkl\.ac\.in", "", src or "")
    out.append('<div class="hc-two eaa-two">'
               + sec("eaaHead", heads[0], '<ul class="cx-people cx-people--lead">%s</ul>'
                     % person(src or "blank", name, lines, tracked()))
               + sec("eaaAddr", heads[1], address(oname, olines))
               + "</div>")
    return "".join(out)


def page():
    return wrap(REL, "Centre for Extra Academic Activity",
                "The Centre for Extra Academic Activity of NIT Rourkela: NCC, NSS, Physical Education, Yoga and value-added "
                "courses that build life skills beside academic learning.",
                "Life skills beside the classroom: NCC, NSS, physical education, yoga and value-added courses.", body(),
                source=OFF + REL, photo=HERO,
                keywords="NIT Rourkela, Centre for Extra Academic Activity, EAA, NCC, NSS, Physical Education, Yoga, "
                         "value-added courses")


def main():
    with open(os.path.join(SITE, "EAA", "index.html"), "w", encoding="utf8", newline="\n") as f:
        f.write(page())
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    if REL not in have:
        with open(LIST, "a", encoding="utf8", newline="\n") as f:
            f.write(REL + "\n")
    print("wrote", REL)


if __name__ == "__main__":
    main()
