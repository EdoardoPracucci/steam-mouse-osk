#!/usr/bin/bash
# Removes steam-mouse-osk completely. Everything it installed lives in $HOME:
# no sudo needed and the operating system is never touched.
set -u

systemctl --user disable --now steam-mouse-osk.service 2>/dev/null
rm -f "$HOME/.config/systemd/user/steam-mouse-osk.service"
systemctl --user daemon-reload

rm -rf "$HOME/.local/share/steam-mouse-osk"

# Turns Steam's local CEF debugger off again (takes effect at next Steam start).
# Skip this line if you use Decky Loader or another tool that needs it.
rm -f "$HOME/.local/share/Steam/.cef-enable-remote-debugging"

echo "Removed. Restart Steam to close the local debugging port."
