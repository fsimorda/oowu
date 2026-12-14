FROM alpine:3.25

RUN apk add --no-cache \
        7zip \
        bash \
        ca-certificates \
        curl \
        fd \
        git \
        gzip \
        helix \
        nodejs \
        npm \
        openssh \
        openssl \
        python3 \
        ripgrep \
        rsync \
        screen \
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
# Alpine's bash reads /etc/bash/bashrc (not /etc/bash.bashrc), so source the local file from there.
# /etc/profile resets PATH, so login shells get the venv back via profile.d.
RUN echo '[ -r /etc/bash.bashrc.local ] && . /etc/bash.bashrc.local' >> /etc/bash/bashrc && \
    echo 'export PATH="/opt/venv/bin:$PATH"' > /etc/profile.d/venv.sh
# Pi walks up from its cwd (/workspace), so /AGENTS.md is always loaded,
# even though /home/user is bind-mounted over the image.
COPY AGENTS.md /AGENTS.md

# open-terminal looks for the Debian name of the VNC server
RUN ln -s /usr/bin/Xvnc /usr/local/bin/Xtigervnc

RUN uv venv --python /usr/bin/python3 /opt/venv && \
    uv pip install --no-cache --python /opt/venv/bin/python 'open-terminal'

RUN adduser -D -u 1000 -s /bin/bash user && \
    mkdir -p /workspace && chown user:user /workspace

# root only for package installs: sudo is allowed for apk and nothing else
RUN echo 'user ALL=(root) NOPASSWD: /sbin/apk' > /etc/sudoers.d/apk && \
    chmod 0440 /etc/sudoers.d/apk && \
    visudo -cf /etc/sudoers.d/apk

USER user
WORKDIR /home/user

ENV PATH="/opt/venv/bin:$PATH" \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    TERM=xterm-256color \
    SHELL=/bin/bash \
    OPEN_TERMINAL_BROWSER_NO_SANDBOX=true

EXPOSE 8000

ENTRYPOINT ["tini", "--"]
CMD ["open-terminal", "run", "--host", "0.0.0.0", "--port", "8000", "--cwd", "/workspace"]

