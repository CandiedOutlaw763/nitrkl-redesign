"""Builds the Centre for Digital Education Technology page (/CDET/) from the official copy saved in
tools/cdet/official/, in the look shared with the Academic, Health Centre and department pages. Keeps the official
order and wording: Mission, Vision, Objectives, Head of Centre, Office Staff and the contact line.
Run from the repo root: python tools/cdet/cdet.py"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cdc"))
import cdc  # noqa: E402
from cdc import esc, person, sec, tracked, words, wrap  # noqa: E402

SITE = cdc.SITE
LIST = cdc.LIST
OFF = "https://www.nitrkl.ac.in"
REL = "/CDET/"
HERO = "/assets/images/gallery2-hd.webp"  # a campus photo (the official banner is the site-wide generic one)
FIG = "/media/assets/images/about.jpg.webp"  # the official page's photo (a campus building)


def official():
    with open(os.path.join(HERE, "official", "CDET.html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    return s[s.index('<article class="about-nitr">'):s.index("</article>")]


def parts():
    s = official()
    vm = [(words(h).strip(), words(t).strip()) for h, t in
          re.findall(r'<h5 class="heading">(.*?)</h5>(.*?)</p>', s, flags=re.S)]
    bits = re.split(r'<h4 class="heading">(.*?)</h4>', s, flags=re.S)
    secs = [(words(bits[i]).strip(), bits[i + 1]) for i in range(1, len(bits), 2)]
    objectives = [words(li).strip() for li in re.findall(r"<li>(.*?)</li>", secs[0][1], flags=re.S)]
    people = [(h, [cdc.card(c) for c in re.split(r'<div class="testi-(?:wrap|item1)', html)[1:]]) for h, html in secs[1:]]
    contact = words(re.findall(r"<p[^>]*>(.*?)</p>", s, flags=re.S)[-1]).strip()
    mail = re.search(r"[\w.-]+@[\w.-]+", contact).group(0)
    return vm, secs[0][0], objectives, people, contact, mail


def body():
    vm, obj_head, objectives, people, contact, mail = parts()
    have = tracked()
    out = ['<div class="dp-vm cdet-vm">%s</div>' % "".join(
        '<section class="dp-vm-c" aria-labelledby="cdet%s"><h2 class="cx-h2" id="cdet%s"><i class="bi bi-%s" '
        'aria-hidden="true"></i>%s</h2><div class="cx-txt"><p>%s</p></div></section>'
        % (h, h, "bullseye" if h == "Mission" else "eye", esc(h), esc(t)) for h, t in vm)]
    out.append(sec("cdetObj", obj_head, '<div class="cdet-obj-g"><ol class="cdet-objs">%s</ol><figure class="dp-fig cdet-fig">'
                   '<img src="%s" alt="" width="500" height="500" loading="lazy" decoding="async"/></figure></div>'
                   % ("".join("<li>%s</li>" % esc(o) for o in objectives), FIG)))
    for i, (head, cards) in enumerate(people):
        cls = "cx-people cx-people--lead" if i == 0 else "cx-people"
        out.append(sec("cdetP%d" % i, head, '<ul class="%s">%s</ul>' % (cls, "".join(person(*c, have) for c in cards))))
    lead = contact[:contact.index(mail)].rstrip()  # "If you want our service, please contact us at"
    out.append(sec("cdetC", "Contact the Centre",
                   '<p class="cat-c-p">%s:</p><ul class="hc-calls cat-calls"><li><a class="hc-call hc-call--mail" href="mailto:%s">'
                   '<span class="hc-call-k">Centre for Digital Education Technology</span> <b class="hc-call-n">%s</b> '
                   '<span class="hc-call-m">Write an email</span></a></li></ul>' % (esc(lead), esc(mail), esc(mail))))
    return "".join(out)


def page():
    return wrap(REL, "Centre for Digital Education Technology",
                "The Centre for Digital Education Technology of NIT Rourkela supports online and blended courses, digital "
                "learning platforms, digital content and online assessment.",
                "Online and blended learning, digital platforms and content for the institute.", body(),
                source=OFF + REL, photo=HERO,
                keywords="NIT Rourkela, Centre for Digital Education Technology, CDET, online courses, blended learning, LMS, "
                         "digital content")


def main():
    with open(os.path.join(SITE, "CDET", "index.html"), "w", encoding="utf8", newline="\n") as f:
        f.write(page())
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    if REL not in have:
        with open(LIST, "a", encoding="utf8", newline="\n") as f:
            f.write(REL + "\n")
    print("wrote", REL)


if __name__ == "__main__":
    main()
