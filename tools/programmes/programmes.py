"""Builds the Academic Programmes pages (/Academic/UGProgramme/, /Academic/PGProgramme/, /Academic/ResearchProgramme/)
from the official content saved in tools/programmes/official/, in the look shared with Curricula and Syllabi and Admission.
Keeps the official order and wording; programme lists become tiles with real tables, the two-stage selection becomes
two step tiles, and the Related Links become the four photo cards. Run from the repo root: python tools/programmes/programmes.py"""
import html as H
import json
import os
import re
import sys
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "curriculum"))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "nitrkl")
LIST = os.path.join(ROOT, "tools", "redesigned.txt")

from shell import esc, wrap  # noqa: E402

PAGES = [
    # official file, title, lede, header photo
    ("UGProgramme", "Undergraduate Programme",
     "Admission through JoSAA and JEE Main, and the B.Tech., B.Arch., Integrated M.Sc. and Dual Degree programmes.",
     "gallery3-hd.webp"),
    ("PGProgramme", "Postgraduate Programme",
     "M.Tech., MBA, MA, M.Sc., Executive MBA, Part-Time M.Tech. and MURP programmes, and how admission to each works.",
     "gallery7-hd.webp"),
    ("ResearchProgramme", "Research Programme",
     "Ph.D., M.Tech.(Res), Post.Doc. and Executive Ph.D. programmes, with admission, eligibility and fellowships.",
     "gallery5-hd.webp"),
]
DESC = {
    "UGProgramme": "Undergraduate admission at NIT Rourkela through JoSAA and JEE Main: basis of admission, eligibility, "
                   "CSAB counselling, and every B.Tech., B.Arch., Integrated M.Sc. and Dual Degree programme with its syllabus.",
    "PGProgramme": "Postgraduate programmes at NIT Rourkela by department, with syllabi, and admission to M.Tech. (CCMT), "
                   "M.Sc. (CCMN), M.A. and MBA: eligibility and selection process.",
    "ResearchProgramme": "Research programmes at NIT Rourkela by department: Ph.D., M.Tech.(Res), Post.Doc. and Executive Ph.D., "
                         "with Ph.D. admission, selection, eligibility and Institute fellowships.",
}
RELATED = [
    ("/Academic/UGProgramme/", "Undergraduate", "Programme", "gallery3.webp"),
    ("/Academic/PGProgramme/", "Postgraduate", "Programme", "gallery7.webp"),
    ("/Academic/ResearchProgramme/", "Research", "Programme", "gallery5.webp"),
    ("/InternationalStudent/", "International", "Students", "gallery9.webp"),
]
IMG = "/assets/images/"

# ---------- a small tree parser that closes <p> the way browsers do ----------
VOID = {"br", "img", "hr", "input", "meta", "link", "wbr"}
BLOCK = {"p", "ul", "ol", "div", "table", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "nav"}
INLINE = {"a", "b", "strong", "i", "em", "br", "sup", "sub", "span"}


class Node:
    def __init__(self, tag, attrs=None, parent=None):
        self.tag, self.attrs, self.parent, self.kids = tag, dict(attrs or {}), parent, []

    def cls(self):
        return self.attrs.get("class", "").split()


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.cur = Node("root")

    def handle_starttag(self, tag, attrs):
        if tag in BLOCK and self.cur.tag == "p":
            self.cur = self.cur.parent
        n = Node(tag, attrs, self.cur)
        self.cur.kids.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.kids.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.tag != "root":
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.kids.append(data)


def parse(s):
    t = Tree()
    t.feed(s)
    return t.root


def text(n):
    if isinstance(n, str):
        return n
    return "".join(text(k) for k in n.kids)


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


def find_all(n, pred):
    out = []
    for k in n.kids:
        if isinstance(k, Node):
            if pred(k):
                out.append(k)
            out.extend(find_all(k, pred))
    return out


# ---------- inline html ----------
def inline(nodes):
    out = []
    for k in nodes:
        if isinstance(k, str):
            out.append(esc(re.sub(r"\s+", " ", k)).replace("&#x27;", "'"))
        elif k.tag == "br":
            out.append("<br/>")
        elif k.tag in ("b", "strong"):
            warn = ' class="cx-warn"' if "text-danger" in k.cls() else ""
            out.append("<%s%s>%s</%s>" % (k.tag, warn, inline(k.kids).strip(), k.tag))
        elif k.tag == "sup":
            out.append("<sup>%s</sup>" % inline(k.kids))
        elif k.tag == "a":
            out.append('<a href="%s">%s</a>' % (esc(k.attrs.get("href", "")), inline(k.kids).strip()))
        elif k.tag in ("ul", "ol"):
            out.append(list_html(k))
        else:
            out.append(inline(k.kids))
    return "".join(out)


