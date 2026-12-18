# Local LLM - Ollama + Open WebUI + ComfyUI in Docker/Podman for NVIDIA GPU

| Service | Host port | What it does |
| --- | --- | --- |
| `ollama` | `127.0.0.1:11434` | runs the LLMs on the GPU |
| `comfyui` | `127.0.0.1:8188` | image generation and editing (FLUX.2 klein 4B) |
| `open-webui` | `127.0.0.1:3003` | the web UI |
| `open-terminal` | `127.0.0.1:8282` | sandbox for the models and the [Pi](https://pi.dev) agent: shell, desktop, browser |
| `ollama-pull`, `comfyui-pull` | - | one-shot jobs that download the models |

## How to run

1. Create the 100 GB disk for Open Terminal, once (see [Open Terminal disk](#open-terminal-disk)).
2. Start everything:
   ```sh
   git clone https://github.com/fsimorda/oowu.git && cd oowu
   cp .env.example .env        # set OPEN_TERMINAL_API_KEY, e.g. openssl rand -hex 24
   docker compose up -d --build
   ```
   The first start downloads the models: `docker compose logs -f ollama-pull comfyui-pull`.
3. Open Open WebUI (the first account becomes admin) and in the admin settings add:
   - Images & Videos: a ComfyUI connection, URL `http://comfyui:8188`
   - Integrations > Open Terminal: URL `http://open-terminal:8000`, auth Bearer, the key from `.env`

## Configuration

- Change the URL in the `open-webui` environment (`WEBUI_URL`, `CORS_ALLOW_ORIGIN`). Cookies are HTTPS-only, so run it behind a reverse proxy. With nginx, pass the websocket headers (`Upgrade`, `Connection "upgrade"`, `proxy_http_version 1.1`) and set `proxy_buffering off`.
- All ports are bound to `127.0.0.1`. I prefer to have things local with a secure reverse proxy in front of Open WebUI only. Ollama and ComfyUI have no authentication, never expose them.
- Models: edit the list in `ollama-pull`, or `docker exec ollama ollama pull <model>`.
- My setup has 16 GB VRAM, hence the q8_0 KV cache and one model at a time. The context is 64k for every model (`OLLAMA_CONTEXT_LENGTH=65536`), room for Open Terminal's tools and their output. With bigger models the cache no longer fits next to the weights and Ollama runs part of the model on the CPU, which makes long prompts very slow. Check with `docker logs ollama 2>&1 | grep "layers to GPU"`: every load should say all layers, such as `offloaded 31/31 layers to GPU` (`ollama ps` still shows a few % CPU, the token table llama.cpp always keeps in RAM). If not, lower **num_ctx (Ollama)** for that model in Workspace > Models > edit > Advanced Params, in the model and not per chat (a per-chat value reloads the model for title requests, and switching it on pre-fills a tiny 2048). Ollama and ComfyUI share the GPU, see [Images](#images).
- NVIDIA: no container toolkit. The compose file passes the `/dev/nvidia*` devices and mounts the driver from `/opt/nvidia`; the location of drivers differs by distribution. I use Alpine Linux on my server, where the driver had to be compiled from source because of musl. Check with `docker exec ollama nvidia-smi`.

## Images

FLUX.2 klein in ComfyUI needs about 10 GB of VRAM while it works, so it fails ("out of memory") next to a big chat model such as `gemma4:26b-a4b-it-qat`, which takes 13 GB with a 64k context. ComfyUI hands its VRAM back after each image (`--disable-smart-memory`), so the chat model loads fully again afterwards.

For pictures, use an **Image** model with a small base model: Ollama keeps one model loaded, so picking it unloads the big one and leaves ComfyUI the room. Create it once in Workspace > Models > **+**:

- Name `Image`, base model `qwen3.5:4b` (pulled by `ollama-pull`).
- **Default Features**: Image Generation on, so the **Image** switch in the **+** menu is on in every chat with it. **Builtin Tools**: only Image Generation and Time & Calculation.
- Advanced Params: **num_ctx (Ollama)** `8192`, Function Calling Default or Native.
- System prompt:

  ```
  You create and edit images with the generate_image tool. For every request, call it once with a detailed prompt in English, even when the user writes in another language: the subject, the setting, the composition, the lighting and the style, in plain sentences. Put any text that must appear in the image in quotes. Pass a size such as 1536x1024 (landscape), 1024x1536 (portrait) or 1024x1024 when the user wants a format. Never write code to draw a picture. After the tool returns, answer in one short sentence in the user's language.
  ```

Editing uploaded images needs an edit workflow in the ComfyUI connection (Settings > Images & Videos > Edit Workflow) and **Image Edit** switched on. Chats with a big model can still ask for images: the agent's `images` skill tells it to send you to the Image model when ComfyUI runs out of VRAM, instead of drawing the picture with code.

## Open Terminal

An Alpine container where the models and the Pi agent work: bash, git, python3 + uv, node, jq, ripgrep and more, plus an XFCE desktop and Chromium. The agents work in the home folder `/home/user`, which is also what the file browser in Open WebUI shows. The agent's rules are in `open-terminal/AGENTS.md` (read by Pi and, through a `~/AGENTS.md` link made at every start, by Open WebUI's models), the shell setup in `open-terminal/bash.bashrc.local`. Rebuild after editing them: `docker compose up -d --build open-terminal`.

`AGENTS.md` is sent with every message, so it holds only the short rules. The details are skills in `open-terminal/skills/<name>/SKILL.md`, linked into `~/.agents/skills` at every start: the model sees only each skill's name and description and loads the full text when a task needs it. Pi does this on its own. Open WebUI needs native function calling and the model's **Builtin Tools** capability with the **Skills** category on (Workspace > Models > edit). To add a skill, create a folder with a `SKILL.md` whose frontmatter has `name` (the folder name) and a `description` that says when to use it, and list it in `AGENTS.md`.

- **Limits** (enforced by Docker): 2 CPUs, 4 GB RAM without swap (including `/dev/shm` and the `/tmp` RAM disk), 1024 processes + threads, 100 GB disk, no core dumps, rotated logs. Check with `docker stats open-terminal`.
- **Root**: the agent may only run `sudo apk add --no-cache <package>...` (rule in `open-terminal/sudoers`), from the Alpine repositories. Anything else as root: `docker exec -u root open-terminal <command>`. Installed packages are lost when the container is recreated; add the ones you keep to the Dockerfile.
- **Network**: `open-terminal` shares only the `terminal` network with Open WebUI. It has internet, but cannot reach Ollama or ComfyUI. It still uses Open WebUI as the user who is chatting (that is how Open Terminal works), so chat with it from a non-admin account if the agent must not be able to manage models.
- **Pi** needs a model. To use the local models, create an Open WebUI API key for a non-admin user (Settings > Account, after an admin enables API keys) and write `/home/user/.pi/agent/models.json`:
  ```json
  { "providers": { "openwebui": {
      "baseUrl": "http://open-webui:8080/api", "api": "openai-completions", "apiKey": "sk-...",
      "models": [{ "id": "gpt-oss:20b" }] } } }
  ```

### Open Terminal disk

`/home/user` lives on its own 100 GB filesystem at `/srv/open-terminal`, so the agent cannot fill the host disk. Create it once as root (Alpine; the image file is sparse and grows as it fills):

```sh
apk add e2fsprogs
truncate -s 100G /var/lib/open-terminal.img
mkfs.ext4 -F -m 0 /var/lib/open-terminal.img
mkdir -p /srv/open-terminal
echo '/var/lib/open-terminal.img /srv/open-terminal ext4 loop,nodev,nosuid 0 0' >> /etc/fstab
mount /srv/open-terminal
mkdir /srv/open-terminal/home
chown 1000:1000 /srv/open-terminal/home
```

Create the `home` folder only after mounting: if the disk is ever not mounted, the container refuses to start instead of writing to the host disk. A 100 GB partition or LVM volume mounted at `/srv/open-terminal` works too.

`PermissionError: ... '/home/user/...'` at start means the folder is not owned by uid 1000: `chown 1000:1000 /srv/open-terminal/home`.

## Data and updates

- Data: volumes `ollama` (models) and `open-webui` (users, chats, settings), `/srv/open-terminal`, and `./comfyui/`.
- Update: `docker compose pull && docker compose build --no-cache open-terminal && docker compose up -d` (the build also updates Pi and Open Terminal).
- `docker compose down -v` deletes the volumes, including all models, accounts and chats.
