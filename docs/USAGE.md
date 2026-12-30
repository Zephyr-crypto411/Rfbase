# Usage

1. Start RFbase with `python3 rfbase.py`.
2. Open `http://127.0.0.1:8433`.
3. Choose **315 MHz**, **433.92 MHz**, **915 MHz**, or **Hop 315 + 433**.
4. Choose a capture mode:
   - **Don't save files** — monitor without saving signal captures.
   - **Save named signals only** — save signals associated with successful decodes.
   - **Save everything, incl. unidentified** — save all signals; this can use disk space quickly.
5. Review decoded devices and captured signals in the dashboard.
6. Use the available download links for device readings, raw captures, or supported `.sub` exports.
7. Use **Open in URH** to attempt opening a capture in Universal Radio Hacker.
8. Select **Stop listening** when finished.

Application data is stored in `~/rfbase/`. Do not publish captures or logs that contain information you do not have permission to share.
