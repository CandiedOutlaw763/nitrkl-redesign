"""File format and size for every download link on our pages (GIGW 5.1.6: title, format and size for all
downloadable material).

Sizes of files on the official server come from its response headers (a HEAD request, nothing is downloaded) and
are kept in filesizes.json so that a build never needs the network: run `python tools/curriculum/filesizes.py URL...`
or `--from FILE` to add new ones. Files the site hosts itself are measured on disk."""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "..", "nitrkl")
CACHE = os.path.join(HERE, "filesizes.json")
FILE = re.compile(r"\.(pdf|docx?|xlsx?|pptx?|zip|rar|csv|odt|ods)(?=$|[?#])", re.I)
_cache = None


def cache():
    global _cache
    if _cache is None:
        _cache = json.load(open(CACHE, encoding="utf8")) if os.path.exists(CACHE) else {}
    return _cache


def human(n):
    if n < 1024 * 1024:
        return "%d KB" % max(1, round(n / 1024))
    return "%.1f MB" % (n / 1024 / 1024)


def kind(url):
    m = FILE.search(urllib.parse.urlsplit(url).path)
    return m.group(1).upper() if m else None


def meta(url):
    """'PDF, 1.2 MB' for a download link, None when it is not a file or its size is not known."""
    k = kind(url)
    if not k:
        return None
    path = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
    if not url.startswith("http"):
        local = os.path.join(SITE, path.lstrip("/"))
        if os.path.isfile(local):
            return "%s, %s" % (k, human(os.path.getsize(local)))
    n = cache().get(url)
    return "%s, %s" % (k, human(n)) if isinstance(n, int) and n > 0 else None


def fetch(urls, pause=0.15):
    c = cache()
    todo = [u for u in urls if u.startswith("http") and u not in c]
    for i, u in enumerate(todo, 1):
        try:
            q = urllib.request.Request(urllib.parse.quote(u, safe=":/?#[]@!$&'()*+,;=%"), method="HEAD",
                                       headers={"User-Agent": "Mozilla/5.0 (site build: file size check)"})
            with urllib.request.urlopen(q, timeout=20) as r:
                c[u] = int(r.headers.get("Content-Length") or 0) or "no-length"
        except Exception as e:  # recorded so the report can list broken links
            c[u] = "error: %s" % str(e)[:80]
        if i % 50 == 0:
            print(i, "/", len(todo), flush=True)
            json.dump(c, open(CACHE, "w", encoding="utf8"), indent=0, sort_keys=True)
        time.sleep(pause)
    json.dump(c, open(CACHE, "w", encoding="utf8"), indent=0, sort_keys=True)
    return c


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--from"]:
        args = [l.strip() for l in open(args[1], encoding="utf8") if l.strip()]
    fetch(args)
    bad = {u: v for u, v in cache().items() if not isinstance(v, int)}
    print("cached", len(cache()), "problems", len(bad))
    for u, v in list(bad.items())[:40]:
        print(" ", v, u)
