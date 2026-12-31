# Zzzapp 1.4.3 — Alarm drum editing fix (test candidate)

## Fixed
- Ready reminders can now be edited in both the desktop app and the phone page. Selecting a reminder in the **Ready** state unlocks its HH / MM / SS drums and title field.
- Starting an edited desktop reminder reads the current form values. Starting one from the phone sends its own duration and title to the selected reminder instead of accidentally using the desktop form.
- Neither desktop timer ticks nor phone status polling overwrite an editable Ready form while a different reminder is running.
- Stopping or dismissing a reminder restores its saved duration in both interfaces, ready for adjustment and reuse.
- Running, paused and ringing reminders remain locked; their drums continue to display the live remaining time.
- The desktop window and page dimensions are unchanged.

## Test focus
- On desktop, select a Ready reminder, rotate each drum, change its title, and start it. Confirm the new duration is used.
- Keep one reminder running, select a different Ready reminder, and rotate its drums. Confirm the values stay where they are while the other reminder counts down.
- On the phone page, select a Ready reminder, adjust the drums and title, and start it. Confirm it uses the phone values, not the desktop form values.
- Confirm running and paused countdowns remain locked but keep updating; stop a reminder and confirm its saved duration returns and its drums become editable.
- Confirm the New reminder row still creates and starts a separate reminder.
