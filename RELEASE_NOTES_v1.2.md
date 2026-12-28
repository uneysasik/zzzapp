# Zzzapp 1.2

## New features
- Kept the original desktop timer page compact and added a same-size second page.
- Idle state: 15 / 30 / 45 / 60 minute presets.
- Running state: +5 / +15 / +30 minute extensions.
- Added a phone touchpad in the QR-connected local interface.
- Touchpad tap = left click; double-tap = normal Windows double-click/open.
- Long-press then drag, or hold the left-click button while moving on the touch surface, supports selecting and dragging desktop items.
- Added a slim, clearly marked vertical scroll strip inside the right edge of the touchpad.
- Kept dedicated left-click and right-click controls.
- Added a server-side release watchdog for held mouse buttons if the phone connection drops.

## Network and privacy note
The phone touchpad uses the same tokenized local-network connection as the existing phone controls. It can move and click the PC mouse, so only scan the QR code with a trusted phone and use it on a trusted private network. The local HTTP connection is not encrypted.

## Build and verification
Run `build_windows.bat` on Windows with Python 3.10+ and Inno Setup 6.
GitHub Actions verifies Python compilation and the embedded phone-page JavaScript syntax. The Windows installer has been built and the 1.2 package is published through the UNYS Software Hub.
