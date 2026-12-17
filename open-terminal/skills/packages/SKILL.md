---
name: packages
description: How to install system packages with sudo apk, what sudo allows and refuses, and what to tell the user. Use when a tool, library or compiler is missing, or before any apk, global npm, uv tool, pip or cargo install.
---

# Installing packages

- First check what is installed (`command -v <tool>`, the `alpine-env` skill) and prefer it.
- The only root command is exactly: `sudo apk add --no-cache <pkg> [<pkg> ...]`, with plain package names and no password.
- sudo refuses everything else: other commands, `apk del`/`upgrade`, any option (`--allow-untrusted`, `--repository`, ...), version pins and `.apk` file paths. Do not try to work around it.
- Ask first, in chat: name the packages and why. Ask for compilers (`build-base`) only when a build truly needs them.
- Global installs (`npm -g`, `uv tool install`, `pip` outside a venv, `cargo install`) also need a yes first. Prefer project-local installs.
- To remove a package or anything else that needs root, ask the user to run it: `docker exec -u root open-terminal <command>`.
- Packages added this way vanish when the container is recreated. Tell the user to add the ones you rely on to the Dockerfile.
- Installing from npm or PyPI runs third-party code: prefer well-known packages and look at unfamiliar ones first.
