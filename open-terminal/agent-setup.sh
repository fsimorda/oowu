#!/bin/sh
# Run by Open Terminal as `user` at every start (OPEN_TERMINAL_SETUP_SCRIPT).
# Links the agent rules and skills, which stay read-only in the image, into the home folder:
# Open WebUI reads ~/AGENTS.md, and Pi and Open WebUI list the skills in ~/.agents/skills.
set -e

SKILLS=/opt/agent-skills
LINKS="$HOME/.agents/skills"

ln -sfn /AGENTS.md "$HOME/AGENTS.md"
mkdir -p "$LINKS"

# drop links to skills that are no longer in the image
for link in "$LINKS"/*; do
    if [ -L "$link" ] && [ ! -e "$link" ]; then
        case "$(readlink "$link")" in
            "$SKILLS"/*) rm -f "$link" ;;
        esac
    fi
done

for skill in "$SKILLS"/*; do
    if [ -d "$skill" ]; then
        ln -sfn "$skill" "$LINKS/${skill##*/}"
    fi
done
