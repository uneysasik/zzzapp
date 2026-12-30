# Zzzapp 1.4.2 — Non-blocking Windows screen-off

## Fixed
- Replace the synchronous DDC/CI VCP power-control calls with the Windows `WM_SYSCOMMAND` / `SC_MONITORPOWER` display-power request.
- Use `PostMessageW(HWND_BROADCAST, ...)` so the request is posted to top-level window queues without waiting for their window procedures.
- Request display off with `lParam = 2` and display on with `lParam = -1`.
- Restore the small mouse-movement wake nudge for remote wake requests.
- Detect local input after Screen Off and clear the local off state when the monitor wakes.
- Keep the phone's status message honest: it reports whether Windows queued the request, not whether the physical panel definitely switched state.

## Why this change
The 1.4.1 DDC/CI test candidate could block inside a synchronous physical-monitor call. On the test PC, the Screen Off click left Zzzapp unresponsive for several minutes. The DDC/CI probing approach is therefore abandoned. The native Windows message path matches the earlier implementation while using asynchronous message posting to avoid waiting on other applications' window procedures.

## Important notes
- Windows documents `SC_MONITORPOWER` values `2` (display off) and `-1` (display powering on).
- A successful `PostMessageW` call means the request was queued. It is not proof that every monitor, adapter, dock, or driver physically turns the panel off.
- Phone control continues to use unencrypted local HTTP and should only be used on a trusted private network.
- This candidate still requires a Windows build and real monitor testing before publication.
