---
name: web-search
description: Search the web and read pages without flooding the context. Use when the answer needs real-time, technical or unknown information, such as current versions, news, documentation, error messages or facts to check.
---

# Web search

- Never put private data in a query or URL: no secrets, private code or file contents, personal names, internal hostnames (see `safe-changes`).
- If you have Open WebUI's `search_web` tool, you may use it for step 1. Read pages with `page.py` below: its output is capped, unlike `fetch_url` or `curl`.
- Never `curl` a whole page into the chat or print downloaded HTML. Read at most 2 or 3 pages per question.

## 1. Search
```sh
python3 ~/.agents/skills/web-search/search.py "your query"        # 5 results: title, URL, snippet
python3 ~/.agents/skills/web-search/search.py "your query" -n 10
```
- For high-trust results add `site:wikipedia.org`, an official site (`site:docs.python.org`) or government sites (`site:gov`).
- If the snippets already answer the question, stop here.
- Exit code 2 means DuckDuckGo refused the request (bot check): wait or rephrase, do not retry in a loop.

## 2. Read
- Wikipedia: the summary is usually enough (title with underscores):
  ```sh
  curl -s "https://en.wikipedia.org/api/rest_v1/page/summary/Alpine_Linux" | jq -r .extract
  ```
- Any page, main text only, without menus and scripts:
  ```sh
  python3 ~/.agents/skills/web-search/page.py URL --grep musl glibc   # only paragraphs with these words
  python3 ~/.agents/skills/web-search/page.py URL                     # the first 4000 characters
  python3 ~/.agents/skills/web-search/page.py URL --offset 4000       # the next part
  ```
  Prefer `--grep` with the words you are looking for.

## 3. Answer
- [Direct answer]
- Evidence: the key points from the pages
- Sources: the URLs you used
