# Zzzapp 1.4.1 — Screen-off maintenance update

## Fixed
- DDC/CI screen-off no longer depends exclusively on the monitor's advertised list of power-mode values.
- Prefer DPMS modes advertised by the monitor; when the capability string omits all standard DPMS modes, probe safe standard modes in order: 0x02 (Standby), 0x03 (Suspend), and 0x04 (Off).
- Never send 0x05, the non-standard hard power-button equivalent.
- Send 0x01 to request the monitor to return to the On state.
- The mobile Timer screen now shows whether the PC accepted the screen-off or wake command instead of only flashing the button.

## Important notes
- DDC/CI behavior depends on the monitor, GPU, cable, KVM/dock, and firmware. A successful Windows API call means the command was accepted by the DDC/CI interface; it does not guarantee every display physically entered the requested state.
- The mobile message reports the result from the Windows PC. It does not turn the phone display off.
- Phone control continues to use unencrypted local HTTP and should only be used on a trusted private network.
- This maintenance update must be built and tested on Windows hardware before publication.
