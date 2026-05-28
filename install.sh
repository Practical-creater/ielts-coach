#!/usr/bin/env bash
# install.sh — IELTS Coach installer
#
# Steps:
#   1. Sanity-check toolchain (node ≥ 18, npm, python3 ≥ 3.10, pydantic)
#   2. Copy skills/ → ~/.claude/skills/  (with overwrite prompt per skill)
#   3. mkdir ~/.ielts/{writing,...} and write a default config.json
#   4. Copy dashboard/ → ~/.ielts/dashboard/ and npm install
#   5. Symlink bin/* → ~/.ielts/bin/ and offer to append PATH to ~/.zshrc
#   6. Print next-step instructions

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DEST="$HOME/.claude/skills"
IELTS_HOME="$HOME/.ielts"
DASHBOARD_DEST="$IELTS_HOME/dashboard"

BLUE='\033[0;34m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
say() { printf "${BLUE}→${NC} %s\n" "$*"; }
ok()  { printf "${GREEN}✓${NC} %s\n" "$*"; }
warn(){ printf "${YELLOW}!${NC} %s\n" "$*"; }
die() { printf "${RED}✗${NC} %s\n" "$*" >&2; exit 1; }

# ---------- 1. Toolchain ----------
say "Checking toolchain..."

command -v node >/dev/null || die "node not found. Install from https://nodejs.org/ (≥ 18)."
node_major="$(node --version | sed -E 's/^v([0-9]+).*/\1/')"
[ "$node_major" -ge 18 ] || die "node ≥ 18 required, found $(node --version)."
ok "node $(node --version)"

command -v npm >/dev/null || die "npm not found."
ok "npm $(npm --version)"

command -v python3 >/dev/null || die "python3 not found."
py_version="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
py_major="$(echo "$py_version" | cut -d. -f1)"
py_minor="$(echo "$py_version" | cut -d. -f2)"
if [ "$py_major" -lt 3 ] || { [ "$py_major" -eq 3 ] && [ "$py_minor" -lt 10 ]; }; then
    die "python ≥ 3.10 required, found $py_version."
fi
ok "python3 $py_version"

if ! python3 -c "import pydantic" 2>/dev/null; then
    warn "pydantic not installed — installing with: pip3 install --user pydantic"
    pip3 install --user pydantic || die "Failed to install pydantic. Install manually then re-run."
fi
ok "pydantic $(python3 -c 'import pydantic; print(pydantic.VERSION)')"

# ---------- 2. Copy skills ----------
say "Installing skills to $SKILLS_DEST..."
mkdir -p "$SKILLS_DEST"

for skill_src in "$REPO_ROOT"/skills/*/; do
    skill_name="$(basename "$skill_src")"
    dest="$SKILLS_DEST/$skill_name"
    if [ -e "$dest" ]; then
        printf "  Skill '$skill_name' already exists at $dest. Overwrite? [y/N] "
        read -r ans
        if [[ ! "$ans" =~ ^[Yy]$ ]]; then
            warn "  Skipped $skill_name"
            continue
        fi
        rm -rf "$dest"
    fi
    cp -r "$skill_src" "$dest"
    ok "  Installed $skill_name"
done

# ---------- 3. Data dirs + config ----------
say "Setting up $IELTS_HOME..."
mkdir -p "$IELTS_HOME"/{writing,reading,speaking,listening,vocab,synonyms,errors,plans/archive,snapshots/daily,backups,bin}

if [ ! -f "$IELTS_HOME/config.json" ]; then
    cat > "$IELTS_HOME/config.json" <<'JSON'
{
  "schema_version": 1,
  "target_band": 7.0,
  "exam_date": null,
  "current_levels": {"L": 6.0, "R": 6.0, "W": 6.0, "S": 6.0},
  "locale": "zh-CN"
}
JSON
    ok "  Wrote default config.json (you'll be asked to refine on first /ielts run)"
else
    warn "  $IELTS_HOME/config.json already exists — left untouched"
fi

# Make the controlled-vocab + lib accessible to scripts at runtime by also
# placing a copy of `lib/` and `references/` next to the skills. Each skill's
# scripts/*.py adds its sibling lib/ directory to sys.path.
for skill_dest in "$SKILLS_DEST"/ielts*; do
    [ -d "$skill_dest" ] || continue
    cp -r "$REPO_ROOT/lib" "$skill_dest/lib"
    cp -r "$REPO_ROOT/references" "$skill_dest/references"
done
ok "  Synced lib/ and references/ into each installed skill"

# ---------- 4. Dashboard ----------
say "Installing dashboard to $DASHBOARD_DEST..."
if [ -e "$DASHBOARD_DEST" ]; then
    printf "  Dashboard already installed. Reinstall (will not delete your data)? [y/N] "
    read -r ans
    if [[ "$ans" =~ ^[Yy]$ ]]; then
        rm -rf "$DASHBOARD_DEST"
        cp -r "$REPO_ROOT/dashboard" "$DASHBOARD_DEST"
    else
        warn "  Skipped dashboard copy"
    fi
else
    cp -r "$REPO_ROOT/dashboard" "$DASHBOARD_DEST"
fi

if [ -d "$DASHBOARD_DEST" ]; then
    say "  Running npm install (this can take ~30s, ~80MB)..."
    (cd "$DASHBOARD_DEST" && npm install --prefer-offline --no-audit --loglevel=error)
    ok "  Dashboard deps installed"
fi

# ---------- 5. bin/ symlinks + PATH ----------
say "Linking bin/ commands into $IELTS_HOME/bin..."
for cli in "$REPO_ROOT"/bin/*; do
    cli_name="$(basename "$cli")"
    target="$IELTS_HOME/bin/$cli_name"
    rm -f "$target"
    ln -s "$cli" "$target"
done
ok "  Linked: $(ls "$IELTS_HOME/bin" | tr '\n' ' ')"

if ! echo "$PATH" | tr ':' '\n' | grep -qx "$IELTS_HOME/bin"; then
    printf "  Add %s to your PATH in ~/.zshrc? [y/N] " "$IELTS_HOME/bin"
    read -r ans
    if [[ "$ans" =~ ^[Yy]$ ]]; then
        echo "" >> "$HOME/.zshrc"
        echo "# IELTS Coach" >> "$HOME/.zshrc"
        echo "export PATH=\"\$HOME/.ielts/bin:\$PATH\"" >> "$HOME/.zshrc"
        ok "  Appended to ~/.zshrc (open a new shell to pick it up)"
    else
        warn "  Skipped. Run \`export PATH=\"$IELTS_HOME/bin:\$PATH\"\` to use ielts-status etc."
    fi
fi

# ---------- 6. Wrap-up ----------
echo
ok "Install complete."
echo
echo "Next steps:"
echo "  1. Restart Claude Code so it picks up the new skills."
echo "  2. Run  /ielts             to walk through first-run setup."
echo "  3. Run  /ielts-dashboard   to launch the local dashboard at http://localhost:5173"
echo
echo "Data lives in $IELTS_HOME — uninstalling skills does NOT delete your data."
