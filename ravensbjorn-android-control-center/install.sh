#!/bin/sh
set -eu

APP_NAME="ravensbjorn-android-control-center"
SOURCE_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/$APP_NAME"
BIN_DIR="$HOME/.local/bin"

command -v python3 >/dev/null 2>&1 || {
    echo "Python 3 is required."
    exit 1
}

python3 -c "import curses" || {
    echo "Python curses support is required."
    exit 1
}

mkdir -p "$INSTALL_DIR" "$BIN_DIR"
cp "$SOURCE_DIR/ravensbjorn-auto.py" "$INSTALL_DIR/"

printf "%s\n" "#!/bin/sh" "exec python3 "$INSTALL_DIR/ravensbjorn-auto.py" "\$@"" > "$BIN_DIR/$APP_NAME"
chmod +x "$BIN_DIR/$APP_NAME"

echo "Installation complete."
echo "Run: $APP_NAME"
echo "If not found, add $BIN_DIR to your PATH."
