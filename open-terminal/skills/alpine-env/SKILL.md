---
name: alpine-env
description: What is installed in this Alpine container, musl and BusyBox quirks, and how to set up Python and Node projects. Use before installing anything, when a command, flag or binary fails, or when starting a Python or Node project.
---

# Alpine environment

- OS: Alpine Linux 3.25 (musl libc, BusyBox userland). Prebuilt glibc-only binaries will not run.
- Open Terminal, the Xvnc/XFCE desktop and Chromium (Desktop and Browser tabs) run in this same container and share its CPU and RAM.
- The software below is declared. If reality differs, trust `command -v` and tell the user.

## Python
- `python3` on PATH is Python 3.14 from the Open Terminal venv `/opt/venv`, without pip. Do not touch `/opt/venv`.
- The system Python `/usr/bin/python3` has Python-Markdown (`py3-markdown`), used by the `pdf` skill.
- Use a venv per project:
  `uv venv --python /usr/bin/python3 ~/<project>/.venv`, then `uv pip install --python ~/<project>/.venv/bin/python <pkg>...`
- There is no compiler: packages without musllinux wheels fail to build. Say so instead of working around it (see the `packages` skill for `build-base`).

## Node
- Node 26 + npm. Install project-local: `npm install --ignore-scripts` (allow scripts only if needed). No `npm -g`.
- Cap memory with `NODE_OPTIONS=--max-old-space-size=2048`.

## Scratch and caches
- `mkdir -p ~/tmp && export TMPDIR=~/tmp`. Caches already default to `~/.cache` and `~/.npm`.

## Installed
- Runtimes: Python 3.14, Node 26 + npm, `uv`.
- Dev and file tools: `git`, `rg` (ripgrep), `fd`, `jq`, `ruff` (Python lint and format), `shellcheck`, `file`, `curl`, `wget`, `rsync`, `tar`, `gzip`, `zip`, `7z`, `sqlite3`, `openssl`, `ssh`/`scp`/`sftp`, `screen`, `vim`, `hx` (helix, no syntax grammars), `starship` (prompt only), `bash`.
- Agent and app: `pi` (global npm), Open Terminal (`open-terminal`, in `/opt/venv`), `tini`, `sudo` (only `sudo apk add --no-cache <pkg>`).
- Desktop and browser, managed by Open Terminal (do not start your own sessions): `Xvnc` (alias `Xtigervnc`), `xfce4`, `xfce4-terminal`, `dbus`, `xauth`, `xdotool`, `scrot`, `xclip`, `chromium` (the sandbox is off via `OPEN_TERMINAL_BROWSER_NO_SANDBOX`).
- Everything else comes from BusyBox: `ls`, `cp`, `mv`, `rm`, `sed`, `awk`, `grep`, `find`, `xargs`, `ps`, `top`, `free`, `nproc`, `nice`, `timeout`, `less`, `diff`, `tree`, `lsof`, `netstat`, `nc`, `ping`, `nslookup`, ...
  Flags differ from GNU, so check `<cmd> --help`, or use `rg` and `fd`.

## Not installed
- `doas`, compilers and headers (`gcc`, `make`, `musl-dev`, `python3-dev`), `man`, `patch` (use `git apply`), `ss` (use `netstat`), GNU coreutils/sed/grep/findutils/procps, `docker`, GPU libraries.
