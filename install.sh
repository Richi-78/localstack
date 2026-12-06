#!/usr/bin/env bash
# LocalStack installer -- puts the app in your user session so it shows up in
# the desktop launcher, without touching the system (no root needed).
#
#   ./install.sh              install (or update) for the current user
#   ./install.sh --uninstall  remove everything this script installed
#
# What it does:
#   * copies the app to ~/.local/share/localstack/app
#   * generates the icon into ~/.local/share/icons/hicolor/
#   * writes ~/.local/share/applications/localstack.desktop
#
# Your projects and settings (~/.local/share/localstack/projects.json,
# settings.json) are never touched.

set -euo pipefail

APP_DIR="$HOME/.local/share/localstack/app"
DATA_DIR="$HOME/.local/share/localstack"
DESKTOP_DIR="$HOME/.local/share/applications"
DESKTOP_FILE="$DESKTOP_DIR/localstack.desktop"
ICON_DIR="$HOME/.local/share/icons/hicolor"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

uninstall() {
    echo "Removing LocalStack from your user session..."
    rm -rf "$APP_DIR"
    rm -f "$DESKTOP_FILE"
    for size in 48 64 128 256 512; do
        rm -f "$ICON_DIR/${size}x${size}/apps/localstack.png"
    done
    command -v update-desktop-database >/dev/null 2>&1 \
        && update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
    echo "Done. Your projects and settings in $DATA_DIR were kept."
    echo "(Delete $DATA_DIR manually if you want those gone too.)"
}

case "${1:-}" in
    --uninstall|-u) uninstall; exit 0 ;;
    --help|-h)
        sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'
        exit 0
        ;;
    "") ;;
    *) echo "Unknown option: $1 (try --help)" >&2; exit 1 ;;
esac

# --- sanity checks ---------------------------------------------------------

if [ "$(id -u)" -eq 0 ]; then
    echo "Error: do not run the installer as root." >&2
    echo "LocalStack is a per-user install; run it as your normal user." >&2
    exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 not found." >&2
    exit 1
fi

if ! python3 -c "import tkinter" 2>/dev/null; then
    echo "Warning: tkinter not found -- the app will not start." >&2
    echo "Install it (e.g. sudo pacman -S tk / sudo dnf install python3-tkinter)." >&2
fi

# --- install files ---------------------------------------------------------

echo "Installing app to $APP_DIR ..."
mkdir -p "$APP_DIR"
# tar keeps the copy portable and skips VCS/cache noise.
(
    cd "$SCRIPT_DIR"
    tar cf - --exclude='./.git' --exclude='__pycache__' \
        main.py localstack requirements.txt README.md src tools
) | tar xf - -C "$APP_DIR"
chmod +x "$APP_DIR/localstack"

# --- icon ------------------------------------------------------------------

echo "Generating icons..."
python3 "$SCRIPT_DIR/tools/make_icon.py" --out-dir "$ICON_DIR"

# --- desktop entry ---------------------------------------------------------

echo "Writing $DESKTOP_FILE ..."
mkdir -p "$DESKTOP_DIR"
cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=LocalStack
GenericName=Local Web Development
Comment=Manage local Apache + PHP + MariaDB development stacks
Exec=$APP_DIR/localstack
Icon=localstack
Terminal=false
Categories=Development;
Keywords=apache;php;mysql;mariadb;web;server;dev;
StartupNotify=true
EOF
chmod 0644 "$DESKTOP_FILE"

# --- refresh caches (best effort) ------------------------------------------

command -v update-desktop-database >/dev/null 2>&1 \
    && update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
command -v gtk-update-icon-cache >/dev/null 2>&1 \
    && gtk-update-icon-cache -f -t "$ICON_DIR" 2>/dev/null || true

echo
echo "LocalStack installed. Look for it in your application launcher."
echo "To remove it later:  $SCRIPT_DIR/install.sh --uninstall"
