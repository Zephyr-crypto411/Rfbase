# RFbase

**A lightweight, browser-based RF monitoring and capture interface for RTL-SDR, `rtl_433`, and Universal Radio Hacker (URH).**

RFbase runs locally on a Linux computer such as a Raspberry Pi and provides a web dashboard for listening on selected sub-GHz bands, viewing decoded devices, saving signal captures, exporting compatible OOK/ASK captures as Flipper Sub-GHz `.sub` files, and opening captures in URH.
<img width="1456" height="819" alt="image" src="https://github.com/user-attachments/assets/92a0faef-a1f8-4ac9-a9ba-b840132a0d69" />

> **Release:** `v1.0.0` — initial public release. Please read the limitations and network-safety notes before use.

## Features

- Browser dashboard with light/dark appearance based on the browser preference.
- Listen on 315 MHz, 433.92 MHz, or 915 MHz.
- Hop between 315 MHz and 433.92 MHz (30-second hop interval as configured in the application).
- Display decoded device messages and recent readings.
- Capture modes: no file saving, save signals associated with successful decodes, or save all signals.
- Download the JSON-lines decode log and per-device readings.
- Download raw `.cu8` captures.
- Attempt conversion of compatible OOK/ASK `.cu8` captures to Flipper Sub-GHz RAW `.sub` files.
- Open captures in Universal Radio Hacker.

## Requirements

RFbase itself uses only the Python standard library. It does not require Python packages from `pip`.

You need:

- Linux (the project is primarily intended for Raspberry Pi OS / Debian-based systems).
- Python 3.10 or newer recommended.
- An RTL-SDR-compatible receiver and working driver support.
- `rtl_433` installed and available on `PATH`.
- Universal Radio Hacker (URH) installed separately if you want to use the **Open in URH** feature. URH's Python/PyQt environment must be available to its launcher.

The exact installation method for SDR drivers, `rtl_433`, and URH can vary by operating-system release and hardware. See [Installation](docs/INSTALLATION.md).

## Quick start

1. Install and verify the prerequisites.
2. Download or clone this repository.
3. From the repository directory, run:

   ```bash
   python3 rfbase.py
   ```

4. Open **http://127.0.0.1:8433** in a browser on the same computer.
5. Select a frequency band and capture mode.
6. Press **Stop listening** before shutting down the application.

For access from another device on your trusted local network, start it with:

```bash
python3 rfbase.py --lan
```

Then open `http://<raspberry-pi-ip>:8433` from the other device. **See the network security warning below before enabling LAN mode.**

## Capture modes

| Mode | Behavior |
|---|---|
| Don't save files | Monitor and display decodes without asking `rtl_433` to save signal files. |
| Save named signals only | Uses `rtl_433 -S known` to save signals associated with successful decodes. |
| Save everything | Uses `rtl_433 -S all`; this can consume disk space quickly. |

Captures and application data are stored under `~/rfbase/`:

- `captures/` — raw `.cu8` signal captures.
- `log.jsonl` — decoded messages in JSON Lines format.
- `tags.json` — capture-to-device labels.
- `urh.log` — output from a URH launch attempt.

Keep this directory backed up if you want to preserve your captures and logs. Monitor available disk space, especially when using **Save everything**.

## Flipper `.sub` export limitations

The built-in converter makes a best-effort conversion from a `.cu8` capture to Flipper Sub-GHz RAW text. It is intended for suitable OOK/ASK on-off signals. It is **not a general-purpose demodulator** and does not support FSK captures (the source code specifically calls out many TPMS signals as an example). A generated `.sub` file is not guaranteed to replay correctly or be compatible with every Flipper device or firmware. Use only with signals and devices you are authorized to test.

## Network and security warning

By default, RFbase binds to `127.0.0.1`, so the dashboard is only reachable from the same computer.

The `--lan` option binds the server to `0.0.0.0` and makes the dashboard reachable over network interfaces. **The current application has no login, authentication, TLS, or access-control system.** Do not expose it to the public internet or an untrusted network. Use LAN mode only on a trusted private network, and stop the application when it is not needed.

The application uses a simple JSON content-type check for POST requests; this is not a substitute for authentication or network security.

## Troubleshooting

- **`rtl_433` not found:** install `rtl_433` and confirm `command -v rtl_433` succeeds in the same environment used to launch RFbase.
- **No SDR detected / tuner errors:** check the receiver, USB connection, driver support, permissions, and whether another process is using the SDR. Verify `rtl_433` independently before troubleshooting RFbase.
- **No decoded devices:** confirm the selected band matches the device and that the signal uses a protocol supported by your installed `rtl_433` build. RFbase cannot decode protocols that `rtl_433` does not support.
- **URH does not open:** install URH separately and check `~/rfbase/urh.log` for launch errors. URH and its Qt dependencies must be available in the Python environment selected by its launcher.
- **Disk usage grows quickly:** stop listening and inspect `~/rfbase/captures/`. The **Save everything** mode can create many files.
- **Browser cannot connect:** confirm the Python process is running and use port `8433`. Local mode uses `127.0.0.1`; LAN mode prints a placeholder address, so use the Pi's actual LAN IP.

## Legal and responsible use

Only receive, record, analyze, and replay signals where you have the legal authority and permission to do so. Follow applicable radio regulations and respect privacy. RFbase is provided as-is, without warranty.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE). Third-party tools such as `rtl_433` and URH are separate projects and remain subject to their own licenses.

## Contributing

Bug reports, reproducible test cases, documentation improvements, and pull requests are welcome. Please do not include private captures or personal data in public issues without removing sensitive information.
