# NOVA Monitor

A minimalist, translucent glassmorphism Windows desktop widget for real-time system resource monitoring.

## Features

- Compact dark glassmorphism desktop widget with a translucent gradient surface and subtle glass rim (frameless and draggable).
- Always-on-top window with one-second refresh.
- Circular CPU utilization gauge and current frequency.
- Circular RAM utilization gauge, used and available memory.
- Circular GPU utilization gauge, memory and temperature through `nvidia-smi` when available.
- Circular system-drive usage gauge, approximate read/write activity and free space.
- Aggregated network download/upload speeds.
- Battery percentage and charging state when exposed by the system.

## Requirements

- Windows 10/11 (64-bit).
- Python 3.10 or newer.
- Internet connection for the initial dependency installation.

## Installation

1. Download or clone this repository.
2. Install Python from https://www.python.org/downloads/windows/ and enable **Add Python to PATH** during setup.
3. Run `install.bat` and wait for dependencies to install.
4. Run `run.bat` to launch NOVA Monitor.

## Start with Windows

- Run `enable_startup.bat` once to launch NOVA automatically whenever you sign in to Windows. It creates a shortcut in your user Startup folder and launches the app without a console window.
- Run `disable_startup.bat` to remove automatic startup.
- This applies to your Windows user account and does not require administrator permissions.

## Usage

- Drag the widget from any free area to reposition it.
- Use `—` to minimize and `×` to close.
- The widget stays above other windows.
- Metrics refresh every second.

## Metric notes

- **GPU:** Uses `nvidia-smi`; requires a supported NVIDIA GPU and compatible drivers. Otherwise it displays N/A without affecting other metrics.
- **SSD:** Shows the system drive (C:) capacity/usage and approximate disk activity.
- **CPU temperature:** Not included in this version because Windows does not expose a universal, reliable CPU temperature interface. An optional LibreHardwareMonitor integration can be added later.

## Development

```powershell
py -3 -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python nova_monitor.py
```

## License

No license has been specified yet. All rights reserved by the author unless a license is added.


## Preview

![NOVA Monitor — circular gauge interface](assets/nova-monitor-gauges.webp)

