#!/usr/bin/env python3
"""Make a PDF from Markdown, plain text, HTML or a web page, with headless Chromium.

usage: make_pdf.py INPUT [OUTPUT] [--title TEXT] [--paper A4|A5|A3|Letter|Legal] [--landscape]
                   [--css FILE] [--no-page-numbers] [--html FILE]

INPUT is a .md/.markdown, .txt, .html/.htm file or an http(s) URL. OUTPUT defaults to INPUT with .pdf.
"""
import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PAGE_CSS = """
@page {
  size: PAPER;
  margin: 18mm 16mm 20mm 16mm;
  NUMBERS
}
"""
NUMBERS = '@bottom-center { content: counter(page) " / " counter(pages); font-size: 8.5pt; color: #777; }'

DOCUMENT_CSS = """
html { font-family: "DejaVu Sans", "Open Sans", sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1a1a1a; }
body { margin: 0; }
h1, h2, h3, h4 { line-height: 1.2; margin: 1.2em 0 0.4em; break-after: avoid; }
h1 { font-size: 20pt; margin-top: 0; }
h2 { font-size: 15pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; }
h3 { font-size: 12.5pt; }
p, ul, ol, dl { margin: 0 0 0.6em; }
a { color: #1a4fa0; text-decoration: none; }
code, pre { font-family: "DejaVu Sans Mono", monospace; font-size: 9pt; }
code { background: #f3f3f3; padding: 0 2pt; border-radius: 2pt; }
pre { background: #f6f6f6; border: 1px solid #ddd; padding: 6pt 8pt; white-space: pre-wrap; overflow-wrap: anywhere; }
pre code { background: none; padding: 0; }
table { border-collapse: collapse; width: 100%; margin: 0 0 0.8em; font-size: 9.5pt; }
th, td { border: 1px solid #bbb; padding: 3pt 5pt; text-align: left; vertical-align: top; }
th { background: #eee; }
thead { display: table-header-group; }
tr, img, figure, pre, blockquote { break-inside: avoid; }
blockquote { margin: 0 0 0.6em; padding-left: 8pt; border-left: 3px solid #ccc; color: #555; }
img { max-width: 100%; }
hr { border: none; border-top: 1px solid #ccc; margin: 1em 0; }
.page-break { break-after: page; }
"""


def load_markdown():
    """Python-Markdown, restarting under the system Python when this one lacks it."""
    try:
        import markdown
        return markdown
    except ImportError:
        # `python3` on PATH is Open Terminal's venv; Python-Markdown is installed for the system Python
        system = "/usr/bin/python3"
        if os.environ.get("MAKE_PDF_REEXEC") != "1" and os.path.exists(system):
            os.environ["MAKE_PDF_REEXEC"] = "1"
            os.execv(system, [system, os.path.abspath(__file__), *sys.argv[1:]])
        sys.exit("Python-Markdown is missing (Alpine package py3-markdown).")


def markdown_to_html(text):
    return load_markdown().markdown(text, extensions=["extra", "toc", "sane_lists"], output_format="html")


def page_css(args):
    paper = args.paper + (" landscape" if args.landscape else "")
    return PAGE_CSS.replace("PAPER", paper).replace("NUMBERS", "" if args.no_page_numbers else NUMBERS)


def document(body, title, base, css):
    return (f'<!DOCTYPE html>\n<html><head><meta charset="utf-8"><title>{html.escape(title)}</title>\n'
            f'<base href="{base}">\n<style>{css}</style></head>\n<body>\n{body}\n</body></html>\n')


