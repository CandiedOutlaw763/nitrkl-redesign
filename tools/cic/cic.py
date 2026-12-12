"""Builds the Computer and Informatics Centre pages (/CIC/...) from the official copies saved in tools/cic/official/, in
the look shared with the Academic, Health Centre and department pages. Keeps the official order and wording.
Pages: About, Existing Infrastructure, Servers and HPC Infrastructure, Network Infrastructure, Data Centre Facilities,
Laboratory and Desktop Support, Facility Management Service (FMS) and Our Team.
Run from the repo root: python tools/cic/cic.py"""
import html as htmllib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cdc"))
import cdc  # noqa: E402
from cdc import esc, intro, person, sec, tracked, words, wrap  # noqa: E402

SITE = cdc.SITE
LIST = cdc.LIST
OFF = "https://www.nitrkl.ac.in"
HERO = "/assets/images/gallery8-hd.webp"  # a campus photo (the official banner is the site-wide generic one)
KEYS = "NIT Rourkela, Computer and Informatics Centre, CIC, computer centre, HPC, campus network, data centre"
# the sections of the centre, in the official menu order: address, name, icon
SECTIONS = [("/CIC/Infrastructure/", "Existing Infrastructure", "building"),
            ("/CIC/HPC/", "Servers and HPC Infrastructure", "cpu"),
            ("/CIC/Network/", "Network Infrastructure", "globe"),
            ("/CIC/DataCentre/", "Data Centre Facilities", "lightning-charge"),
            ("/CIC/Laboratory/", "Laboratory and Desktop Support", "book"),
            ("/CIC/FMS/", "Facility Management Service (FMS)", "briefcase"),
            ("/CIC/Team/", "Our Team", "people")]


def official(name):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    return s[s.index('<div class="item-left">'):s.index('<div class="item-right">')]


def rich(s):
    """Official paragraphs and (nested) lists, kept as they are: only p, ul, li, b, br and links survive, with our classes.
    A list the official page sets in two columns keeps two columns."""
    out = []
    for tok in re.split(r"(<[^>]+>)", s):
        if not tok.startswith("<"):
            t = re.sub(r"\s+", " ", htmllib.unescape(tok))
            if t.strip() or (out and not out[-1].endswith(">")):
                out.append(esc(t))
            elif t and out and out[-1] in ("</b>", "</a>"):
                out.append(" ")
            continue
        m = re.match(r"<(/?)(\w+)", tok)
        if not m:
            continue
        close, tag = m.group(1), m.group(2).lower()
        if tag in ("strong",):
            tag = "b"
        if tag == "ul" and not close:
            out.append('<ul class="dp-list cic-list%s">' % (" cic-cols" if 'id="two-columns"' in tok else ""))
        elif tag in ("p", "li", "b", "ul"):
            out.append("<%s%s>" % (close, tag))
        elif tag == "br" and not close:
            out.append("<br/>")
        elif tag == "a":
            href = re.search(r'href="([^"]+)"', tok)
            out.append("</a>" if close else '<a href="%s">' % esc(href.group(1)) if href else "")
    s = "".join(out)
    s = re.sub(r"<(p|li|b)>\s+", r"<\1>", s)
    s = re.sub(r"\s+</(p|li|b)>", r"</\1>", s)
    s = re.sub(r"\s*<br/>\s*(</li>|<ul)", r"\1", s)  # a line break right before a list or the end adds nothing
    return re.sub(r"\s+(<ul|</li>|<li>|</ul>)", r"\1", s).strip()


def cells(row):
    return re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.S)


def table(s):
    """(header cells, [row cells]) of the official table."""
    head = [words(c).strip() for c in cells(re.search(r"<thead>(.*?)</thead>", s, flags=re.S).group(1))]
    rows = [cells(r) for r in re.findall(r"<tr>(.*?)</tr>", re.search(r"<tbody>(.*?)</tbody>", s, flags=re.S).group(1), flags=re.S)]
    return head, rows


def main_part(inner):
    """A page that is one block under its title: no second heading repeating the title."""
    return '<div class="cic-main">%s</div>' % inner


