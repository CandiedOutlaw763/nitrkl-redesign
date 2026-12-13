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
import filesizes  # noqa: E402  (tools/curriculum, on the path through cdc)
from PIL import Image  # noqa: E402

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
    "CEPH": ("Centre of Excellence on Public Health Nutrition", "/assets/images/gallery3-hd.webp",
             "Research and knowledge sharing on public health nutrition and food security in Odisha, with UNICEF.",
             "The Centre of Excellence on Public Health Nutrition at NIT Rourkela, set up with UNICEF by the Department of "
             "Humanities and Social Sciences, researches public health nutrition and food security in Odisha.",
             "NIT Rourkela, Public Health Nutrition, CEPH, UNICEF, food security, Odisha State Food Commission, nutrition research"),
    "CIER": ("Industrial Electronics & Robotics", "/assets/images/gallery4-hd.webp",
             "Research in robot control, power systems and renewable energy, hosted by Electrical Engineering since 2008.",
             "The Centre for Industrial Electronics and Robotics at NIT Rourkela researches flexible and mobile robots, "
             "networked control, power filtering and renewable energy control, with facilities from robots to solar simulators.",
             "NIT Rourkela, Industrial Electronics, Robotics, CIER, control systems, mobile robots, power systems, renewable energy"),
    "CDNM": ("Centre for Nanomaterials", "/assets/images/gallery5-hd.webp",
             "Interdisciplinary research in nanoscience and technology, from catalysis and sensors to energy and medicine.",
             "The Centre for Nanomaterials at NIT Rourkela, set up in 2008, brings faculty from many departments together for "
             "research in environmental nanotechnology, catalysis, sensors, nanomedicine and energy materials.",
             "NIT Rourkela, Centre for Nanomaterials, CNM, nanoscience, nanotechnology, catalysis, sensors, nanomedicine, energy materials"),
    "PARC": ("Poverty Alleviation Research Centre", "/assets/images/gallery8-hd.webp",
             "Economics, mathematics and computer science together, to understand poverty and detect it early.",
             "The Poverty Alleviation Research Centre at NIT Rourkela brings development economics, mathematics, computer science "
             "and public policy together to understand, detect early and address poverty.",
             "NIT Rourkela, Poverty Alleviation Research Centre, PARC, poverty, development economics, artificial intelligence, public policy, Koraput"),
    "STIC": ("Space Technology Incubation Center", "/assets/images/gallery2-hd.webp",
             "ISRO's incubation centre for space technology research and start-ups in eastern India.",
             "The ISRO Space Technology Incubation Center at NIT Rourkela supports students, researchers and start-ups in "
             "space technology for the eastern region, under an MoU with ISRO signed in March 2021.",
             "NIT Rourkela, Space Technology Incubation Center, S-TIC, ISRO, space technology, start-ups, incubation, YUKTI"),
    "SRC": ("Steel Research Centre", "/assets/images/gallery1-hd.webp",
            "Research and technical support for the steel industry, from process modelling to environment and quality.",
            "The Steel Research Centre at NIT Rourkela works with the steel industry on process improvement, modelling and "
            "simulation, environment and quality, and trains engineers through the M.Tech. in steel technology.",
            "NIT Rourkela, Steel Research Centre, SRC, steel technology, steel industry, metallurgy, process modelling, Rourkela"),
    "CRES": ("Centre of Excellence on Renewable Energy Systems", "/assets/images/gallery9-hd.webp",
             "Research on solar and wind power: modelling, grid integration and maximum power point control.",
             "The Centre of Excellence on Renewable Energy Systems at NIT Rourkela, funded by NPIU and hosted by Electrical "
             "Engineering, researches photovoltaic and wind energy systems, grid integration and power point control.",
             "NIT Rourkela, Renewable Energy Systems, CRES, solar photovoltaic, wind energy, grid integration, MPPT, NPIU, TEQIP"),
}
# the centres' own official pages (their side menus): page -> (name, lede, description, parent centre)
SUBPAGES = {
    "/Academic/Academic_Collaboration/": (
        "Academic Collaboration", "Fellowships, training and courses in public health nutrition and food security.",
        "Academic collaboration at the Centre of Excellence on Public Health Nutrition, NIT Rourkela: doctoral and "
        "postdoctoral fellowships, short training programmes and nutrition courses.", "CEPH"),
    "/Academic/Nutrition_Data/": (
        "Public Health Nutrition Data", "Links to national and state surveys on health, nutrition and food security.",
        "Links to public health nutrition data collected by the Centre of Excellence on Public Health Nutrition, "
        "NIT Rourkela: NFHS, RSOC, CAB, DLHS, AHS, SRS, NNMB, NSSO and ASER.", "CEPH"),
    "/Academic/CEPH_Gallery/": (
        "Gallery", "Photographs of the centre's first activities: training, field visits and community meetings.",
        "Photographs of the first activities of the Centre of Excellence on Public Health Nutrition, NIT Rourkela.", "CEPH"),
    "/Academic/CEPH_Team/": (
        "Our Team", "The coordinator, research staff and advisory committee of the centre.",
        "The team of the Centre of Excellence on Public Health Nutrition, NIT Rourkela: principal investigator, "
        "research staff and advisory committee members.", "CEPH"),
    "/Academic/SRC_AboutUs/": (
        "About Us", "Why India's steel industry needs research, and why Rourkela is the place for it.",
        "About the Steel Research Centre, NIT Rourkela: the challenges of the Indian steel industry and the centre's "
        "research on process improvement, modelling, environment and the M.Tech. in steel technology.", "SRC"),
    "/Academic/SRC_Visions/": (
        "Visions", "The centre's micro visions and the missions behind its broader vision.",
        "The visions of the Steel Research Centre, NIT Rourkela: technical support for the steel industry, research on "
        "quality, productivity and safety, and training for the steel sector.", "SRC"),
    "/Academic/SRC_Groups/": (
        "Groups Formed", "The ten working groups of the centre, from instrumentation to data management.",
        "The working groups of the Steel Research Centre, NIT Rourkela: instrumentation, modelling, refractories, "
        "energy, environment, mechanical processing, resources and quality data.", "SRC"),
    "/Academic/SRC_Equipments/": (
        "Equipments", "Photographs of the testing and characterisation equipment at the centre.",
        "Equipment at the Steel Research Centre, NIT Rourkela, including a universal testing machine and a scanning "
        "electron microscope.", "SRC"),
}
# what each Steel Research Centre equipment photo shows (the official alt text is only "Gallery Photo 1" to "10")
SRC_ALT = [
    "Universal testing machine with its control unit",
    "Instrument on a vertical stand beside a computer and control units",
    "Optical instruments mounted along a bench rail",
    "Scanning electron microscope with its computer workstation",
    "Black cabinet instrument beside a computer desk",
    "Enclosed instrument cabinet with glass doors and a control panel",
    "Compact instrument on an optical table",
    "Large cylindrical instrument on a laboratory bench",
    "Upright instrument with a cylindrical column on a stand",
    "Nova NanoSEM 450 scanning electron microscope",
]
# what each gallery photo shows (the official alt text is only "Gallery Photo 1" to "4")
GALLERY_ALT = [
    "Participants and faculty standing together for a group photo in a seminar room",
    "Guests on stage at the five-day capacity building programme on Project Management for Public Health Nutrition, "
    "held with UNICEF",
    "Women and children seated together on the floor at a community meeting",
    "Adolescent girls holding strips of tablets, standing in front of a blackboard",
]


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    a = s.index('<div class="item-desc">')
    ends = [i for i in (s.find('<div class="item-img">', a), s.find('<div class="item-right">', a)) if i != -1]
    return s[a:min(ends)]


