"""Builds the Centres of Research pages that share the official centre template (/Academic/BIC/, ...) from the official
copies saved in tools/cor/official/, in the look shared with the Academic Centres pages. Keeps the official order and
wording: the welcome text, then each official heading with its text, lists or people.
Run from the repo root: python tools/cor/centre.py [BIC ...]   (no names: every centre in CENTRES)"""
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
FIG = "/media/assets/images/about.jpg.webp"  # the official page's photo (the same campus building on every centre)
# official name -> (page title as in the menu, hero photo, one-line lede, meta description, keywords)
CENTRES = {
    "BIC": ("Bioinformatics and Computational Biology", "/assets/images/gallery7-hd.webp",
            "Big data analysis of mammary gland biology for new disease biomarkers and therapies.",
            "The Centre for Bioinformatics and Computational Biology at NIT Rourkela, funded by the Department of "
            "Biotechnology, analyses transcriptome, proteome and microbiome data for disease biomarkers and drugs.",
            "NIT Rourkela, Bioinformatics, Computational Biology, DBT, big data, genomics, proteomics, drug design"),
    "CVPR": ("Computer Vision & Pattern Recognition", "/assets/images/gallery9-hd.webp",
             "Industry-oriented research in computer vision and pattern recognition, taken into real-world use.",
             "The Centre for Computer Vision and Pattern Recognition at NIT Rourkela researches visual surveillance, "
             "biomedical imaging, biometrics, robotic vision and scene understanding.",
             "NIT Rourkela, Computer Vision, Pattern Recognition, CVPR, surveillance, biometrics, biomedical imaging, datasets"),
    "CETS": ("Centre of Excellence for Tribal Studies", "/assets/images/gallery6-hd.webp",
             "Long-term, policy-oriented research for the development of tribal communities.",
             "The Centre of Excellence for Tribal Studies at NIT Rourkela, recognised by the Ministry of Tribal Affairs, "
             "researches tribal health, education, languages, livelihood, rights and development in Odisha and Jharkhand.",
             "NIT Rourkela, Centre of Excellence for Tribal Studies, CETS, Ministry of Tribal Affairs, tribal research, Odisha, Jharkhand"),
}


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    a = s.index('<div class="item-desc">')
    return s[a:s.index('<div class="item-img">', a)]


def rich(s):
    """Official paragraphs and lists as they are: only p, ul, ol, li, b, u, br and links survive, with our classes."""
    out = []
    for tok in re.split(r"(<[^>]+>)", s):
        if not tok.startswith("<"):
            t = re.sub(r"\s+", " ", words(tok) if "&" in tok else tok)
            if t.strip():
                out.append(esc(t))
            elif t and out and out[-1] in ("</b>", "</a>", "</u>"):
                out.append(" ")
            continue
        m = re.match(r"<(/?)(\w+)", tok)
        if not m:
            continue
        close, tag = m.group(1), m.group(2).lower()
        tag = "b" if tag == "strong" else tag
        if tag in ("ul", "ol") and not close:
            out.append('<%s class="dp-list">' % tag)
        elif tag in ("p", "li", "b", "ul", "ol"):
            out.append("<%s%s>" % (close, tag))
        elif tag == "br" and not close:
            out.append("<br/>")
        elif tag == "a":
            href = re.search(r'href="([^"]+)"', tok)
            if not close and out and not out[-1].endswith((">", " ")):  # "...available here.<a>View" reads as two words
                out.append(" ")
            out.append('<a href="%s">' % esc(cdc.site_path(href.group(1)) or href.group(1)) if not close and href else
                       "</a>" if close else "")
    html = "".join(out)
    html = re.sub(r"\s+(</(?:p|li|b|a)>)", r"\1", html)
    html = re.sub(r"(<(?:p|li)>)\s+", r"\1", html)
    return re.sub(r"<p>\s*</p>", "", html).strip()


def card(block):
    """An official person card: the wide card names the person in a "desc", the small one in a "name"."""
    return cdc.card(block.replace('<div class="name">', '<div class="desc">', 1))


def parts(name):
    """Title, welcome paragraphs and the sections in official order: (heading, "people", cards) or (heading, "text", html)."""
    s = official(name)
    h2 = re.search(r"<h2>(.*?)</h2>", s, flags=re.S)
    title = words(re.sub(r"<small>.*?</small>", "", h2.group(1), flags=re.S)).strip()
    rest = s[h2.end():]
    bits = re.split(r'<h4 class="heading">(.*?)</h4>', rest, flags=re.S)
    intro = rich(bits[0])
    sections = []
    for i in range(1, len(bits), 2):
        head, html = words(bits[i]).strip(), bits[i + 1]
        blocks = re.split(r'<div class="testi-(?:wrap|item1)', html)
        if len(blocks) > 1:
            sections.append((head, "people", [card(b) for b in blocks[1:]]))
        else:
            sections.append((head, "text", rich(html)))
    return title, intro, sections


def body(name):
    title, intro, sections = parts(name)
    have = tracked()
    out = ['<div class="cor-intro"><div class="cx-txt"><p class="cor-welcome"><span>Welcome to</span> %s</p>%s</div>'
           '<figure class="dp-fig cor-fig"><img src="%s" alt="" width="500" height="500" loading="lazy" decoding="async"/>'
           '</figure></div>' % (esc(title), intro, FIG)]
    first_people = True
    for i, (head, kind, payload) in enumerate(sections):
        sid = "cor%d" % i
        if kind == "people":
            cls = "cx-people cx-people--lead" if first_people and len(payload) == 1 else "cx-people"
            first_people = False
            out.append(sec(sid, head, '<ul class="%s">%s</ul>' % (cls, "".join(person(*c, have) for c in payload))))
        elif re.fullmatch(r'(<ul class="dp-list">(<li>[^<]{1,60}</li>)+</ul>)+', payload):
            # plain lists of short topics (some pages split one list into two columns): one row of tags
            out.append(sec(sid, head, '<ul class="cor-tags">%s</ul>' % "".join(re.findall(r"<li>[^<]*</li>", payload))))
        else:
            out.append(sec(sid, head, '<div class="cx-txt">%s</div>' % payload))
    return "".join(out)


def page(name):
    title, hero, lede, desc, keys = CENTRES[name]
    rel = "/Academic/%s/" % name
    return wrap(rel, title, desc, lede, body(name), source=OFF + rel, photo=hero, keywords=keys)


def main(names):
    with open(LIST, encoding="utf8") as f:
        have = set(l.strip() for l in f)
    for name in names:
        rel = "/Academic/%s/" % name
        with open(os.path.join(SITE, rel.strip("/"), "index.html"), "w", encoding="utf8", newline="\n") as f:
            f.write(page(name))
        if rel not in have:
            with open(LIST, "a", encoding="utf8", newline="\n") as f:
                f.write(rel + "\n")
        print("wrote", rel)


if __name__ == "__main__":
    main(sys.argv[1:] or list(CENTRES))
