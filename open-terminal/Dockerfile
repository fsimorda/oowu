FROM alpine:3.25

RUN apk add --no-cache \
        7zip \
        bash \
        ca-certificates \
        curl \
        fd \
        file \
        git \
        gzip \
        helix \
        jq \
        nodejs \
        npm \
        openssh \
        openssl \
        py3-markdown \
        python3 \
        ripgrep \
        rsync \
        ruff \
        screen \
        shellcheck \
        sqlite \
        starship \
        sudo \
        tar \
        tigervnc \
        tini \
        uv \
        vim \
        wget \
        zip

# Open Terminal's Desktop tab: XFCE session, the tools it checks for at startup, and Chromium
# (Chromium is also what Open Terminal's Browser tab drives)
RUN apk add --no-cache \
        chromium \
        dbus \
        scrot \
        xauth \
        xclip \
        xdotool \
        xfce4 \
        xfce4-terminal

# Docker's default seccomp profile blocks Chromium's sandbox. Open Terminal passes --no-sandbox itself
# when OPEN_TERMINAL_BROWSER_NO_SANDBOX is set; this makes plain `chromium` (desktop, shell) honour it too.
RUN printf '%s\n' \
        'case "$(printf %s "$OPEN_TERMINAL_BROWSER_NO_SANDBOX" | tr A-Z a-z)" in' \
        '  true|1|yes) CHROMIUM_FLAGS="$CHROMIUM_FLAGS --no-sandbox" ;;' \
        'esac' > /etc/chromium/no-sandbox.conf

# Installed globally (not under /home/user) so the home volume doesn't hide it
RUN npm install -g --ignore-scripts @earendil-works/pi-coding-agent && \
    npm cache clean --force

COPY bash.bashrc.local /etc/bash.bashrc.local
# Pi walks up from its cwd (/home/user) to /, so /AGENTS.md is always loaded,
# even though /home/user is bind-mounted over the image. Open WebUI reads ~/AGENTS.md,
# which agent-setup (OPEN_TERMINAL_SETUP_SCRIPT) links to this file on every start.
COPY AGENTS.md /AGENTS.md
# Skills are listed by name and description only and loaded when a task needs them, by Pi and
# by Open WebUI (through Open Terminal), from ~/.agents/skills, which agent-setup links here.
COPY skills /opt/agent-skills
COPY agent-setup.sh /usr/local/bin/agent-setup
# COPY keeps the checkout's file mode; the agent must not be able to edit its own rules.
# Alpine's bash reads /etc/bash/bashrc (not /etc/bash.bashrc), so source the local file from there.
# /etc/profile resets PATH, so login shells get the venv back via profile.d.
RUN chmod 0644 /AGENTS.md /etc/bash.bashrc.local && \
    chmod -R u=rwX,go=rX /opt/agent-skills && \
    chmod 0755 /usr/local/bin/agent-setup && \
    echo '[ -r /etc/bash.bashrc.local ] && . /etc/bash.bashrc.local' >> /etc/bash/bashrc && \
    echo 'export PATH="/opt/venv/bin:$PATH"' > /etc/profile.d/venv.sh

# open-terminal looks for the Debian name of the VNC server
RUN ln -s /usr/bin/Xvnc /usr/local/bin/Xtigervnc

RUN uv venv --python /usr/bin/python3 /opt/venv && \
    uv pip install --no-cache --python /opt/venv/bin/python 'open-terminal' && \
    rm -f /opt/venv/.lock

RUN adduser -D -u 1000 -s /bin/bash user

# root only for package installs, see sudoers
COPY sudoers /etc/sudoers.d/apk
RUN chmod 0440 /etc/sudoers.d/apk && \
    visudo -c

USER user
WORKDIR /home/user

ENV PATH="/opt/venv/bin:$PATH" \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    TERM=xterm-256color \
    SHELL=/bin/bash \
    OPEN_TERMINAL_BROWSER_NO_SANDBOX=true \
    OPEN_TERMINAL_SETUP_SCRIPT=/usr/local/bin/agent-setup

EXPOSE 8000

ENTRYPOINT ["tini", "--"]
# The server's working directory is what Open Terminal treats as home (file browser root)
CMD ["open-terminal", "run", "--host", "0.0.0.0", "--port", "8000", "--cwd", "/home/user"]
