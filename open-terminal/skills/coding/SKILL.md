---
name: coding
description: How to write, fix, review and improve code and scripts in this container - finding your way in a project, small safe edits, running and testing, lint and format checks, git. Use for any programming task, including "improve this script", debugging an error, or starting a new project.
---

# Coding

## Find your way first
- In a repository: `git status --short` and `git log --oneline -5`.
- Find files and code with `fd`/`rg` piped to `head`, or Open WebUI's `glob_search`/`grep_search` with `max_results`.
- Read files in ranges (`read_file` with `start_line`/`end_line`, or `sed -n '1,80p'`), not whole.
- Before changing anything, find how the project runs and tests: README, `package.json` scripts, `pyproject.toml`, `Makefile`.

## Edit
- Change only what the task needs. Keep the existing style, names and structure.
- Make small targeted replacements (`replace_file_content`, or Pi's edit tool) instead of rewriting whole files, then re-read the changed lines.
- New projects go in `~/<project>/` with `git init`, so every change can be reviewed and undone.
- Do not overwrite a file you did not create without asking (see `safe-changes`). When rewriting a user's script, keep the original as `<file>.orig` first.

## Run and test
- Always bound time and output: `timeout 120 <cmd> 2>&1 | tail -n 40`.
- Python: run with the project venv (see `alpine-env`). Tests: `uv pip install --python .venv/bin/python pytest`, then `.venv/bin/python -m pytest -q -x 2>&1 | tail -n 30`.
- Node: `npm test 2>&1 | tail -n 30`.
- Shell: run the script on sample input in `~/tmp`, never on real data first.
- Read the error, fix the cause, run again. After 3 failed attempts at the same error, stop and report what you found and tried.

## Check before you hand over
- Syntax: `python3 -m py_compile f.py`, `node --check f.js`, `bash -n f.sh`.
- Lint: `ruff check f.py` and `ruff format --diff f.py` for Python, `shellcheck -S warning f.sh` for shell. Fix what they find in the code you wrote or changed.
- Show the change: `git diff --stat` and the relevant hunks, or `diff -u <file>.orig <file> | head -n 80`.

## Improving an existing script
1. Read it in ranges, then run it once on safe sample input to see what it does now.
2. List the concrete problems before changing anything: bugs, unquoted variables, missing error handling, hard-coded paths, needless complexity. Keep its interface (arguments, input, output) unless asked to change it.
3. Fix in small steps and re-run after each one.
   - Shell: `set -eu`, quote `"$vars"`, `mktemp` for temporary files, check that commands exist, meaningful exit codes. Run `shellcheck`.
   - Python: `argparse`, `pathlib`, clear error messages and exit codes, no bare `except:`. Run `ruff check`.
4. Report briefly: what was wrong, what you changed, how you tested it.

## Git
- Commit only when asked. Then: `git status`, `git diff --staged` (check for secrets), `git commit -m "<what and why>"`.
- Never push, force or rewrite history without asking (see `safe-changes`).
