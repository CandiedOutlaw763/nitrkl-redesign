"""Puts a page body into the site's inner-page shell (header, section menu, footer), taken from the base
commit the redesigned sections are built from. Ported from the Faculty and Staff builder."""
import html as H
import os
import re
import subprocess

try:
    from . import filesizes
except ImportError:
    import filesizes

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BASE_COMMIT = "da7550bb"
REVIEWED = 'Last reviewed <time datetime="2026-12-10">10 Dec 2026</time>'
_cache = {}


def esc(s):
    return H.escape(str(s), quote=True)


def base_page(base):
    if base not in _cache:
        _cache[base] = subprocess.run(["git", "-C", ROOT, "show", "%s:nitrkl%sindex.html" % (BASE_COMMIT, base)],
                                      capture_output=True, check=True).stdout.decode("utf8")
    return _cache[base]


SIZED = re.compile(r"\b\d+(?:\.\d+)?\s?(?:KB|MB|GB|bytes)\b", re.I)


def sized(body):
    """GIGW 5.1.6: every download says its format and size. Adds '(PDF, 1.2 MB)' inside each file link that does not
    already say it (the size of files on the official server comes from tools/curriculum/filesizes.json)."""
    def one(m):
        attrs, inner = m.group(1), m.group(2)
        h = re.search(r'href="([^"]+)"', attrs)
        if not h or SIZED.search(inner) or SIZED.search(attrs) or SIZED.search(body[m.end():m.end() + 60]):
            return m.group(0)
        info = filesizes.meta(H.unescape(h.group(1)))
        if not info:
            return m.group(0)
        return '<a %s>%s<span class="cx-fmeta"> (%s)</span></a>' % (attrs, inner, info)
    return re.sub(r"<a\s([^>]*)>(.*?)</a>", one, body, flags=re.S)


PEOPLE = ("/media/docs/Faculty/Photo/", "/media/docs/Employee/Photo/")


def thumbs(body):
    """DBIM checklist 31: thumbnails under 100 KB. A people photo, or any picture drawn 300 px wide or less, whose file
    is over 100 KB is swapped for a copy saved beside it at 480 px (twice the largest size these are drawn at). The
    original stays where it is, for every other page that uses it."""
    def one(m):
        tag, src = m.group(0), m.group(2)
        w = re.search(r'\swidth="(\d+)"', tag)
        if not (src.startswith(PEOPLE) or (w and int(w.group(1)) <= 300)) or src.endswith(".thumb.webp"):
            return tag
        path = os.path.join(ROOT, "nitrkl", src.lstrip("/"))
        if not os.path.isfile(path) or os.path.getsize(path) <= 100 * 1024:
            return tag
        small = src[:-len(".webp")] + ".thumb.webp"
        out = os.path.join(ROOT, "nitrkl", small.lstrip("/"))
        if not os.path.exists(out):
            from PIL import Image
            im = Image.open(path).convert("RGB")
            im.thumbnail((480, 480))
            im.save(out, "WEBP", quality=80, method=6)
        return tag.replace(m.group(1) + src, m.group(1) + small, 1)
    return re.sub(r'<img\b[^>]*?(\ssrc=")(/media/[^"]+\.webp)"[^>]*>', one, body)


GOV = re.compile(r"^https?://([a-z0-9-]+\.)*(gov\.in|nic\.in|ac\.in|edu\.in|res\.in|ernet\.in)(/|:|$)", re.I)


def outside(body):
    """GIGW 5.4.4: links to sites outside government get the outside-link class, so layout.js warns before leaving."""
    def one(m):
        tag, href = m.group(0), m.group(1)
        if GOV.match(href):
            return tag
        cls = re.search(r'\sclass="([^"]*)"', tag)
        if cls:
            return tag if "outside-link" in cls.group(1).split() else tag.replace(cls.group(0), ' class="%s outside-link"' % cls.group(1), 1)
        return tag.replace("<a ", '<a class="outside-link" ', 1)
    return re.sub(r'<a\s[^>]*?href="(https?://[^"]+)"[^>]*>', one, body)


def wrap(base, title, desc, lede, body, crumb=None, source=None, keywords=None, photo=None):
    """base: the page whose shell is reused. crumb: html that replaces the current breadcrumb item.
    source: official address for the 'Content from the official page' link."""
    s = base_page(base)
    s = s.replace('<link href="/assets/site/inner.css" rel="stylesheet"/>',
                  '<link href="/assets/site/inner.css" rel="stylesheet"/>\n<link href="/assets/site/curriculum.css" rel="stylesheet"/>', 1)
    s = s.replace('<script src="/assets/site/inner.js" defer></script>',
                  '<script src="/assets/site/inner.js" defer></script>\n<script src="/assets/site/curriculum.js" defer></script>', 1)
    assert "/curriculum.css" in s and "/curriculum.js" in s, base
    # the old copies link Central Workshop to a page that does not exist; like the official menu, it opens nothing
    s = s.replace('<li><a href="https://www.nitrkl.ac.in/CentralWorkshop/">Central Workshop</a></li>',
                  '<li><a href="javascript:void(0);">Central Workshop</a></li>', 1)
    s = re.sub(r"<title>[^<]*</title>", "<title>%s | NIT Rourkela</title>" % esc(title), s, count=1)
    meta = '<meta content="%s" name="description"/>' % esc(desc)
    if keywords:
        meta += '\n<meta content="%s" name="keywords"/>' % esc(keywords)
    s = re.sub(r'<meta content="[^"]*" name="description"/>', lambda m: meta, s, count=1)
    s = re.sub(r'\s*data-viewer="[^"]*"', "", s, count=1)
    s = re.sub(r'<nav class="ip-toc".*?</nav>', "", s, count=1, flags=re.S)
    s = re.sub(r'<h1 id="ipTitle">.*?</h1>(\s*<p class="ip-lede"[^>]*>.*?</p>)?',
               lambda m: '<h1 id="ipTitle">%s</h1>\n      <p class="ip-lede">%s</p>' % (esc(title), esc(lede)), s, count=1, flags=re.S)
    if crumb:
        s = re.sub(r'<li aria-current="page">[^<]*</li>', lambda m: crumb, s, count=1)
    if source:
        s = re.sub(r'(<a class="cp-off" href=")[^"]*(" id="ipSource">)', lambda m: m.group(1) + esc(source) + m.group(2), s, count=1)
    if photo:
        s, n = re.subn(r"(<div class=\"ip-hero\" style=\"--ip-hero:url\(')[^']*('\)\">)", lambda m: m.group(1) + photo + m.group(2), s, count=1)
        assert n == 1, base
    s = re.sub(r'Last reviewed <time datetime="[^"]*">[^<]*</time>', REVIEWED, s, count=1)
    a = s.index('<div class="ip-body" id="ipBody">') + len('<div class="ip-body" id="ipBody">')
    b = s.index('<div class="ip-wrap ip-foot">')
    return s[:a] + "\n" + outside(sized(thumbs(body.strip()))) + "\n\n    </div>\n  </div>\n  " + s[b:]
