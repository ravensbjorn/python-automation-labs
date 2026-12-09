#!/bin/sh
set -eu
APP="ravensbjorn-android-control-center"
rm -rf "${XDG_DATA_HOME:-$HOME/.local/share}/$APP"
rm -f "$HOME/.local/bin/$APP"
echo "Ravensbjorn has been uninstalled."