def official_left(name):
    """The main column of an official page that has no welcome block (the centre's team, gallery and data pages)."""
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    return s[s.index('<div class="item-left">'):s.index('<div class="item-right">')]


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
    title = words(re.sub(r"<small[^>]*>.*?</small>", "", h2.group(1), flags=re.S)).strip()
    rest = s[h2.end():]
    # a centred heading with no people under it (Nanomaterials' co-coordinators) heads the groups that follow it
    bits = re.split(r'<h4 class="heading( text-center)?">(.*?)</h4>', rest, flags=re.S)
    # link cards after the welcome text (Space Technology): their own block, not headings inside the welcome text
    card_re = r'<a class="categories-item" href="([^"]*)"[^>]*>(?:(?!</a>).)*?<h4 class="title">(.*?)</h4>(?:(?!</a>).)*</a>'
    links = [(h.strip(), words(t).strip()) for h, t in re.findall(card_re, bits[0], flags=re.S)]
    intro = rich(re.sub(card_re, "", bits[0], flags=re.S))
    sections = [(None, "links", links)] if links else []
    for i in range(1, len(bits), 3):
        centred, head, html = bits[i], words(bits[i + 1]).strip(), bits[i + 2]
        if not head and not words(re.sub(r"<[^>]+>", " ", html)).strip():
            continue  # an empty official heading with nothing under it (Poverty Alleviation)
        blocks = re.split(r'<div class="testi-(?:wrap|item1)', html)
        cards = [c for c in (card(b) for b in blocks[1:]) if c[1].strip()]  # an empty official card has no name
        if len(blocks) > 1 and not cards:
            continue  # a heading over empty cards only (Steel Research Centre's coordinator)
        if cards:
            sections.append((head, "people", cards))
        elif centred and not words(re.sub(r"<[^>]+>", " ", html)).strip():
            sections.append((head, "group", None))
        else:
            sections.append((head, "text", rich(html)))
    return title, intro, sections


