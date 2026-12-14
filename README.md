# Local LLM - ollama + open web ui in docker/podman for nvidia GPU

Everything runs locally in containers on one NVIDIA GPU:

| Service | Image | Host port | What it does |
| --- | --- | --- | --- |
| `ollama` | `ollama/ollama` | `127.0.0.1:11434` | runs the LLMs on the GPU |
| `ollama-pull` | `ollama/ollama` | - | one-shot job, pulls the models listed in `docker-compose.yaml` |
| `comfyui` | `yanwk/comfyui-boot:cu128-slim` | `127.0.0.1:8188` | image generation and editing |
| `comfyui-pull` | `curlimages/curl` | - | one-shot job, downloads the FLUX.2 klein 4B files into `./comfyui/models` |
| `open-webui` | `ghcr.io/open-webui/open-webui:main` | `127.0.0.1:3003` | the web UI (talks to the others over the compose network) |
| `open-terminal` | built from `./open-terminal` | `127.0.0.1:8282` | sandboxed shell/desktop/browser for models and the Pi agent, see [Open Terminal](#open-terminal) |

All ports are bound to `127.0.0.1` on purpose, see [Ports and reverse proxy](#ports-and-reverse-proxy).

## How to run?

Requirements: Docker (or Podman) with compose, an NVIDIA GPU with the driver installed on the host, and enough disk space for the models. The first start needs internet to download them.

basic setup would be:

```
git clone https://github.com/fsimorda/oowu.git
cd oowu
cp .env.example .env        # then set OPEN_TERMINAL_API_KEY, e.g. openssl rand -hex 24
docker compose up -d --build
```

(`docker-compose up -d --build` works the same with the older standalone binary.)

- The first start takes a while: `ollama-pull` and `comfyui-pull` download several models. Watch it with `docker compose logs -f ollama-pull comfyui-pull`. The pull jobs run again on each `docker compose up` and only check that everything is there.
- Open WebUI is at `http://127.0.0.1:3003` (or your own URL, see below). The first account you create becomes the admin.
- Then connect ComfyUI and Open Terminal in the admin settings, see below.

## Configuration

### URL
Change the URL in the environment section of `open-webui`: `WEBUI_URL` and `CORS_ALLOW_ORIGIN` (both `https://ai.example.cz` now). `WEBUI_SESSION_COOKIE_SECURE` is `"true"`, so the session cookie is only sent over HTTPS (the reverse proxy). For a quick test over plain http set it to `"false"`.

### Ports and reverse proxy
If needed you can change ports or bind addresses, or download different models. I prefer to have things locally with a secure reverse proxy. To change a port edit the left side of the mapping (`"127.0.0.1:3003:8080"`).

- Only Open WebUI should be reachable from outside, through the reverse proxy. The other services are used by Open WebUI over the compose network (`ollama:11434`, `comfyui:8188`, `open-terminal:8000`), so their published ports are only for debugging and can be removed.
- Do not bind Ollama, ComfyUI or Open Terminal to a public address. Ollama and ComfyUI have no authentication, Open Terminal only an API key. To reach ComfyUI from another machine use an SSH tunnel, e.g. `ssh -L 8188:127.0.0.1:8188 yourserver`.
- Example reverse proxy (Caddy, handles websockets and certificates):

```
ai.example.cz {
    reverse_proxy 127.0.0.1:3003
}
```

### Models
The list lives in the `ollama-pull` service: `gpt-oss:20b`, `devstral-small-2:24b`, `gemma4:12b`, `gemma4:26b-a4b-it-qat`, `embeddinggemma:300m`. Edit the `for m in ...` line to change it, or pull by hand:

```
docker exec ollama ollama pull <model>
docker exec ollama ollama list
docker exec ollama ollama rm <model>
```

`embeddinggemma:300m` is also used by Open WebUI for RAG embeddings (`RAG_EMBEDDING_MODEL`), so change both together. `OLLAMA_NO_CLOUD=1` keeps Ollama local only (no ollama.com cloud models).

### VRAM and context
My setup has 16GB VRAM so there is the context limit. The Ollama settings are tuned for that:

| Setting | Value | Why |
| --- | --- | --- |
| `OLLAMA_CONTEXT_LENGTH` | `32768` | default context for every model; the main knob, lower it if a model does not fit |
| `OLLAMA_FLASH_ATTENTION` | `1` | needed for the quantised KV cache |
| `OLLAMA_KV_CACHE_TYPE` | `q8_0` | roughly halves the memory the context needs compared to f16 |
| `OLLAMA_MAX_LOADED_MODELS` | `1` | only one model in VRAM at a time |
| `OLLAMA_KEEP_ALIVE` | `10m` | unloads an idle model so ComfyUI gets the VRAM back |

Ollama and ComfyUI share the same GPU, so do not run a big model and an image generation at the same time. If ComfyUI runs out of memory, unload the model first: `docker exec ollama ollama stop <model>`. `docker exec ollama ollama ps` shows what is loaded and whether it runs fully on the GPU or partly on the CPU (then lower the context or take a smaller model). With a bigger GPU raise the context.

### NVIDIA drivers
Also location of drivers could differ by distribution, I use Alpine Linux on my server. It needed to compile nvidia driver from source because of musl.

The compose file does not use the NVIDIA container toolkit. Instead it passes the device nodes and mounts the driver files from the host (the `x-gpu-devices` block and the volumes of `ollama` and `comfyui`):

- devices: `/dev/nvidiactl`, `/dev/nvidia0`, `/dev/nvidia-uvm`, `/dev/nvidia-uvm-tools`
- `/opt/nvidia/lib` mounted at `/usr/local/nvidia/lib64` (read-only) and used through `LD_LIBRARY_PATH`
- `/opt/nvidia/bin/nvidia-smi`

Change these paths to match your distribution. If Docker complains that a `/dev/nvidia*` path does not exist, the driver module is not loaded or the node has not been created yet. Check the GPU from inside the containers:

```
docker exec ollama nvidia-smi
docker exec comfyui nvidia-smi
```

### ComfyUI
Data lives in `./comfyui/` next to the compose file: `storage` (the container's `/root`), `models`, `input`, `output`, `workflows`. `comfyui-pull` downloads FLUX.2 [klein] 4B (diffusion model, text encoder and VAE) into `models`; put other models in the matching subfolders there.

To use it from Open WebUI: Admin > Settings > Images & Videos > add a ComfyUI connection with URL `http://comfyui:8188`. Image generation and editing are already switched on in the compose file.

### Privacy
Community sharing, telemetry and analytics are switched off for Open WebUI, embeddings are computed locally by Ollama, and Ollama cloud models are disabled. The first start needs internet to download the models (Ollama registry, Hugging Face).

## Open Terminal

Open Terminal gives the models in Open WebUI (and the Pi coding agent) a computer of their own: a shell, a file browser, a desktop and a browser, reached through an API. It is built from `open-terminal/Dockerfile` on Alpine Linux 3.25.

### Setup
1. Choose an API key. Any string works, a long random one is best: `openssl rand -hex 24`. Put it in `.env` as `OPEN_TERMINAL_API_KEY=...` (`.gitignore` keeps `.env` out of git). The compose file refuses to start without it.
2. `docker compose up -d --build open-terminal`
3. Check that Open WebUI can reach it: `docker exec open-webui curl -s http://open-terminal:8000/health` should print `{"status":"ok"}`.
4. In Open WebUI (as admin): Settings > Integrations > Machines > Open Terminal > `+`. URL `http://open-terminal:8000`, Auth `Bearer`, API Key the value from `.env`. Save.
5. In a chat click the cloud icon and select the machine. The model needs native function calling (Workspace > Models > Advanced Params > Function Calling: Default or Native, not Legacy).

The URL must be `open-terminal:8000` and not `localhost`, because Open WebUI runs in its own container.

### What is inside
- Alpine Linux 3.25 (musl, BusyBox), the user `user` (uid 1000, no root by default), working directory `/workspace`.
- Tools: bash, curl, wget, git, ripgrep, fd, rsync, tar, gzip, zip, 7zip, sqlite, openssl, openssh, screen, vim, helix, starship, python3 + uv, nodejs + npm.
- Desktop and browser: Xvnc (TigerVNC), XFCE and Chromium, used by the Desktop and Browser tabs of Open Terminal.
- Agent: [Pi](https://pi.dev) (`pi`, run by Open Terminal as `pi --mode rpc`). It needs a model: run `docker exec -it open-terminal pi` and use `/login`, or configure a provider (docs are in `/usr/local/lib/node_modules/@earendil-works/pi-coding-agent/docs/`). Pi settings are kept in `/home/user/.pi`.
- `open-terminal/AGENTS.md` is copied to `/AGENTS.md` and holds the rules for the agent: everything in `/workspace`, at most 2 CPU / 4 GB, ask before permanent or destructive actions, never publish private data or secrets. Edit it and rebuild to change the rules. `open-terminal/bash.bashrc.local` is the shell setup (history, prompt, editor).

### Limits and safety
- Docker limits the container to 2 CPUs and 4 GB RAM without swap (`cpus`, `mem_limit`, `memswap_limit`), plus 1 GB `/dev/shm` for the browser.
- It is not privileged, has no Docker socket, and its port is bound to `127.0.0.1`. Chromium runs with its own sandbox off (`OPEN_TERMINAL_BROWSER_NO_SANDBOX=true`, needed in Docker); the container is the isolation.
- `user` may run `sudo apk` and nothing else, to install system packages. That is root inside the container for practical purposes, so the rules in `AGENTS.md` ask the agent to check with you first. You can install by hand too: `docker exec -u root open-terminal apk add --no-cache <package>`.
- Installed packages and everything outside `/home/user` and `/workspace` are lost when the container is recreated. Add packages you want to keep to the Dockerfile.
- `/home/user` and `/workspace` are named volumes, so they survive rebuilds.

## Data, updating and cleaning

Where the data is:

| What | Where |
| --- | --- |
| Ollama models | volume `ollama` |
| Open WebUI users, chats, settings | volume `open-webui` |
| Open Terminal home and workspace | volumes `open-terminal-home`, `open-terminal-workspace` |
| ComfyUI install, models, outputs, workflows | `./comfyui/` |

Compose prefixes volume names with the project name (the folder name by default), see `docker volume ls`. A simple backup of one volume:

```
docker run --rm -v <project>_open-webui:/data -v "$PWD":/backup alpine tar czf /backup/open-webui.tgz -C /data .
```

Update:

```
docker compose pull
docker compose build --pull --no-cache open-terminal    # also fetches the latest Pi
docker compose up -d
```

`ollama`, `open-webui` (`:main`) and the others follow upstream tags, so an update can change behaviour; pin the tags in the compose file if you want it reproducible.

`docker compose down` stops everything and keeps the data. `docker compose down -v` also deletes the named volumes: Ollama models, Open WebUI accounts and chats, Open Terminal home and workspace. The `./comfyui/` folders stay.

## Troubleshooting

| Problem | Check |
| --- | --- |
| No models in Open WebUI | `docker compose logs ollama-pull`; `OLLAMA_BASE_URL` is `http://ollama:11434` |
| Model is slow | `docker exec ollama ollama ps`, if it shows CPU lower the context or use a smaller model |
| GPU not visible in a container | `docker exec ollama nvidia-smi`, `/dev/nvidia*` nodes and the `/opt/nvidia` paths |
| ComfyUI out of memory | a model is still loaded: `docker exec ollama ollama stop <model>` |
| Login does not stick | `WEBUI_SESSION_COOKIE_SECURE` is `"true"`, use HTTPS or set it to `"false"` for a test |
| `docker compose up` stops at `OPEN_TERMINAL_API_KEY` | create `.env` from `.env.example` |
| Open Terminal "connection failed" | run the health check from step 3, use `http://open-terminal:8000`, and the same key as in `.env` |
| Processes in Open Terminal get killed | the 4 GB limit was hit, see `docker stats open-terminal` |