def list_html(n):
    items = "".join("<li>%s</li>" % inline(li.kids).strip() for li in n.kids if isinstance(li, Node) and li.tag == "li")
    return '<%s class="cx-list">%s</%s>' % (n.tag, items, n.tag)


def para(n):
    """A <p>: plain paragraph, a bold note, or the two-stage selection as step tiles."""
    kids = n.kids
    if any(isinstance(k, Node) and k.tag == "b" and clean(text(k)).startswith("Stage ") for k in kids):
        segs, cur = [], []
        for k in kids:
            if isinstance(k, Node) and k.tag == "br":
                segs.append(cur)
                cur = []
            else:
                cur.append(k)
        segs.append(cur)
        out, steps = [], []
        for seg in segs:
            first = next((k for k in seg if not (isinstance(k, str) and not k.strip())), None)
            if isinstance(first, Node) and first.tag == "b" and clean(text(first)).startswith("Stage "):
                rest = seg[seg.index(first) + 1:]
                body = re.sub(r"^\s*:\s*", "", inline(rest)).strip()
                steps.append('<li><b>%s</b><span>%s</span></li>' % (esc(clean(text(first))), body))
            else:
                if steps:
                    out.append('<ol class="cx-steps">%s</ol>' % "".join(steps))
                    steps = []
                h = inline(seg).strip()
                if h:
                    out.append("<p>%s</p>" % h)
        if steps:
            out.append('<ol class="cx-steps">%s</ol>' % "".join(steps))
        return "".join(out)
    h = inline(kids).strip()
    if not h:
        return ""
    real = [k for k in kids if not (isinstance(k, str) and not k.strip())]
    if len(real) == 1 and isinstance(real[0], Node) and real[0].tag in ("b", "strong"):
        return '<p class="cx-note cx-note--rule">%s</p>' % h
    return "<p>%s</p>" % h


def table_html(n, caption):
    head = [clean(text(th)) for th in find_all(n, lambda x: x.tag == "th")]
    rows, spans = [], {}
    for tr in find_all(n, lambda x: x.tag == "tr" and x.parent.tag == "tbody"):
        cells, col = [], 0
        for td in [k for k in tr.kids if isinstance(k, Node) and k.tag == "td"]:
            while spans.get(col, 0) > 0:
                spans[col] -= 1
                col += 1
            rs = int(td.attrs.get("rowspan", "1"))
            if rs > 1:
                spans[col] = rs - 1
            attr = ' rowspan="%d"' % rs if rs > 1 else ""
            cells.append('<td%s data-label="%s">%s</td>' % (attr, esc(head[col] if col < len(head) else ""), inline(td.kids).strip()))
            col += 1
        rows.append("<tr>%s</tr>" % "".join(cells))
    return ('<div class="cx-tw"><table class="cx-t cx-t--text cx-t--fel"><caption>%s</caption><thead><tr>%s</tr></thead>'
            '<tbody>%s</tbody></table></div>' % (esc(caption), "".join('<th scope="col">%s</th>' % esc(h) for h in head), "".join(rows)))


# ---------- programme lists ----------
def slugs():
    with open(os.path.join(SITE, "_q", "curriculum", "programmes.json"), encoding="utf8") as f:
        return {p[0]: p[1] for p in json.load(f)}


def syllabus_href(href, slug):
    m = re.match(r"/Academic/Curriculum/\?id=(\d+)$", href)
    if m and int(m.group(1)) in slug:
        return "/Academic/Curriculum/%s/" % slug[int(m.group(1))]
    return href


