"""Puts a page body into the site's inner-page shell (header, section menu, footer), taken from the base
commit the redesigned sections are built from. Ported from the Faculty and Staff builder."""
import html as H
import os
import re
import subprocess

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
    return s[:a] + "\n" + body.strip() + "\n\n    </div>\n  </div>\n  " + s[b:]
