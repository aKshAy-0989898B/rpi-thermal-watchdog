# Edge System Thermal Watchdog & Automated Log Rotator

A lightweight, zero-dependency Python watchdog designed for Raspberry Pi edge nodes and Linux servers. It monitors CPU load, RAM usage, SoC temperature, and disk usage every 15 seconds, raises terminal/file alerts on thermal or load spikes, and automatically compresses oversized `.log` files into `.tar.gz` archives.

## Why Edge Nodes & Cloud VMs Fail

- **Disk exhaustion (`/var/log`):** Chatty services like `nginx`, `systemd`, or application debug logs can silently fill an SD card or small VM root volume. Once disk usage hits 100%, databases crash, services fail to start, and SSH logins can break.
- **Thermal throttling:** Unattended Raspberry Pi boards running in enclosures or warm environments throttle CPU clocks once the SoC crosses ~80°C (with warning thresholds around 75°C), causing severe latency spikes or watchdog resets.

## How Linux Exposes Telemetry via `/proc` and `/sys`

Linux exposes live kernel metrics as plain-text virtual files rather than requiring heavy monitoring agents:

- `/proc/loadavg` — First value is the 1-minute runnable/blocked task load average.
- `/proc/meminfo` — Kernel memory counters (`MemTotal` and `MemAvailable`) used to compute real RAM utilization.
- `/sys/class/thermal/thermal_zone0/temp` — SoC temperature in millidegrees Celsius (for example, `54200` = `54.2°C`).

On Windows (where `/proc` and `/sys` do not exist), `watchdog.py` automatically measures real disk usage with `shutil.disk_usage(".")` and simulates CPU load, RAM, and SoC temperature so you can test log rotation locally out of the box.

## Local Testing (Windows or Linux)

1. Generate two ~3 KB sample log files inside `./logs`:
   ```bash
   python generate_dummy_logs.py
   ```
2. Run a single watchdog check (`--once`) using the default `1024`-byte threshold:
   ```bash
   python watchdog.py --once
   ```
3. Verify the output:
   - `./logs/syslog_sample.log` and `./logs/nginx_access.log` are archived into `./logs/archive/logs_<timestamp>.tar.gz` and truncated to `0` bytes.
   - `./logs/incidents.log` records the rotation event (and any `[ALERT]` if SoC temp > `75.0°C` or 1-min load > `2.0`).

You can override the size threshold at runtime with `MAX_LOG_BYTES` (e.g. `MAX_LOG_BYTES=512000 python watchdog.py`).

## Running on Boot with `systemd` (Raspberry Pi OS)

Copy the service unit to `/etc/systemd/system/` (adjust `WorkingDirectory` and `ExecStart` if placed outside `/home/pi/rpi-thermal-watchdog`), then enable it:

```bash
sudo cp thermalwatchdog.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now thermalwatchdog.service
sudo systemctl status thermalwatchdog.service
```
