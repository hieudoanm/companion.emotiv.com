#!/usr/bin/env bash
# Install emotive.eeg from a local clone.
#
#   git clone https://github.com/hieudoanm/emotive.eeg
#   cd emotive.eeg && ./scripts/install-local.sh              # desktop app (default)
#   ./scripts/install-local.sh --dev                          # run from source
#   ./scripts/install-local.sh --landing                      # nothing to install — prints the site URL
#
# Requires uv (https://docs.astral.sh/uv/). The desktop mode installs the
# PySide6 app as a uv tool, exposing `emotive-eeg-desktop` on PATH
# (~/.local/bin by default).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
QT_DIR="$ROOT/packages/apps/desktop/qt"

log() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

usage() {
  cat <<'EOF'
Usage: install-local.sh [--desktop|--dev|--landing]

  --desktop   Install the Qt desktop app via `uv tool install` — exposes
              `emotive-eeg-desktop` on PATH (default)
  --dev       Sync dev dependencies and run the app from source
              (uv sync --group dev && uv run emotive-eeg-desktop)
  --landing   No install needed — the landing is a static site on GitHub
              Pages; prints the URL and exits
EOF
  exit "${1:-0}"
}

MODE=desktop
for arg in "$@"; do
  case "$arg" in
    --desktop) MODE=desktop ;;
    --dev)     MODE=dev ;;
    --landing) MODE=landing ;;
    -h|--help) usage 0 ;;
    *) die "unknown argument: $arg (try --help)" ;;
  esac
done

command -v uv >/dev/null 2>&1 ||
  die "uv not found. Install it: curl -LsSf https://astral.sh/uv/install.sh | sh"

case "$MODE" in
  desktop)
    log "Installing emotive-eeg-desktop via uv tool…"
    uv tool install --force "$QT_DIR"
    BIN="$(uv tool dir --bin 2>/dev/null || echo "$HOME/.local/bin")/emotive-eeg-desktop"
    log "Installed $BIN"
    case ":$PATH:" in
      *":$(dirname "$BIN"):"*) ;;
      *) log "note: $(dirname "$BIN") is not on your PATH" ;;
    esac
    ;;
  dev)
    log "Syncing dev dependencies…"
    (cd "$QT_DIR" && uv sync --group dev)
    log "Launching from source…"
    (cd "$QT_DIR" && exec uv run emotive-eeg-desktop)
    ;;
  landing)
    echo "The landing site is hosted on GitHub Pages:"
    echo "  https://hieudoanm.github.io/emotive.eeg/"
    echo "Build locally with: cd packages/landing && pnpm install && pnpm dev"
    ;;
esac
