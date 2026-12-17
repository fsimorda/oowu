---
name: translate
description: Translating text, documents and files between languages. Use for any translation, and always for long texts or files, which have to be translated part by part to fit the context.
---

# Translate

## Rules
- Keep the meaning, tone and formatting: Markdown, lists, tables, line breaks, placeholders such as `{name}` or `%s`.
- Do not translate code, commands, file paths, URLs, identifiers, product names or quoted error messages.
- Write natural phrasing in the target language, not word for word. Keep names and terms consistent: in long texts, pick the key terms in the first part and reuse them.
- If the target language is not clear, ask.

## Short text
Translate it directly in the reply, without tools.

## Long text or a file
Never read a long document whole or paste the translation into the chat. Work part by part, file to file.
1. Text formats only (`.txt`, `.md`, `.srt`, `.html`, ...). For PDF or Office files, ask the user for a text export.
2. Check the size: `wc -c FILE`. Up to about 6,000 characters, read it and write the translation to the output file in one go.
3. Longer files:
   ```sh
   python3 ~/.agents/skills/translate/parts.py split FILE          # prints the parts folder DIR
   python3 ~/.agents/skills/translate/parts.py next DIR            # prints the next part and its .out path
   ```
   Translate exactly the printed part and write it to the printed `.out` path with your file tool. Do not repeat the text in the chat. Run `next` again until it says all parts are done.
4. Join, with the output next to the original, for example `report.en.md`:
   ```sh
   python3 ~/.agents/skills/translate/parts.py join DIR OUTPUT
   ```
5. Reply with the output path (in Open WebUI, show the file with `display_file`) and one line about the result.

Every part stays in the chat history. After about 8 parts, stop and tell the user to continue in a new message or a new chat: the progress is saved in DIR, and `next` picks up where you left off.
