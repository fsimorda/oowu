#!/usr/bin/env python3
"""Split a long text file into parts, hand them out one at a time, and join the results.

For work that does not fit the context in one go, such as translating a long document.
Progress lives in files, so the work can go on in a later message or a new chat.

usage:
  parts.py split FILE [--size CHARS]    split FILE at paragraph breaks into DIR/001.txt, 002.txt, ...
  parts.py next DIR                     print the next part that has no DIR/NNN.out yet
  parts.py join DIR OUTPUT [--force]    join DIR/*.out in order into OUTPUT
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path.home() / "tmp" / "parts"


# Where a piece longer than the part size may be cut, best first: after a blank line, a line,
# a sentence, a space. Cutting in the middle of a word is the last resort.
BREAKS = (r"(?<=\n\n)", r"(?<=\n)", r"(?<=[.!?。！？]\s)", r"(?<= )")


def pieces(text, size, level=0):
    """Pieces of text no longer than size, cut at the best break available."""
    if len(text) <= size:
        yield text
    elif level < len(BREAKS):
        for piece in re.split(BREAKS[level], text):
            yield from pieces(piece, size, level + 1)
    else:
        for start in range(0, len(text), size):
            yield text[start:start + size]


def split(args):
    source = Path(args.file).expanduser().resolve()
    try:
        text = source.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        print(f"Cannot read {source} as UTF-8 text: {error}")
        return 1
    folder = ROOT / re.sub(r"[^\w.-]+", "_", source.name)
    if folder.exists() and any(folder.iterdir()):
        print(f"{folder} already exists. Continue with: parts.py next {folder}")
        return 1
    folder.mkdir(parents=True, exist_ok=True)

    parts, current = [], ""
    for piece in pieces(text, args.size):
        if current and len(current) + len(piece) > args.size:
            parts.append(current)
            current = ""
        current += piece
    if current:
        parts.append(current)

    for number, part in enumerate(parts, 1):
        (folder / f"{number:03}.txt").write_text(part, encoding="utf-8")
    (folder / "SOURCE").write_text(f"{source}\n", encoding="utf-8")
    print(f"{len(text)} characters in {len(parts)} parts: {folder}")
    print(f"Next: parts.py next {folder}")
    return 0


def done(part):
    out = part.with_suffix(".out")
    return out.exists() and out.read_text(encoding="utf-8").strip() != ""


def next_part(args):
    folder = Path(args.dir).expanduser().resolve()
    parts = sorted(folder.glob("[0-9][0-9][0-9].txt"))
    if not parts:
        print(f"No parts in {folder}. Split a file first: parts.py split FILE")
        return 1
    todo = [part for part in parts if not done(part)]
    if not todo:
        print(f"All {len(parts)} parts are done. Join them: parts.py join {folder} OUTPUT")
        return 0
    part = todo[0]
    print(f"Part {parts.index(part) + 1} of {len(parts)} ({len(parts) - len(todo)} done). "
          f"Write the result of exactly this part to: {part.with_suffix('.out')}")
    print("-----")
    print(part.read_text(encoding="utf-8").rstrip("\n"))
    return 0


def join(args):
    folder = Path(args.dir).expanduser().resolve()
    parts = sorted(folder.glob("[0-9][0-9][0-9].txt"))
    missing = [part.with_suffix(".out").name for part in parts if not done(part)]
    if not parts or missing:
        print("Not done yet, missing: " + (", ".join(missing) if parts else "all parts"))
        return 1
    output = Path(args.output).expanduser().resolve()
    if output.exists() and not args.force:
        print(f"{output} exists. Choose another name, or ask the user before using --force.")
        return 1

    joined = []
    for part in parts:
        original = part.read_text(encoding="utf-8")
        result = part.with_suffix(".out").read_text(encoding="utf-8").strip()
        # keep the spaces and paragraph breaks between parts as they were in the original
        before = original[:len(original) - len(original.lstrip())]
        after = original[len(original.rstrip()):]
        joined.append(before + result + after)
    text = "".join(joined)
    output.write_text(text, encoding="utf-8")
    original_size = sum(len(part.read_text(encoding="utf-8")) for part in parts)
    print(f"Wrote {output}: {len(parts)} parts, {len(text)} characters (original {original_size}).")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Work through a long text file part by part.")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("split", help="split FILE into parts")
    command.add_argument("file")
    command.add_argument("--size", type=int, default=4000, help="most characters per part, default 4000")
    command.set_defaults(run=split)
    command = commands.add_parser("next", help="print the next part to do")
    command.add_argument("dir")
    command.set_defaults(run=next_part)
    command = commands.add_parser("join", help="join the results into OUTPUT")
    command.add_argument("dir")
    command.add_argument("output")
    command.add_argument("--force", action="store_true", help="overwrite OUTPUT")
    command.set_defaults(run=join)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
