"""Builds the Student Activity Centre pages (/SAC/...) from the official copies saved in tools/sac/official/, in the
look shared with the Academic, Health Centre and department pages. Keeps the official order and wording.
Pages: About (/SAC/), the four societies (Technical, Games and Sports, Film and Music, Literary and Cultural) and Events.
SAC Management (/SAC/Management/) is Vabya's page and is not built here.
Run from the repo root: python tools/sac/sac.py"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cdc"))
import cdc  # noqa: E402
from cdc import address, esc, intro, person, sec, tracked, words, wrap  # noqa: E402

ROOT = cdc.ROOT
SITE = cdc.SITE
LIST = cdc.LIST
OFF = "https://www.nitrkl.ac.in"
HERO = "/assets/images/gallery5-hd.webp"  # a campus photo (the official banner is the site-wide generic one)
KEYS = "NIT Rourkela, Student Activity Centre, SAC, student societies, clubs, extra-curricular activities"
# the four societies, in the official menu order: address, name, icon
SOCIETIES = [("/SAC/TE/", "Technical Society", "cpu"), ("/SAC/GS/", "Games and Sports Society", "award"),
             ("/SAC/FM/", "Film and Music Society", "star"), ("/SAC/LC/", "Literary and Cultural Society", "book")]


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    return s[s.index('<div class="item-left">'):s.index('<div class="item-right">')]


def none(text):
    return '<div class="cx-none"><p>%s</p></div>' % esc(text)


# ---------- About (/SAC/) ----------

def about_body():
    s = official("index")
    text = words(re.search(r"<p>(.*?)</p>", s, flags=re.S).group(1))
    (src, name, href, lines), (_, oname, _, olines) = cdc.cards_in(s)
    h = cdc.heads(s)
    tiles = "".join('<li><a href="%s"><i class="bi bi-%s" aria-hidden="true"></i><span class="cx-pl-l">Society</span>'
                    '<span class="cx-pl-n">%s</span></a></li>' % (rel, icon, esc(n)) for rel, n, icon in SOCIETIES)
    return (intro(text)
            + sec("sacSoc", "The Four Societies", '<ul class="cx-tiles sac-socs">%s</ul>' % tiles)
            + '<div class="hc-two sac-two">'
            + sec("sacHead", h[0], '<ul class="cx-people cx-people--lead">%s</ul>' % person(src, name, href, lines, tracked()))
            + sec("sacAddr", h[1], address(oname, olines))
            + "</div>")


# ---------- the societies ----------

def rich(html):
    """Official paragraphs and lists, in order."""
    out = ""
    for tag, inner in re.findall(r"<(p|ul)[^>]*>(.*?)</\1>", html, flags=re.S):
        if tag == "p":
            out += "<p>%s</p>" % esc(words(inner))
        else:
            out += '<ul class="dp-list">%s</ul>' % "".join("<li>%s</li>" % esc(words(li))
                                                           for li in re.findall(r"<li>(.*?)</li>", inner, flags=re.S))
    return out


def society(key):
    """{"intro": [paragraph], "parts": [(heading, html)], "clubs": [card html], "vp_head": str, "vps": [card]}"""
    s = official(key)
    bits = re.split(r'<h4 class="heading(?: m-2)?">(.*?)</h4>', s, flags=re.S)
    paras = [words(p) for p in re.findall(r"<p>(.*?)</p>", bits[0], flags=re.S) if words(p)]
    secs = [(words(bits[i]).strip(), bits[i + 1]) for i in range(1, len(bits), 2)]
    names = [h for h, _ in secs]
    assert names[-2:] == ["Clubs", "Vice President"], names
    clubs = re.findall(r'<div class="(?:testi-item1|testi-wrap)', secs[-2][1])
    return {"intro": paras, "parts": [(h, rich(html)) for h, html in secs[:-2]], "clubs": clubs, "vp_head": secs[-1][0],
            "vps": cdc.cards_in(secs[-1][1], "testi-item1")}


def society_body(key):
    so = society(key)
    out = intro(so["intro"][0])
    if so["intro"][1:]:
        out += '<div class="cx-txt sac-txt">%s</div>' % "".join("<p>%s</p>" % esc(p) for p in so["intro"][1:])
    for i, (h, html) in enumerate(so["parts"]):
        out += sec("sac%sP%d" % (key, i), h, '<div class="cx-txt sac-txt">%s</div>' % html)
    assert not so["clubs"], "the official %s page now lists clubs: build them" % key
    out += sec("sac%sClubs" % key, "Clubs", none("The official page lists no clubs at present."))
    have = tracked()
    out += sec("sac%sVP" % key, so["vp_head"], '<ul class="cx-people">%s</ul>' % "".join(person(*c, have) for c in so["vps"]))
    return out


# ---------- Events ----------

def events_body():
    s = official("Events")
    assert not re.sub(r"<[^>]+>|\s", "", s), "the official Events page now has content: build it"
    return sec("sacEv", "Events", none("The official page lists no events at present."))


PAGES = [("/SAC/", "Student Activity Centre",
          "The Student Activity Centre of NIT Rourkela is the central hub for student activities, organisations, events, "
          "sports and recreation, organised into four societies and their satellite clubs.",
          "The hub for student societies, clubs, events, sports and recreation.", about_body)]
LEDES = {"TE": "Technical innovation and entrepreneurship, through satellite clubs, workshops and a techno-management festival.",
         "GS": "Games and sports for every student, from coaching sessions to inter-NIT tournaments.",
         "FM": "Music, dance and film: training, screenings, music nights and a film festival.",
         "LC": "Literary, drama and cultural activities, and NITRUTSAV every February."}
for rel, name, _ in SOCIETIES:
    key = rel.strip("/").split("/")[1]
    PAGES.append((rel, name, "The %s of the Student Activity Centre, NIT Rourkela: what it does and its vice presidents." % name,
                  LEDES[key], (lambda k: lambda: society_body(k))(key)))
PAGES.append(("/SAC/Events/", "Events", "Events of the Student Activity Centre, NIT Rourkela.",
              "Events of the Student Activity Centre.", events_body))


def page(rel):
    for r, title, desc, lede, body in PAGES:
        if r == rel:
            return wrap(r, title, desc, lede, body(), source=OFF + r, photo=HERO, keywords=KEYS)
    raise KeyError(rel)


def main():
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    for rel, *_ in PAGES:
        with open(os.path.join(SITE, rel.strip("/"), "index.html"), "w", encoding="utf8", newline="\n") as f:
            f.write(page(rel))
        if rel not in have:
            with open(LIST, "a", encoding="utf8", newline="\n") as f:
                f.write(rel + "\n")
        print("wrote", rel)


if __name__ == "__main__":
    main()
