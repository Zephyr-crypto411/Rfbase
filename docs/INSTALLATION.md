# Installation

## 1. Prepare the system

RFbase is designed for Linux and is primarily intended for Raspberry Pi OS or another Debian-based distribution. Install Python 3 and the RTL-SDR software/driver support appropriate for your receiver.

Install `rtl_433` using a trusted package source or the project's official installation instructions for your distribution. Confirm it is available:

```bash
rtl_433 -V
command -v rtl_433
```

Connect the RTL-SDR and test it with `rtl_433` before starting RFbase. Driver setup and permissions vary by device and operating system.

## 2. Get RFbase

Clone the repository:

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd RFbase
```

Or download and extract the source ZIP from the GitHub repository's Releases page.

## 3. Run the prerequisite check

```bash
chmod +x install.sh
./install.sh
```

The script checks for Python 3 and `rtl_433`, creates `~/rfbase/captures`, and prints the launch command. It does not install system packages or URH automatically.

## 4. Launch

```bash
python3 rfbase.py
```

Open `http://127.0.0.1:8433` on the same computer.

## 5. Optional: Universal Radio Hacker

Install Universal Radio Hacker separately using its official instructions. The RFbase **Open in URH** action relies on the `urh` launcher being on `PATH` and a compatible URH/Python/Qt environment. Check `~/rfbase/urh.log` if launching URH fails.

## 6. Optional: access from another device

```bash
python3 rfbase.py --lan
```

This binds the web server to all network interfaces. The current application has no authentication or TLS. Only use this on a trusted private network; never forward the port to the public internet.
