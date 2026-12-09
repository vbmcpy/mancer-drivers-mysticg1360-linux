# mancer-linux

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

🇧🇷 [Leia em português](README.md)

Linux driver that shows CPU and GPU temperature and usage on the display of **MANCER** water coolers.

On Windows, this comes from MANCER's official software (MANCER V1.1 / SendTemp). This project does the same on Linux: a Python script with no extra dependencies that runs as a systemd service.

> Independent, unofficial project, not affiliated with MANCER.

## What shows on the display

| Field | Linux source |
|---|---|
| CPU temperature | `k10temp` / `zenpower` (AMD) or `coretemp` (Intel) |
| GPU temperature | `amdgpu` / `radeon` / `nouveau`, or `nvidia-smi` (proprietary NVIDIA driver) |
| CPU usage | `/proc/stat` |
| RAM usage | `/proc/meminfo` |
| GPU usage | `gpu_busy_percent` (AMD) or `nvidia-smi` |

Values are updated once per second.

## Compatibility

- MANCER water coolers with a display that show up on USB as `aa88:8666`. To check:
  ```bash
  lsusb | grep -i aa88:8666
  ```
- Any distribution with systemd and Python 3. Tested on Fedora.

## Installation

```bash
git clone https://github.com/vbmcpy/mancer-drivers-mysticg1360-linux.git mancer-linux
cd mancer-linux

# 1. Check that the values are being read (sends nothing to the cooler)
python3 mancer-linux.py --print

# 2. Install as a service (starts now and on every boot)
sudo bash install.sh
```

The installer copies the script to `/usr/local/bin/mancer-linux` and creates the `mancer-linux.service` service.

## Usage

```bash
systemctl status mancer-linux          # service status
sudo journalctl -u mancer-linux -f     # live log
sudo systemctl restart mancer-linux    # restart
```

The service survives the cooler being unplugged and the PC suspending: it reconnects on its own.

## Calibration

Some Ryzen CPUs report a temperature (Tctl) 10 °C or 20 °C above the real one. To correct it, edit the service:

```bash
sudo systemctl edit mancer-linux
```

and add:

```ini
[Service]
Environment=MANCER_CPU_OFFSET=-10
```

| Variable | Default | Effect |
|---|---|---|
| `MANCER_CPU_OFFSET` | `0` | Adds N °C to the CPU temperature |
| `MANCER_GPU_OFFSET` | `0` | Adds N °C to the GPU temperature |
| `MANCER_INTERVAL` | `1` | Seconds between updates |

Then run `sudo systemctl restart mancer-linux`.

## Uninstall

```bash
sudo systemctl disable --now mancer-linux
sudo rm /etc/systemd/system/mancer-linux.service /usr/local/bin/mancer-linux
sudo rm -rf /etc/systemd/system/mancer-linux.service.d
sudo systemctl daemon-reload
```

## Troubleshooting

Log messages are in Portuguese; the meaning of each is below.

- **`cooler AA88:8666 não encontrado`** ("cooler not found"): the cooler was not detected. Check the internal USB cable and `lsusb`.
- **CPU temperature stuck at 0**: the sensor was not found. Run `sensors` (package `lm_sensors`) and see whether the CPU is listed.
- **NVIDIA GPU at 0**: install the proprietary driver, which ships `nvidia-smi`.

## How it works

The cooler is a USB HID device (`0xAA88:0x8666`). Every cycle, the script writes a 24-byte report to `/dev/hidrawN`:

| Byte | Content |
|---|---|
| 0 | Report ID (`0`) |
| 1 | CPU temperature (°C) |
| 2 | GPU temperature (°C) |
| 3 | CPU usage (%) |
| 4 | RAM usage (%) |
| 5 | `0` |
| 6 | GPU usage (%) |
| 7–23 | `0` |

To check how the packet is built: `python3 mancer-linux.py --selftest`.

## License

This project is licensed under the **MIT License**. Copyright (c) 2026 vbmcpy.

You may use, copy, modify, merge, publish, distribute, sublicense and sell copies of this software, including for commercial purposes, as long as the copyright notice and the license text are kept in all copies or substantial portions of the software.

The software is provided "as is", without warranty of any kind. The authors are not liable for any damage arising from its use, including to your hardware.

Full text: [LICENSE](LICENSE).
