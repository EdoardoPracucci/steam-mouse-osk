#!/usr/bin/bash
# Installs steam-mouse-osk for the current user. No sudo, no packages:
# everything goes into $HOME and is removed again by uninstall.sh.
set -eu

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$HOME/.local/share/steam-mouse-osk"
UNIT_DIR="$HOME/.config/systemd/user"
STEAM_DIR="$HOME/.local/share/Steam"

if [ ! -x /usr/bin/python3 ]; then
  echo "Error: /usr/bin/python3 not found." >&2
  exit 1
fi
if [ ! -d "$STEAM_DIR" ]; then
  echo "Error: $STEAM_DIR not found (Flatpak Steam is not supported)." >&2
  exit 1
fi
if ! systemctl --user cat 'gamescope-session-plus@.service' >/dev/null 2>&1; then
  echo "Warning: gamescope-session-plus@.service not found." >&2
  echo "The service is tied to that session and will not start without it." >&2
fi

mkdir -p "$DEST" "$UNIT_DIR"
install -m 644 "$SRC/inject.js" "$DEST/inject.js"
install -m 755 "$SRC/steam_mouse_osk.py" "$DEST/steam_mouse_osk.py"
install -m 755 "$SRC/uninstall.sh" "$DEST/uninstall.sh"
install -m 644 "$SRC/steam-mouse-osk.service" "$UNIT_DIR/steam-mouse-osk.service"

# Tells Steam to open its CEF debugger on 127.0.0.1:8080 at next start.
touch "$STEAM_DIR/.cef-enable-remote-debugging"

systemctl --user daemon-reload
systemctl --user enable steam-mouse-osk.service

echo "Installed. Restart Steam (or reboot), then enter Gaming Mode."
echo "To remove: $DEST/uninstall.sh"
