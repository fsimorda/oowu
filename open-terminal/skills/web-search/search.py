#!/usr/bin/env python3
"""Search the web with DuckDuckGo's HTML page and print a short list of results.

usage: search.py QUERY [-n COUNT]
Exit codes: 0 results, 1 no results or network error, 2 refused by DuckDuckGo (bot check).
"""
import argparse
import html
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0"


def clean(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def real_url(href):
    href = html.unescape(href)
    if href.startswith("//"):
        href = "https:" + href
    parsed = urllib.parse.urlparse(href)
    if parsed.netloc.endswith("duckduckgo.com") and parsed.path == "/l/":
        return urllib.parse.parse_qs(parsed.query).get("uddg", [href])[0]
    return href


def main():
    parser = argparse.ArgumentParser(description="Search the web (DuckDuckGo) and print titles, URLs and snippets.")
    parser.add_argument("query", nargs="+")
    parser.add_argument("-n", type=int, default=5, help="number of results, default 5, at most 10")
    args = parser.parse_args()

    url = "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": " ".join(args.query)})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20) as response:
            page = response.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError) as error:
        print(f"Search failed: {error}")
        return 1

    results = []
    for block in page.split('<div class="result ')[1:]:
        if "result--ad" in block[:200]:
            continue
        link = re.search(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not link:
            continue
        snippet = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', block, re.S)
        results.append((clean(link.group(2)), real_url(link.group(1)), clean(snippet.group(1)) if snippet else ""))
        if len(results) >= min(args.n, 10):
            break

    if not results:
        if "anomaly" in page or "captcha" in page.lower():
            print("DuckDuckGo refused the request (bot check). Wait a minute or rephrase; do not retry in a loop.")
            return 2
        print("No results.")
        return 1

    for number, (title, link, snippet) in enumerate(results, 1):
        print(f"{number}. {title}\n   {link}")
        if snippet:
            print(f"   {snippet[:240]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
