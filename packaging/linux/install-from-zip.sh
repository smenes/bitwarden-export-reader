#!/bin/sh
# Install Bitwarden Export Reader for the current Linux user, from the folder
# extracted from the Linux .zip. No Internet and no root needed.
# (Shipped in the .zip as "install.sh".)
#
#   sh install.sh               install or update
#   sh install.sh --uninstall   remove everything it installed
#
# The program in this folder is standalone: it contains its own Python and
# libraries, so it does not depend on the Python version of the computer.

set -eu

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA/bwreader"
PROGRAM="$APP_DIR/BitwardenExportReader"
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

if [ ! -f "$HERE/BitwardenExportReader" ]; then
    echo "BitwardenExportReader was not found next to this script." >&2
    echo "Extract the whole .zip first, then run install.sh from the extracted folder." >&2
    exit 1
fi

echo "Installing the program in $APP_DIR"
rm -rf -- "$APP_DIR"  # also replaces an install made from the source code
mkdir -p -- "$APP_DIR" "$(dirname -- "$DESKTOP_FILE")" "$(dirname -- "$ICON_FILE")"
cp -- "$HERE/BitwardenExportReader" "$PROGRAM"
chmod 755 -- "$PROGRAM"

echo "Adding the launcher to the applications menu"
cp -- "$HERE/bwreader.svg" "$ICON_FILE"
sed "s|@EXEC@|\"$PROGRAM\"|" "$HERE/bwreader.desktop" > "$DESKTOP_FILE"
refresh_menu

echo "Done. Look for \"Bitwarden Export Reader\" in your applications."
