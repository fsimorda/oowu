---
name: pdf
description: Creating PDF files - reports, letters, notes, documentation, exports of Markdown or HTML, and saving web pages as PDF. Use whenever the user wants a PDF as the result.
---

# PDF

Write the content as Markdown (or HTML for a custom layout), then convert it. Headless Chromium does the printing, so the layout follows normal HTML and CSS.

```sh
python3 ~/.agents/skills/pdf/make_pdf.py report.md                          # writes report.pdf: A4, page numbers
python3 ~/.agents/skills/pdf/make_pdf.py report.md out/report.pdf --title "Q4 report"
python3 ~/.agents/skills/pdf/make_pdf.py layout.html layout.pdf --landscape
python3 ~/.agents/skills/pdf/make_pdf.py https://example.com/article page.pdf
```
Options: `--paper A4|A5|A3|Letter|Legal` (default A4), `--landscape`, `--no-page-numbers`, `--css extra.css`, `--html FILE` (also save the generated HTML, to adjust it and convert that), `--force` (overwrite an existing PDF).

## Writing the source
- Put the files in the user's project folder or `~/<project>/`, and write the Markdown with your file tool.
- Markdown supports tables, footnotes, fenced code blocks and `[TOC]` for a table of contents. Raw HTML works inside it.
- New page: a line with `<div class="page-break"></div>`.
- Images and charts: save PNG or SVG files next to the Markdown and link them, `![Sales](sales.png)`. Draw charts with matplotlib in a project venv (see `alpine-env`).
- Czech and other non-English text works with the built-in DejaVu fonts.
- Custom look: put CSS in a file and pass `--css`, for example `h1 { color: #0a5; } html { font-size: 11pt; }`, or write HTML with your own `<style>`. Paper and margins: `@page { size: A4; margin: 2cm; }`.
- Web pages print in the site's own print layout and paper size (often US Letter).

## Check and deliver
```sh
python3 -c "from pypdf import PdfReader as R; r = R('report.pdf'); print(len(r.pages), 'pages'); print(r.pages[0].extract_text()[:400])"
```
- Look for missing text or broken characters. If a table or image is cut off, adjust the source (smaller table font, `--landscape`) and convert again with `--force`. That is fine for a PDF you made in this task; ask before overwriting anything else.
- In Open WebUI, show the PDF with `display_file`, then say in one line what it contains. Do not paste the content into the chat.