def tiles(items, label):
    return '<ul class="cx-tiles cic-tiles">%s</ul>' % "".join(
        '<li><a href="%s"><i class="bi bi-%s" aria-hidden="true"></i><span class="cx-pl-l">%s</span><span class="cx-pl-n">%s'
        '</span></a></li>' % (esc(href), icon, esc(label), esc(name)) for href, name, icon in items)


# ---------- About ----------

def about_body():
    s = official("index")
    text = words(re.search(r"<p>(.*?)</p>", s, flags=re.S).group(1))
    forms = [(OFF + h.replace(" ", "%20"), words(t).strip()) for h, t in
             re.findall(r'<a class="common-link" href="([^"]+)">(.*?)</a>', s, flags=re.S)]
    return (intro(text)
            + sec("cicForms", "Forms", '<ul class="cx-tiles cic-forms">%s</ul>' % "".join(
                '<li><a href="%s"><i class="bi bi-file-earmark-pdf" aria-hidden="true"></i><span class="cx-pl-l">PDF form</span>'
                '<span class="cx-pl-n">%s</span></a></li>' % (esc(h), esc(t)) for h, t in forms))
            + sec("cicSecs", "The Centre", tiles(SECTIONS, "Read about")))


# ---------- Existing Infrastructure ----------

def infrastructure_body():
    s = official("Infrastructure")
    items = [words(li).strip() for li in re.findall(r"<li>(.*?)</li>", s, flags=re.S)]
    return main_part('<ul class="cic-facts">%s</ul>' % "".join("<li>%s</li>" % esc(i) for i in items))


# ---------- Servers and HPC Infrastructure ----------

def hpc_items():
    """[(sl, item, [(text, quantity or None)])]; the official '{ n }' after a line is its quantity."""
    head, rows = table(official("HPC"))
    assert head == ["Sl. No.", "Items", "Description { Quantity }"], head
    out = []
    for sl, item, desc in rows:
        lines = [words(li).strip() for li in re.findall(r"<li[^>]*>(.*?)</li>", desc, flags=re.S)] or [words(desc).strip()]
        parsed = []
        for line in lines:
            m = re.match(r"(.*?)\s*\{\s*(\d+)\s*\}\s*$", line)
            parsed.append((m.group(1), int(m.group(2))) if m else (line, None))
        out.append((words(sl).strip(), words(item).strip(), parsed))
    return out


def hpc_body():
    cards = []
    for sl, item, lines in hpc_items():
        lis = "".join('<li><span>%s</span>%s</li>' % (esc(t), '<b class="cic-q"><span class="cx-vh">Quantity </span>%d</b>' % q
                                                      if q is not None else "") for t, q in lines)
        cards.append('<li class="cic-item"><span class="cic-sl" aria-hidden="true">%s</span><h3 class="cic-item-t">%s</h3>'
                     '<ul class="cic-lines">%s</ul></li>' % (esc(sl), esc(item), lis))
    return main_part('<p class="dp-hint">The numbers on the right are quantities, as given on the official page.</p>'
               '<ol class="cic-items">%s</ol>' % "".join(cards))


# ---------- Network, Data Centre ----------

def network_body():
    s = official("Network")
    return main_part('<div class="cx-txt cic-txt">%s</div>' % rich(s))


def datacentre_body():
    s = official("DataCentre")
    return main_part('<div class="cx-txt cic-txt">%s</div>' % rich(s))


# ---------- Laboratory and Desktop Support ----------

def lab_figures(text):
    """The headline figures the official paragraph gives."""
    return [(re.search(r"There are (\d+) laboratories", text).group(1), "laboratories"),
            (re.search(r"total no of (\d+) PCs", text).group(1), "PCs"),
            (re.search(r"(\d+) projectors", text).group(1), "projectors")]