def local_photo(src, have):
    """The official photo, or the same faculty photo kept on our site under another file type
    (Nanomaterials names 1181291.png; our site has 1181291.jpg, the same person)."""
    if not src or "media" + src + ".webp" in have:
        return src
    stem = re.sub(r"\.[A-Za-z]+$", "", src)
    same = sorted(h for h in have if re.fullmatch(re.escape("media" + stem) + r"\.[A-Za-z]+\.webp", h))
    return same[0][len("media"):-len(".webp")] if same else src


def link_card(href, text):
    """An official link card: a document card with its format and size, or plain text when it links nowhere ("#")."""
    if not href or href == "#":
        return "<p>%s</p>" % esc(text)
    url = href if href.startswith("http") else OFF + href
    info = filesizes.meta(url)
    return ('<ul class="cx-docs"><li><a class="cx-doc" href="%s"><span class="cx-doc-i" aria-hidden="true">%s</span>'
            '<span class="cx-doc-t">%s</span><span class="cx-doc-m">Open the document%s</span></a></li></ul>'
            % (esc(url), esc(info.split(",")[0] if info else "Link"), esc(text), " (%s)" % esc(info) if info else ""))


def body(name):
    title, intro, sections = parts(name)
    have = tracked()
    out = ['<div class="cor-intro"><div class="cx-txt"><p class="cor-welcome"><span>Welcome to</span> %s</p>%s</div>'
           '<figure class="dp-fig cor-fig"><img src="%s" alt="" width="500" height="500" loading="lazy" decoding="async"/>'
           '</figure></div>' % (esc(title), intro, FIG)]
    first_people = True
    group = None  # (id, heading, html of its sub-groups) while inside a centred group heading

    def people(cards):
        return "".join(person(local_photo(c[0], have), *c[1:], have) for c in cards)

    for i, (head, kind, payload) in enumerate(sections):
        sid = "cor%d" % i
        if group and kind != "people":  # a group ends where the next section that is not people starts
            out.append(sec(group[0], group[1], group[2]))
            group = None
        if kind == "links":
            out.append('<div class="cx-sec cor-links">%s</div>' % "".join(link_card(h, t) for h, t in payload))
        elif kind == "group":
            group = [sid, head, ""]
        elif kind == "people" and group:
            group[2] += '<h3 class="cx-h3" id="%s">%s</h3><ul class="cx-people">%s</ul>' % (sid, esc(head), people(payload))
        elif kind == "people":
            cls = "cx-people cx-people--lead" if first_people and len(payload) == 1 else "cx-people"
            first_people = False
            out.append(sec(sid, head, '<ul class="%s">%s</ul>' % (cls, people(payload))))
        elif re.fullmatch(r'(<ul class="dp-list">(<li>[^<]{1,60}</li>)+</ul>)+', payload):
            # plain lists of short topics (some pages split one list into two columns): one row of tags
            out.append(sec(sid, head, '<ul class="cor-tags">%s</ul>' % "".join(re.findall(r"<li>[^<]*</li>", payload))))
        else:
            out.append(sec(sid, head, '<div class="cx-txt">%s</div>' % payload))
    if group:
        out.append(sec(group[0], group[1], group[2]))
    return "".join(out)


def page(name):
    title, hero, lede, desc, keys = CENTRES[name]
    rel = "/Academic/%s/" % name
    return wrap(rel, title, desc, lede, body(name), source=OFF + rel, photo=hero, keywords=keys)