def accordion_html(acc, slug):
    tiles = []
    for item in find_all(acc, lambda x: "accordion-item" in x.cls()):
        title = clean(text(find_all(item, lambda x: x.tag == "button")[0]))
        head = [clean(text(th)) for th in find_all(item, lambda x: x.tag == "th")]
        rows = []
        for tr in find_all(item, lambda x: x.tag == "tr" and x.parent.tag == "tbody"):
            tds = [k for k in tr.kids if isinstance(k, Node) and k.tag == "td"]
            dept, prog = clean(text(tds[0])), clean(text(tds[1]))
            cells = '<th scope="row">%s</th><td>%s</td>' % (esc(dept), esc(prog))
            if len(tds) > 2:
                a = find_all(tds[2], lambda x: x.tag == "a")
                if a:
                    cells += ('<td><a class="cx-syl" href="%s">View<span class="cx-sr"> syllabus of %s</span></a></td>'
                              % (esc(syllabus_href(a[0].attrs.get("href", ""), slug)), esc(prog)))
                else:
                    cells += "<td></td>"
            rows.append("<tr>%s</tr>" % cells)
        n = len(rows)
        tiles.append('<details class="cx-tile cx-prog"><summary><span class="cx-tile-t">%s</span>'
                     '<span class="cx-tile-c">%d programme%s</span></summary><div class="cx-tile-b"><div class="cx-tw">'
                     '<table class="cx-t cx-t--text cx-t--prog"><caption>%s programmes offered by the Institute</caption>'
                     '<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div></div></details>'
                     % (esc(title), n, "" if n == 1 else "s", esc(title),
                        "".join('<th scope="col">%s</th>' % esc(h) for h in head), "".join(rows)))
    return "".join(tiles)


# ---------- page body ----------
def blocks(n, out):
    """Flattens the official column into headings, paragraphs, lists, tables and accordions in document order."""
    loose = None  # text and inline tags left outside any <p> (after a list closed it) form one paragraph
    for k in n.kids:
        if isinstance(k, str) or k.tag in INLINE:
            if loose is None:
                if isinstance(k, str) and not k.strip():
                    continue
                loose = Node("p")
                out.append(("p", loose))
            loose.kids.append(k)
            continue
        loose = None
        c = k.cls()
        if "accordion" in c:
            out.append(("acc", k))
        elif k.tag == "h5":
            out.append(("h", k))
        elif k.tag == "p":
            out.append(("p", k))
        elif k.tag in ("ul", "ol"):
            out.append(("ul", k))
        elif k.tag == "table":
            out.append(("table", k))
        else:
            blocks(k, out)
    return out


def body_html(name, rel, slug):
    with open(os.path.join(HERE, "official", name + ".html"), encoding="utf8") as f:
        root = parse(re.sub(r"<!--.*?-->", "", f.read(), flags=re.S))
    secs, cur, last_h, sid = [], None, "", 0

    def start(title, level):
        nonlocal cur, sid
        sid += 1
        cur = {"title": title, "id": "s%d" % sid, "parts": []}
        secs.append(cur)

    for kind, n in blocks(root, []):
        if kind == "h":
            title = clean(text(n))
            if "heading" in n.cls() or cur is None:
                start(title, 2)
            else:
                cur["parts"].append('<h3 class="cx-h3">%s</h3>' % esc(title))
            last_h = title
            continue
        if cur is None:
            start(None, 2)
        if kind == "acc":
            cur["parts"].append('<div class="cx-progs">%s</div>' % accordion_html(n, slug))
        elif kind == "p":
            cur["parts"].append(para(n))
        elif kind == "ul":
            cur["parts"].append(list_html(n))
        elif kind == "table":
            cur["parts"].append(table_html(n, last_h))
    out = []
    for s in secs:
        if s["title"] is None:
            out.append('<div class="cx-sec cx-txt cx-intro">%s</div>' % "".join(s["parts"]))
        else:
            kind = " cx-sec--progs" if "offered by the Institute" in s["title"] else ""
            out.append('<section class="cx-sec cx-txt%s" aria-labelledby="%s"><h2 class="cx-h2" id="%s">%s</h2>%s</section>'
                       % (kind, s["id"], s["id"], esc(s["title"]), "".join(s["parts"])))
    cards = "".join('<li><a class="cx-lv" href="%s"%s><span class="cx-lv-img" style="background-image:url(\'%s%s\')"></span>'
                    '<span class="cx-lv-t"><b>%s</b><span>%s</span><span class="cx-lv-more">%s</span></span></a></li>'
                    % (href, ' aria-current="page"' if href == rel else "", IMG, img, esc(t), esc(s),
                       "You are here" if href == rel else "Explore") for href, t, s, img in RELATED)
    out.append('<section class="cx-sec cx-adm cx-rel" aria-labelledby="cxRelH"><h2 class="cx-h2" id="cxRelH">Related Links</h2>'
               '<ul class="cx-lvs cx-go">%s</ul></section>' % cards)
    return "".join(out)


def all_pages():
    slug = slugs()
    pages = {}
    for name, title, lede, photo in PAGES:
        rel = "/Academic/%s/" % name
        pages[rel] = wrap(rel, title, DESC[name], lede, body_html(name, rel, slug),
                          source="https://www.nitrkl.ac.in" + rel, photo=IMG + photo,
                          keywords="NIT Rourkela, %s, admission, eligibility, programmes, syllabus" % title)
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
