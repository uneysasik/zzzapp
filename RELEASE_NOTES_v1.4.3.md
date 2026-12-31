# Zzzapp 1.4.3 — Alarm drum editing fix (test candidate)

## Fixed
- Ready reminders can now be edited. Selecting a reminder in the **Ready** state unlocks its HH / MM / SS drums and title field.
- Starting an edited reminder now reads the values currently shown in the form and saves them as the reminder's new duration and title.
- The ready reminder form is no longer overwritten every 250 ms by the background timer when a different reminder is running.
- Stopping or dismissing a reminder restores its saved duration in the drums, ready for adjustment and reuse.
- Running, paused and ringing reminders remain locked and continue to display their live remaining time.
- The desktop window and page dimensions are unchanged.

## Test focus
- Select a Ready reminder, rotate each drum, change its title, and start it. Confirm the new duration is used.
- Keep one reminder running, select a different Ready reminder, and rotate its drums. Confirm the values stay where they are while the other reminder counts down.
- Stop a running reminder and confirm its original duration returns and the drums become editable.
- Confirm the New reminder row still creates and starts a separate reminder.