def ceph_team():
    s = official_left("CEPH_Team")
    have = tracked()
    bits = re.split(r'<h4 class="heading">(.*?)</h4>', s, flags=re.S)
    out = []
    for i in range(1, len(bits), 2):
        cards = [card(b) for b in re.split(r'<div class="testi-(?:wrap|item1)', bits[i + 1])[1:]]
        cls = "cx-people cx-people--lead" if i == 1 and len(cards) == 1 else "cx-people"
        out.append(sec("cephTeam%d" % (i // 2), words(bits[i]).strip(),
                       '<ul class="%s">%s</ul>' % (cls, "".join(person(*c, have) for c in cards))))
    return "".join(out)


def ceph_gallery():
    s = official_left("CEPH_Gallery")
    head = words(re.search(r'<h4 class="heading">(.*?)</h4>', s, flags=re.S).group(1)).strip()
    srcs = re.findall(r'<img src="([^"]+)"', s)
    assert len(srcs) == len(GALLERY_ALT), srcs
    figs = "".join('<li><img src="/media%s.webp" alt="%s" width="624" height="376" loading="lazy" decoding="async"/></li>'
                   % (esc(src), esc(alt)) for src, alt in zip(srcs, GALLERY_ALT))
    return sec("cephGal", head, '<ul class="cor-gal">%s</ul>' % figs)


def ceph_data():
    s = official_left("Nutrition_Data")
    head = words(re.search(r'<h4 class="heading">(.*?)</h4>', s, flags=re.S).group(1)).strip()
    rows = []
    for tr in re.findall(r"<tr>(.*?)</tr>", s.split("<tbody>")[1], flags=re.S):
        n, what, link = re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S)
        href = re.search(r'href="\s*([^"]+?)\s*"', link).group(1)
        rows.append('<tr><td class="cx-n">%s</td><td>%s</td><td><a href="%s">%s</a></td></tr>'
                    % (esc(words(n).strip().rstrip(".")), esc(words(what).strip()), esc(href), esc(words(re.sub(r"<[^>]+>", "", link)).strip())))
    return sec("cephData", head, '<div class="cx-tw"><table class="cx-t cx-t--text cor-data"><caption>%s</caption><thead><tr>'
               '<th scope="col">Sl. No.</th><th scope="col">PHN Data</th><th scope="col">URL</th></tr></thead><tbody>%s</tbody>'
               '</table></div>' % (esc(head), "".join(rows)))


def ceph_collab():
    s = official_left("Academic_Collaboration")
    return '<div class="cx-txt">%s</div>' % rich(s.split("</h4>", 1)[1])


def src_text(name):
    """A page whose official heading is the page title: its text without that heading."""
    return '<div class="cx-txt">%s</div>' % rich(official_left(name).split("</h4>", 1)[1])


def src_visions():
    # the centred "Visions" heading is the page title; the two headings under it are its sections
    bits = re.split(r'<h4 class="heading">(.*?)</h4>', official_left("SRC_Visions"), flags=re.S)
    return "".join(sec("srcVis%d" % (i // 2), words(bits[i]).strip(), '<div class="cx-txt">%s</div>' % rich(bits[i + 1]))
                   for i in range(1, len(bits), 2))


def src_equipments():
    s = official_left("SRC_Equipments")
    srcs = re.findall(r'<img src="([^"]+)"', s)
    assert len(srcs) == len(SRC_ALT), srcs
    figs = ""
    for src, alt in zip(srcs, SRC_ALT):
        local = "/media%s.webp" % src
        with Image.open(os.path.join(SITE, local.lstrip("/"))) as im:
            w, h = im.size
        figs += ('<li><img src="%s" alt="%s" width="%d" height="%d" loading="lazy" decoding="async"/></li>'
                 % (esc(local), esc(alt), w, h))
    return '<ul class="cor-gal cor-gal--fit">%s</ul>' % figs


SUB_BODY = {"/Academic/Academic_Collaboration/": ceph_collab, "/Academic/Nutrition_Data/": ceph_data,
            "/Academic/CEPH_Gallery/": ceph_gallery, "/Academic/CEPH_Team/": ceph_team,
            "/Academic/SRC_AboutUs/": lambda: src_text("SRC_AboutUs"), "/Academic/SRC_Visions/": src_visions,
            "/Academic/SRC_Groups/": lambda: src_text("SRC_Groups"), "/Academic/SRC_Equipments/": src_equipments}


def sub_page(rel):
    name, lede, desc, parent = SUBPAGES[rel]
    top, hero, _lede, _desc, keys = CENTRES[parent]
    crumb = '<li><a href="/Academic/%s/">%s</a></li><li aria-current="page">%s</li>' % (parent, esc(top), esc(name))
    s = wrap(rel, name, desc, lede, SUB_BODY[rel](), crumb=crumb, source=OFF + rel, photo=hero, keywords=keys)
    assert crumb in s, rel
    return s.replace("<title>%s | NIT Rourkela</title>" % esc(name),
                     "<title>%s | %s | NIT Rourkela</title>" % (esc(name), esc(top)), 1)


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
        for sub in [r for r, v in SUBPAGES.items() if v[3] == name]:
            with open(os.path.join(SITE, sub.strip("/"), "index.html"), "w", encoding="utf8", newline="\n") as f:
                f.write(sub_page(sub))
            if sub not in have:
                with open(LIST, "a", encoding="utf8", newline="\n") as f:
                    f.write(sub + "\n")
            print("wrote", sub)


if __name__ == "__main__":
    main(sys.argv[1:] or list(CENTRES))
