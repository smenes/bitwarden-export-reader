#!/bin/sh
# Install Bitwarden Export Reader for the current Linux user (no root needed).
#
#   sh packaging/linux/install-linux.sh             install or update
#   sh packaging/linux/install-linux.sh --uninstall remove everything it installed
#
# What it does:
#   - creates a private Python environment in ~/.local/share/bwreader/venv,
#     with the exact, hash-checked versions from requirements.txt (the same as
#     the Windows build);
#   - installs the app into it;
#   - adds an icon and a launcher to the applications menu.
# Internet is needed only during installation (to download the libraries).
# The app itself never uses the network.

set -eu

REPO=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA/bwreader"
VENV="$APP_DIR/venv"
DESKTOP_FILE="$DATA/applications/bwreader.desktop"
ICON_THEME="$DATA/icons/hicolor"
ICON_FILE="$ICON_THEME/scalable/apps/bwreader.svg"

# GNOME (and other GTK desktops) only notice new or removed icons when the
# date of the theme folder itself changes, not that of its subfolders.
refresh_menu() {
    touch -c -- "$ICON_THEME" 2>/dev/null || true  # -c: never create it
    update-desktop-database "$DATA/applications" 2>/dev/null || true
}

if [ "${1:-}" = "--uninstall" ]; then
    rm -rf -- "$APP_DIR"
    rm -f -- "$DESKTOP_FILE" "$ICON_FILE"
    refresh_menu
    echo "Bitwarden Export Reader has been removed."
    exit 0
fi

PYTHON="${PYTHON:-python3}"
"$PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 11))' || {
    echo "Python 3.11 or newer is required." >&2
    exit 1
}

echo "Creating the Python environment in $VENV"
rm -rf -- "$VENV"
"$PYTHON" -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet --require-hashes -r "$REPO/requirements.txt"
"$VENV/bin/python" -m pip install --quiet --no-deps "$REPO"

echo "Adding the launcher to the applications menu"
mkdir -p -- "$(dirname -- "$DESKTOP_FILE")" "$(dirname -- "$ICON_FILE")"
cp -- "$REPO/src/bwreader/assets/icon.svg" "$ICON_FILE"
sed "s|@EXEC@|\"$VENV/bin/python\" -m bwreader|" "$REPO/packaging/linux/bwreader.desktop" > "$DESKTOP_FILE"
refresh_menu

echo "Done. Look for \"Bitwarden Export Reader\" in your applications."
