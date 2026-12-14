import datetime, os, platform, random
import shutil, sys, tarfile, time

LOG_DIR = "./logs"
ARCHIVE_DIR = os.path.join(LOG_DIR, "archive")
INCIDENTS_FILE = os.path.join(LOG_DIR, "incidents.log")
MAX_LOG_BYTES = int(os.environ.get("MAX_LOG_BYTES", 1024))
POLL_INTERVAL = 15


def get_metrics():
    """Return CPU load, RAM %, SoC temp (C), and disk %."""
    usage = shutil.disk_usage(".")
    disk_pct = round((usage.used / usage.total) * 100, 1)
    if platform.system() == "Linux" and os.path.exists("/proc/loadavg"):
        with open("/proc/loadavg") as f:
            load = float(f.read().split()[0])
        with open("/proc/meminfo") as f:
            mem = {k: int(v.split()[0]) for line in f for k, v in [line.split(":", 1)]}
        ram = round((mem["MemTotal"] - mem["MemAvailable"]) / mem["MemTotal"] * 100, 1)
        temp = 55.0
        if os.path.exists("/sys/class/thermal/thermal_zone0/temp"):
            with open("/sys/class/thermal/thermal_zone0/temp") as f:
                temp = round(int(f.read().strip()) / 1000.0, 1)
        return load, ram, temp, disk_pct
    # Windows / non-Linux fallback with simulated CPU, RAM, and SoC telemetry
    return (round(random.uniform(0.35, 1.85), 2), round(random.uniform(45.0, 75.0), 1),
            round(random.uniform(48.0, 68.0), 1), disk_pct)


def log_incident(message):
    """Append a timestamped event line to ./logs/incidents.log."""
    os.makedirs(LOG_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(INCIDENTS_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{stamp}] {message}\n")


def rotate_logs(disk_pct):
    """Compress oversized .log files into .tar.gz and truncate originals."""
    if not os.path.isdir(LOG_DIR):
        return
    force = disk_pct > 85.0
    targets = [
        f for f in os.listdir(LOG_DIR)
        if f.endswith(".log") and f != "incidents.log"
        and os.path.isfile(os.path.join(LOG_DIR, f))
        and (force or os.path.getsize(os.path.join(LOG_DIR, f)) > MAX_LOG_BYTES)
    ]
    if not targets:
        return
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_path = os.path.join(ARCHIVE_DIR, f"logs_{stamp}.tar.gz")
    with tarfile.open(archive_path, "w:gz") as tar:
        for fname in targets:
            fpath = os.path.join(LOG_DIR, fname)
            tar.add(fpath, arcname=fname)
            open(fpath, "w").close()  # Truncate rotated log to free disk space
    msg = f"ROTATED {len(targets)} file(s) ({', '.join(targets)}) -> {archive_path}"
    print(f"[ROTATE] {msg}")
    log_incident(msg)


def run_check():
    """Poll telemetry once, alert on high load/temp, and rotate logs if needed."""
    load, ram, temp, disk = get_metrics()
    print(f"[STATUS] Load: {load} | RAM: {ram}% | Temp: {temp}C | Disk: {disk}%")
    if temp > 75.0 or load > 2.0:
        alert = f"Temp {temp}C / Load {load} exceeded threshold (75.0C / 2.0)"
        print(f"\n[ALERT] {alert}\n")
        log_incident(f"ALERT: {alert}")
    rotate_logs(disk)


if __name__ == "__main__":
    while True:
        run_check()
        if "--once" in sys.argv:
            break
        time.sleep(POLL_INTERVAL)
