# Zzzapp 1.2

## New features
- Added a second compact desktop page with quick timer presets (15, 30, 45, 60 minutes).
- While a timer is running, the second page provides +5, +15 and +30 minute extensions.
- Added a phone touchpad in the QR-connected local interface.
- Added dedicated left-click and right-click buttons.
- Added a narrow right-side vertical scroll strip.
- Kept the original desktop timer page and its dimensions unchanged.

## Network and privacy note
The phone touchpad uses the same tokenized local-network connection as the existing phone controls. It can move and click the PC mouse, so only scan the QR code with a trusted phone and use it on a trusted private network. The local HTTP connection is not encrypted.

## Build
Run `build_windows.bat` on Windows with Python 3.10+ and Inno Setup 6. The installer version is set to 1.2.
