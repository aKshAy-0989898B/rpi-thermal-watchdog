import os

LOG_DIR = "./logs"
os.makedirs(LOG_DIR, exist_ok=True)

samples = {
    "syslog_sample.log": (
        "Dec 14 16:00:{i:02d} rpi-node systemd[1]: Started Edge telemetry collector.\n"
    ),
    "nginx_access.log": (
        '192.168.1.42 - - [14/Dec/2026:16:00:{i:02d} +0000] "GET /api/health HTTP/1.1" 200 128\n'
    ),
}

for filename, line_template in samples.items():
    path = os.path.join(LOG_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        for i in range(45):
            f.write(line_template.format(i=i % 60))
    print(f"Created {path} ({os.path.getsize(path)} bytes)")