def laboratory_body():
    s = official("Laboratory")
    text = words(re.search(r"<p>(.*?)</p>", s, flags=re.S).group(1))
    head, rows = table(s)
    figs = "".join('<li><b>%s</b><span>%s</span></li>' % (n, esc(l)) for n, l in lab_figures(text))
    trs = ""
    for lab, part, spec, n in rows:
        lab, spec = words(lab).strip(), words(spec).strip()
        trs += ('<tr><th scope="row">%s</th><td>%s</td><td>%s</td><td class="cx-n">%s</td></tr>'
                % (esc(lab) or '<span class="cx-vh">No lab number</span>—', esc(words(part).strip()),
                   "—" if not spec.strip("- ") else esc(spec), esc(words(n).strip())))
    return (intro(text) + '<ul class="cic-figs" aria-label="In figures">%s</ul>' % figs
            + sec("cicLabs", "Laboratories", '<div class="cx-tw"><table class="cx-t cx-t--text cic-t"><caption>Computer Centre '
                  'laboratories and what each has</caption><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
                  % ("".join('<th scope="col">%s</th>' % esc(h) for h in head), trs)))


# ---------- Facility Management Service ----------

def fms_body():
    head, rows = table(official("FMS"))
    trs = "".join('<tr><td class="cx-n">%s</td><th scope="row">%s</th><td>%s</td><td class="cx-n">%s</td><td>%s</td></tr>'
                  % tuple(esc(words(c).strip()) for c in r) for r in rows)
    return main_part('<div class="cx-tw"><table class="cx-t cx-t--text cic-t"><caption>Services run by outside firms at the '
               'Computer Centre</caption><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
               % ("".join('<th scope="col">%s</th>' % esc(h) for h in head), trs))


# ---------- Our Team ----------

def team_body():
    s = official("Team")
    parts = re.split(r'<h4 class="heading">(.*?)</h4>', s, flags=re.S)
    have = tracked()
    out = []
    for i in range(1, len(parts), 2):
        head, block = words(parts[i]).strip(), parts[i + 1]
        cards = [cdc.card(c) for c in re.split(r'<div class="testi-(?:wrap|item1)', block)[1:]]
        cls = "cx-people cx-people--lead" if i == 1 else "cx-people"
        out.append(sec("cicT%d" % (i // 2), head, '<ul class="%s">%s</ul>' % (cls, "".join(person(*c, have) for c in cards))))
    return "".join(out)


PAGES = [("/CIC/", "Computer and Informatics Centre",
          "The Computer and Informatics Centre of NIT Rourkela runs the campus network, servers, HPC and computer "
          "laboratories, and provides licensed software and training.",
          "The campus network, servers, HPC, laboratories and software.", about_body),
         ("/CIC/Infrastructure/", "Existing Infrastructure", "The existing computing and network infrastructure of the "
          "Computer and Informatics Centre, NIT Rourkela.", "Email, HPC, storage, servers, network and security at a glance.",
          infrastructure_body),
         ("/CIC/HPC/", "Servers and HPC Infrastructure", "Servers, HPC clusters, storage, software and support systems of the "
          "Computer and Informatics Centre, NIT Rourkela.", "HPC clusters, servers, storage, software and the systems behind "
          "them.", hpc_body),
         ("/CIC/Network/", "Network Infrastructure", "The campus-wide network of NIT Rourkela: fibre backbone, internet "
          "bandwidth, gateway security and network devices.", "The campus-wide network, internet links and its security.",
          network_body),
         ("/CIC/DataCentre/", "Data Centre Facilities", "Facilities and licensed software the Computer and Informatics Centre "
          "of NIT Rourkela provides.", "HPC, single sign-on, intranet, laboratories and licensed software.", datacentre_body),
         ("/CIC/Laboratory/", "Laboratory and Desktop Support", "Computer laboratories of the Computer and Informatics "
          "Centre, NIT Rourkela, for academic classes.", "Computer laboratories for academic classes.", laboratory_body),
         ("/CIC/FMS/", "Facility Management Service (FMS)", "Facility management services at the Computer and Informatics "
          "Centre, NIT Rourkela: servers, network and helpdesk.", "Servers, network management and helpdesk support.",
          fms_body),
         ("/CIC/Team/", "Our Team", "The team of the Computer and Informatics Centre, NIT Rourkela.",
          "The Head of Centre, officers and technical assistants.", team_body)]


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
