#!/usr/bin/env bash
# uninstall.sh — remove IELTS skills from ~/.claude/skills/.
# User data in ~/.ielts/ is preserved by default; pass --purge-data to delete it.

set -euo pipefail

SKILLS_DEST="$HOME/.claude/skills"
IELTS_HOME="$HOME/.ielts"

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
ok()  { printf "${GREEN}✓${NC} %s\n" "$*"; }
warn(){ printf "${YELLOW}!${NC} %s\n" "$*"; }

PURGE=false
PURGE_DASH=false
for arg in "$@"; do
    case "$arg" in
        --purge-data) PURGE=true ;;
        --purge-dashboard) PURGE_DASH=true ;;
    esac
done

for skill in ielts ielts-writing ielts-reading ielts-speaking ielts-listening ielts-vocab ielts-diagnostic ielts-dashboard; do
    if [ -d "$SKILLS_DEST/$skill" ]; then
        rm -rf "$SKILLS_DEST/$skill"
        ok "Removed $SKILLS_DEST/$skill"
    fi
done

if [ "$PURGE_DASH" = true ] && [ -d "$IELTS_HOME/dashboard" ]; then
    rm -rf "$IELTS_HOME/dashboard"
    ok "Removed $IELTS_HOME/dashboard"
fi

if [ "$PURGE" = true ]; then
    warn "About to delete $IELTS_HOME (all your data)."
    printf "Type 'yes' to confirm: "
    read -r ans
    if [ "$ans" = "yes" ]; then
        rm -rf "$IELTS_HOME"
        ok "Removed $IELTS_HOME"
    else
        warn "Skipped data removal."
    fi
else
    warn "Your data at $IELTS_HOME is preserved. Pass --purge-data to delete it."
fi

ok "Uninstall complete. Restart Claude Code to drop the skills from its registry."
