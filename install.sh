#!/bin/sh
# Usage: ./install.sh [skill ...]    (no arguments installs every skill)
set -eu

REPO="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
SKILLS_DIR="${SKILLS_DIR:-$HOME/.claude/skills}"

if [ "$#" -eq 0 ]; then
    set --
    for dir in "$REPO"/skills/*/; do
        set -- "$@" "$(basename "$dir")"
    done
fi

# Validate every name before copying anything.
for name in "$@"; do
    if [ ! -f "$REPO/skills/$name/SKILL.md" ]; then
        echo "Unknown skill: $name" >&2
        echo "Available: $(ls "$REPO/skills" | tr '\n' ' ')" >&2
        exit 1
    fi
done

mkdir -p "$SKILLS_DIR"
echo "Installing to: $SKILLS_DIR"

for name in "$@"; do
    mkdir -p "$SKILLS_DIR/$name"
    cp -Rf "$REPO/skills/$name/." "$SKILLS_DIR/$name/"
    if [ -d "$SKILLS_DIR/$name/tools" ]; then
        chmod +x "$SKILLS_DIR/$name/tools/"*
    fi
    echo "  $name"
done
