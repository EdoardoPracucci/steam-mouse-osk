# steam-mouse-osk

Makes Steam's on-screen keyboard open when you click a text field **with the
mouse** in Gaming Mode.

Out of the box, Steam's Gaming Mode shows the virtual keyboard only when a text
field is activated by a controller or a touch screen. Mouse clicks are ignored
on purpose, because Steam assumes a mouse comes with a physical keyboard. If
you sit on the couch with just a mouse, you cannot type anything, not even the
Family View PIN.

This is a small user-level workaround. It needs no root, installs no packages
and does not modify Steam's files or the OS image.

## How it works

Steam's interface is a web page running in an embedded Chromium (CEF). In its
code, the text field's click handler skips the keyboard when
`event.pointerType === "mouse"`.

1. An empty file, `~/.local/share/Steam/.cef-enable-remote-debugging`, tells
   Steam to open its CEF debugger on `127.0.0.1:8080`.
2. `steam_mouse_osk.py` polls that debugger and evaluates `inject.js` in every
   Steam UI window (not in store or community web pages).
3. `inject.js` listens for real mouse clicks on text fields and replays each
   one as a non-bubbling click flagged as `touch`. Steam's own handler then
   shows the keyboard.

A systemd user service starts the script with the Gaming Mode session and
stops it when you return to Desktop Mode.

## Requirements

- Steam installed natively in `~/.local/share/Steam` (not the Flatpak)
- A Gaming Mode session run by `gamescope-session-plus` (Bazzite's deck images)
- `/usr/bin/python3` (standard library only)

Tested on Bazzite `bazzite-deck-nvidia` 45 (KDE), December 2026. Other
SteamOS-like systems may use a different session unit name; adjust
`steam-mouse-osk.service` if so.

## Install

```bash
git clone https://github.com/EdoardoPracucci/steam-mouse-osk.git
```

```bash
bash steam-mouse-osk/install.sh
```

Then restart Steam (or reboot) and enter Gaming Mode.

## Uninstall

```bash
~/.local/share/steam-mouse-osk/uninstall.sh
```

Then restart Steam to close the debugging port.

## What gets installed

| Path | Purpose |
| --- | --- |
| `~/.local/share/steam-mouse-osk/` | The script, the injected snippet, the uninstaller |
| `~/.config/systemd/user/steam-mouse-osk.service` | User service bound to the Gaming Mode session |
| `~/.local/share/Steam/.cef-enable-remote-debugging` | Empty flag file read by Steam at start |

## Caveats

- **It can break with any Steam update.** It relies on how Steam's UI handles
  clicks today. If Valve changes that, the keyboard simply stops opening on
  mouse clicks; nothing else is affected.
- **The debugging port.** Steam binds it to `127.0.0.1` only, so it is not
  reachable from the network. While it is open, any program running as your
  user can control Steam's interface. Decky Loader relies on the same port.
- The flag file also enables the port in Desktop Mode, although the service
  itself runs only in Gaming Mode.
- Not affiliated with or endorsed by Valve or Bazzite.

## Troubleshooting

```bash
journalctl --user -u steam-mouse-osk.service
```

In Gaming Mode you should see one `hooked window ...` line per Steam window.
No lines at all usually means Steam was not restarted after installing.
