#!/usr/bin/env python3
"""Fetch a web page and print its readable text, capped so it does not flood the context.

usage: page.py URL [--grep WORD ...] [--max CHARS] [--offset CHARS]
"""
import argparse
import html.parser
import re
import sys
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0"
SKIP = {"script", "style", "noscript", "svg", "template", "title", "nav", "aside", "footer", "form", "button", "select"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
BLOCK = {"p", "div", "li", "tr", "br", "hr", "section", "article", "main", "header", "pre", "blockquote",
         "table", "ul", "ol", "dl", "dt", "dd", "h1", "h2", "h3", "h4", "h5", "h6", "figcaption"}
# Menus, language lists, sidebars and reference lists, recognised by class or id. Only on tags that are
# always closed, so skipping always ends.
CONTAINERS = {"div", "ul", "ol", "section", "table", "span", "header"}
BOILERPLATE = ("dropdown", "menu", "sidebar", "navbox", "catlinks", "editsection", "noprint", "breadcrumb",
               "cookie", "portlet", "reflist", "references", "toc")
ROLES = {"navigation", "search", "menu", "menubar", "dialog", "contentinfo"}


class Text(html.parser.HTMLParser):
    """Collect visible text, only from <main>/<article> when the page has one."""

    def __init__(self, main_only):
        super().__init__(convert_charrefs=True)
        self.main_only = main_only
        self.main_depth = 0
        self.skip_tag = None
        self.skip_depth = 0
        self.parts = []

    @staticmethod
    def boilerplate(tag, attrs):
        if tag not in CONTAINERS:
            return False
        attrs = dict(attrs)
        if (attrs.get("role") or "") in ROLES:
            return True
        tokens = f"{attrs.get('class') or ''} {attrs.get('id') or ''}".lower().split()
        return any(marker in token for token in tokens for marker in BOILERPLATE)

    def handle_starttag(self, tag, attrs):
        if self.skip_tag:
            if tag == self.skip_tag:
                self.skip_depth += 1
            return
        if tag in VOID:
            if tag in BLOCK:
                self.parts.append("\n")
            return
        if tag in SKIP or self.boilerplate(tag, attrs):
            self.skip_tag, self.skip_depth = tag, 1
            return
        if tag in ("main", "article"):
            self.main_depth += 1
        if tag in BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.skip_tag:
            if tag == self.skip_tag:
                self.skip_depth -= 1
                if not self.skip_depth:
                    self.skip_tag = None
            return
        if tag in VOID:
            return
        if tag in ("main", "article"):
            self.main_depth = max(0, self.main_depth - 1)
        if tag in BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.skip_tag or (self.main_only and not self.main_depth):
            return
        self.parts.append(data)


def extract(page, main_only):
    parser = Text(main_only)
    parser.feed(page)
    text = "".join(parser.parts)
    text = re.sub(r"\[\s*(\d+|edit|citation needed|update)\s*\]", "", text)
    lines = (re.sub(r"[ \t\r\f\v]+", " ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


def readable(page):
    if re.search(r"<(main|article)\b", page, re.I):
        text = extract(page, main_only=True)
        if len(text) >= 200:
            return text
    return extract(page, main_only=False)


def main():
    parser = argparse.ArgumentParser(description="Print the readable text of a web page, capped.")
    parser.add_argument("url")
    parser.add_argument("--grep", nargs="+", metavar="WORD", help="print only paragraphs containing any of these words")
    parser.add_argument("--max", type=int, default=4000, help="most characters to print, default 4000")
    parser.add_argument("--offset", type=int, default=0, help="skip this many characters first, to read on")
    args = parser.parse_args()

    try:
        request = urllib.request.Request(args.url, headers={"User-Agent": UA})
        with urllib.request.urlopen(request, timeout=20) as response:
            kind = response.headers.get_content_type()
            raw = response.read(5_000_000)
            charset = response.headers.get_content_charset() or "utf-8"
    except urllib.error.HTTPError as error:
        print(f"HTTP {error.code} for {args.url}")
        return 1
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        print(f"Fetch failed: {error}")
        return 1

    if not (kind.startswith("text/") or kind in ("application/json", "application/xml", "application/xhtml+xml")):
        print(f"Not a text page ({kind}). Download it to ~/tmp with curl and inspect it with a suitable tool.")
        return 1
    page = raw.decode(charset, "replace")
    text = readable(page) if "html" in kind else page

    if args.grep:
        words = [word.lower() for word in args.grep]
        text = "\n".join(line for line in text.split("\n") if any(word in line.lower() for word in words))
        if not text:
            print("No paragraph mentions: " + ", ".join(args.grep))
            return 1

    shown = text[args.offset:args.offset + args.max]
    print(shown)
    end = args.offset + len(shown)
    if end < len(text):
        print(f"\n[{end} of {len(text)} characters shown; read on with --offset {end}, or narrow with --grep]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
