"""Builds the Centre for Automation Technology page (/CAT/) from the official copy saved in tools/cat/official/, in the
look shared with the Academic, Health Centre and department pages. Keeps the official order and wording: About,
Mission, Vision, What We Do, Head of Centre, Scientific Officers, Technical Assistants and the contact line.
Run from the repo root: python tools/cat/cat.py"""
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
from healthcentre import intro, person, sec, testi  # noqa: E402

OFF = "https://www.nitrkl.ac.in"
REL = "/CAT/"
HERO = "/assets/images/gallery4-hd.webp"  # a campus photo (the official banner is the site-wide generic one)
FIG = "/media/assets/images/about.jpg.webp"  # the official "About CAT" photo
# What We Do: one icon per service, in the official order
ICONS = ["cpu", "briefcase", "globe", "mortarboard"]


def official():
    with open(os.path.join(HERE, "official", "CAT.html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    return s[s.index('<article class="about-nitr">'):s.index("</article>")]


def blocks(s):
    """The official h4 sections, in order: [(heading, html)]."""
    parts = re.split(r'<h4 class="heading">(.*?)</h4>', s, flags=re.S)
    return [(words(parts[i]), parts[i + 1]) for i in range(1, len(parts), 2)]


def phone(text):
    """An official phone line. One officer's reads "0661 246 0661-2462752": a full number with a stray prefix in front;
    the full number in it is the one shown and dialled."""
    full = re.findall(r"0661[- ]?\d{3}[- ]?\d{4}(?![\d-])", text)
    return full[-1] if full else text


def officer(block):
    """Name, photo, designation, phone and email of one official testi-item1 card."""
    src = re.search(r'<img src="([^"]+)"', block)
    name = words(re.search(r'<span class="name">(.*?)</span>', block, flags=re.S).group(1))
    lines = [("d", words(d)) for d in re.findall(r'<span class="designation">(.*?)</span>', block, flags=re.S)]
    for d in re.findall(r'<div class="designation">(.*?)</div>', block, flags=re.S):
        t = words(d)
        if "fa-phone" in d and t:
            lines.append(("tel", phone(t)))
        elif "fa-envelope" in d and t.strip("- "):
            lines.append(("mail", t.replace("[at]", "@")))
    return (src.group(1) if src else None), name, lines


def parts():
    s = official()
    paras = re.findall(r"<p[^>]*>(.*?)</p>", s.split("<h5", 1)[0], flags=re.S)
    about = [words(p) for p in paras if words(p)]
    vm = [(words(h), words(t)) for h, t in re.findall(r'<h5 class="heading">(.*?)</h5>(.*?)</p>', s, flags=re.S)]
    secs = blocks(s)
    services = []
    for li in re.findall(r"<li>(.*?)</li>", dict(secs)["What We Do"], flags=re.S):
        b = re.search(r"<b>(.*?)</b>(.*)", li, flags=re.S)
        services.append((words(b.group(1)).rstrip(":"), words(b.group(2))))
    people = []
    for head, html in secs[1:]:
        if "testi-wrap" in html:
            cards = [testi(c) for c in re.split(r'<div class="testi-wrap', html)[1:]]
        else:
            cards = [officer(c) for c in re.split(r'<div class="testi-item1', html)[1:]]
        people.append((head, cards))
    contact = words(re.findall(r"<p[^>]*>(.*?)</p>", s, flags=re.S)[-1])
    mail = re.search(r"[\w.-]+@[\w.-]+", contact).group(0)
    return about, vm, secs[0][0], services, people, contact, mail


def body():
    about, vm, what, services, people, contact, mail = parts()
    have = tracked()
    years = re.findall(r"\b(?:19|20)\d\d\b", about[0])
    milestones = ('<ol class="cat-ms" aria-label="Milestones">'
                  '<li><b>%s</b><span>Automation Cell set up as a Technical Service Unit</span></li>'
                  '<li><b>%s</b><span>Upgraded to the Centre for Automation Technology</span></li></ol>' % (years[0], years[1]))
    out = [intro(about[0]),
           '<section class="cx-sec dp-about" aria-labelledby="catAbout"><h2 class="cx-h2" id="catAbout">About the Centre</h2>'
           '<div class="dp-about-g"><div class="cx-txt dp-txt">%s%s</div><figure class="dp-fig"><img src="%s" alt="" '
           'width="500" height="500" loading="lazy" decoding="async"/></figure></div></section>'
           % ("".join("<p>%s</p>" % esc(p) for p in about[1:]), milestones, FIG)]
    out.append('<div class="dp-vm">%s</div>' % "".join(
        '<section class="dp-vm-c" aria-labelledby="cat%s"><h2 class="cx-h2" id="cat%s"><i class="bi bi-%s" aria-hidden="true">'
        '</i>%s</h2><div class="cx-txt"><p>%s</p></div></section>'
        % (h, h, "bullseye" if h == "Mission" else "eye", esc(h), esc(t)) for h, t in vm))
    out.append(sec("catWhat", what, '<ul class="cat-svcs">%s</ul>' % "".join(
        '<li class="cat-svc"><i class="bi bi-%s" aria-hidden="true"></i><h3 class="cat-svc-t">%s</h3><p>%s</p></li>'
        % (ICONS[i], esc(t), esc(d)) for i, (t, d) in enumerate(services))))
    for i, (head, cards) in enumerate(people):
        cls = "cx-people cx-people--lead" if i == 0 else "cx-people"
        out.append(sec("catP%d" % i, head, '<ul class="%s">%s</ul>' % (cls, "".join(person(src or "blank", n, l, have)
                                                                                     for src, n, l in cards))))
    lead = re.sub(r"\s+to\s*$", "", contact[:contact.index(mail)])  # "please contact to" -> "please contact"
    out.append(sec("catC", "Contact the Centre",
                   '<p class="cat-c-p">%s:</p><ul class="hc-calls cat-calls"><li><a class="hc-call hc-call--mail" href="mailto:%s">'
                   '<span class="hc-call-k">Centre for Automation Technology</span> <b class="hc-call-n">%s</b> '
                   '<span class="hc-call-m">Write an email</span></a></li></ul>' % (esc(lead), esc(mail), esc(mail))))
    return "".join(out)


def page():
    return wrap(REL, "Centre for Automation Technology",
                "The Centre for Automation Technology of NIT Rourkela runs the institute's ERP and website, builds software for "
                "the institute, offers consultancy and trains officers of other organisations.",
                "The centre behind the institute's ERP, website and software, since 2008.", body(),
                source=OFF + REL, photo=HERO,
                keywords="NIT Rourkela, Centre for Automation Technology, CAT, Automation Cell, ERP, website, consultancy, training")


def main():
    with open(os.path.join(SITE, "CAT", "index.html"), "w", encoding="utf8", newline="\n") as f:
        f.write(page())
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    if REL not in have:
        with open(LIST, "a", encoding="utf8", newline="\n") as f:
            f.write(REL + "\n")
    print("wrote", REL)


if __name__ == "__main__":
    main()
