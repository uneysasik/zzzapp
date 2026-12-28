# Zzzapp 1.3

## New features
- Added a Keyboard tab to the QR-connected phone interface, alongside Timer and Touchpad.
- Use the phone's native on-screen keyboard to send text to the active Windows window.
- Supports Unicode text, including Turkish characters and other non-ASCII input.
- Added dedicated Enter, Tab, Escape, Backspace and Delete keys.
- Added navigation controls: arrow keys, Home, End, Page Up and Page Down.
- Added Ctrl, Alt, Shift and Windows modifier toggles for shortcuts.
- Retained the existing phone touchpad, click/drag/scroll controls and timer functions.

## Network and privacy note
The phone interface can now both control the mouse and send keyboard input to the active Windows window. It uses the app's tokenized local HTTP connection, which is not encrypted. Use only a trusted private network, scan the QR code only with a trusted phone, and do not share the QR URL.

## Build and verification
The Windows installer is built on Windows with Python 3.10+ and Inno Setup 6 by running `build_windows.bat`. GitHub Actions checks Python compilation and the embedded phone-page JavaScript syntax. The v1.3 Windows package has been built and the phone keyboard behavior has been tested successfully. Zzzapp 1.3 is now published through the UNYS Software Hub. The public update manifest points to the Hub's tracked download endpoint.
