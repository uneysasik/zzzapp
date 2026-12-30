# Zzzapp 1.4.0 — Preview

## Added
- Multiple independent desktop Alarm / Reminder countdowns with optional titles. Each reminder has its own running, paused, ready, or ringing state; several can run simultaneously.
- The HH / MM / SS rotary drums act as the live countdown for the selected reminder, alongside a selectable reminder list. Use the “New reminder” row to add another timer while existing reminders continue running; pause/resume, snooze for 5 minutes, reset, and delete.
- Phone Alarm tab can select an existing reminder or choose “New reminder” to create another timer from the phone.
- Mobile Alarm setup now uses the same rotary HH / MM / SS drums as the main timer; both timer and alarm drums provide a short audible tick on each user-driven value step after the first touch unlocks audio.
- Alarm state persistence so a running countdown or ringing alarm can be restored when Zzzapp starts again.
- Phone alarm controls for starting, pausing, resuming, snoozing, and stopping the desktop alarm.
- Compact 15 / 30 / 45 / 60 minute quick presets on the main desktop timer page; while running, presets become +5 / +15 / +30 minute extensions.
- Responsive phone layout with safe-area and dynamic viewport handling.
- PWA manifest, 192 / 512 icons, service worker shell cache, and iOS home-screen metadata.
- DDC/CI physical-monitor power control using MCCS VCP 0xD6, with a check against advertised values before sending power-off.
- A desktop toolbar screen toggle with a red screen-off action and green wake action; the state follows successful DDC/CI commands and resets after physical input wakes the monitor.
- A desktop toolbar screen toggle with a red screen-off action and green wake action; the state follows successful DDC/CI commands and resets after physical input wakes the monitor.

## Important limitations
- The built-in LAN phone server is still HTTP. Android's full PWA installation and service-worker features require HTTPS (except localhost); iPhone Safari can add the page to the Home Screen, but service workers still require HTTPS. The LAN control endpoint remains unencrypted and must only be used on trusted private networks.
- A monitor that does not advertise a safe DDC/CI DPMS-off value will not be force-powered-off. The app deliberately avoids the hard power-off value 0x05.
- Alarm playback requires Windows and Zzzapp to remain running and awake. Windows sleep, shutdown, or a suspended user session can delay or prevent alarm playback.
- This is a preview branch. It has not yet been validated on the user's Windows hardware and is not the public Hub release.

## Validation
- Python syntax and embedded phone-page / service-worker JavaScript checks run in GitHub Actions.
- Windows installer build and real-device checks are still required before release.