def build_html(source, args):
    """The HTML to print, with relative links and images resolved against the source's folder."""
    text = source.read_text(encoding="utf-8")
    base = source.parent.as_uri() + "/"
    extra = Path(args.css).expanduser().read_text(encoding="utf-8") if args.css else ""
    suffix = source.suffix.lower()

    if suffix in (".html", ".htm"):
        # keep the page as it is; only add the paper size, page numbers, charset and base it may lack
        inject = page_css(args) + extra
        head = "" if re.search(r"<meta[^>]+charset", text, re.I) else '<meta charset="utf-8">'
        head += "" if re.search(r"<base\b", text, re.I) else f'<base href="{base}">'
        head += f"<style>{inject}</style>"
        match = re.search(r"<head\b[^>]*>", text, re.I) or re.search(r"<html\b[^>]*>", text, re.I)
        return text[:match.end()] + head + text[match.end():] if match else head + text

    if suffix in (".md", ".markdown"):
        body = markdown_to_html(text)
    else:
        body = f'<pre style="background:none;border:none;padding:0">{html.escape(text)}</pre>'
    heading = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
    title = args.title or (re.sub(r"<[^>]+>", "", heading.group(1)).strip() if heading else source.stem)
    return document(body, title, base, page_css(args) + DOCUMENT_CSS + extra)


def main():
    parser = argparse.ArgumentParser(description="Make a PDF from Markdown, text, HTML or a web page.")
    parser.add_argument("input", help=".md, .txt or .html file, or an http(s) URL")
    parser.add_argument("output", nargs="?", help="PDF to write, default: INPUT with .pdf")
    parser.add_argument("--title", help="document title (PDF metadata), default: first heading")
    parser.add_argument("--paper", default="A4", choices=["A3", "A4", "A5", "Letter", "Legal"])
    parser.add_argument("--landscape", action="store_true")
    parser.add_argument("--css", help="extra CSS file, applied after the built-in style")
    parser.add_argument("--no-page-numbers", action="store_true")
    parser.add_argument("--html", metavar="FILE", help="also save the generated HTML, to adjust and print again")
    parser.add_argument("--force", action="store_true", help="overwrite an existing OUTPUT")
    args = parser.parse_args()

    is_url = re.match(r"https?://", args.input) is not None
    if is_url and not args.output:
        parser.error("give an OUTPUT path for a web page")
    source = None if is_url else Path(args.input).expanduser().resolve()
    if source and not source.is_file():
        parser.error(f"{source} is not a file")
    if source and source.suffix.lower() in (".md", ".markdown"):
        load_markdown()  # before anything is created: a restart would skip the cleanup
    output = Path(args.output).expanduser().resolve() if args.output else source.with_suffix(".pdf")
    if output.exists() and not args.force:
        print(f"{output} exists. Choose another name, or ask the user before using --force.")
        return 1
    chromium = shutil.which("chromium") or shutil.which("chromium-browser")
    if not chromium:
        print("Chromium is not installed.")
        return 1

    (Path.home() / "tmp").mkdir(exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="make-pdf-", dir=Path.home() / "tmp"))
    try:
        if is_url:
            target, wait = args.input, ["--virtual-time-budget=10000"]
        else:
            page = scratch / "page.html"
            page.write_text(build_html(source, args), encoding="utf-8")
            if args.html:
                shutil.copyfile(page, Path(args.html).expanduser())
            target, wait = page.as_uri(), []
        output.parent.mkdir(parents=True, exist_ok=True)
        command = [chromium, "--headless", "--no-sandbox", "--disable-gpu", "--disable-extensions",
                   "--no-first-run", "--no-default-browser-check", "--hide-scrollbars",
                   f"--user-data-dir={scratch / 'profile'}", "--no-pdf-header-footer",
                   "--generate-pdf-document-outline", *wait, f"--print-to-pdf={output}", target]
        try:
            run = subprocess.run(command, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            print("Chromium did not finish within 180 seconds.")
            return 1
        if run.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
            print(f"Chromium failed (exit {run.returncode}):")
            print("\n".join((run.stderr or run.stdout).strip().splitlines()[-15:]))
            return 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    pages = len(re.findall(rb"/Type\s*/Page[^s]", output.read_bytes()))
    size = output.stat().st_size
    print(f"Wrote {output}: {f'{pages} pages, ' if pages else ''}{size / 1024:.0f} KiB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
