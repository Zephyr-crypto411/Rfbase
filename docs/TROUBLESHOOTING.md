# Troubleshooting

## RFbase cannot start the receiver

Make sure `rtl_433` is installed and available on `PATH`. Run it independently to confirm the SDR is detected. Check USB connectivity, driver support, permissions, and whether another program is holding the SDR.

## The dashboard shows no decoded devices

Check the selected frequency and antenna, and verify that the signal is within the receiver's usable range. A signal may be present but not decoded if its protocol is unsupported by the installed `rtl_433` build.

## Flipper `.sub` conversion fails

The converter is a best-effort OOK/ASK RAW conversion. It cannot reliably convert FSK, silence, noise, or captures without enough on/off transitions. Even a generated file is not guaranteed to replay correctly.

## URH does not launch

URH is optional. Confirm `urh` is on `PATH`, then inspect `~/rfbase/urh.log`. Python and Qt dependencies used by the URH launcher must be compatible.

## Captures use too much storage

Stop RFbase and inspect `~/rfbase/captures/`. Avoid **Save everything** unless you intend to retain all received signals and have sufficient free space.

## LAN access does not work

Use the Raspberry Pi's actual IP address and port `8433`. Confirm the process was started with `--lan` and that your local firewall permits access from your trusted LAN. Do not expose the unauthenticated dashboard to the public internet.
