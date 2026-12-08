"""Read-only Linux/WSL2 inventory; never a deployment authorization."""
import json
import os
import platform
import shutil
import sys
from pathlib import Path


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def collect():
    linux = sys.platform.startswith("linux")
    release = platform.release().lower()
    mem = read("/proc/meminfo") if linux else None
    values = {}
    for line in (mem or "").splitlines():
        fields = line.split()
        if len(fields) >= 3 and fields[0] in ("MemTotal:", "MemAvailable:") and fields[1].isdigit() and fields[2] == "kB":
            values[fields[0][:-1]] = int(fields[1]) // 1024
    swaps = read("/proc/swaps") if linux else None
    swap_count = None if swaps is None else max(0, len(swaps.splitlines()) - 1)
    pid1 = read("/proc/1/comm") if linux else None
    mountinfo = read("/proc/self/mountinfo") if linux else None
    noswap = None if mountinfo is None else False
    for line in (mountinfo or "").splitlines():
        left, sep, right = line.partition(" - ")
        a, b = left.split(), right.split()
        if sep and len(a) >= 6 and len(b) >= 3 and b[0] == "tmpfs":
            if "noswap" in (a[5] + "," + b[2]).split(","):
                noswap = True
    try:
        free_mib = shutil.disk_usage(os.getcwd()).free // (1024 * 1024)
    except OSError:
        free_mib = None
    return {
        "schema": "ctxvyr-r40-host-inventory-v1",
        "linux": linux,
        "wsl2_kernel_marker": linux and ("wsl2" in release or "microsoft-standard" in release),
        "python_version": platform.python_version(),
        "cpython_312": sys.implementation.name == "cpython" and sys.version_info[:2] == (3, 12),
        "systemd_pid1": None if pid1 is None else pid1.strip() == "systemd",
        "cloudflared_on_path": shutil.which("cloudflared") is not None,
        "memory_total_mib": values.get("MemTotal"),
        "memory_available_mib": values.get("MemAvailable"),
        "cwd_disk_free_mib": free_mib,
        "active_swap_entries": swap_count,
        "any_visible_noswap_tmpfs": noswap,
        "deployment_authorized": False,
        "runtime_tmpfs_qualified": False,
        "cloudflared_version_qualified": False,
        "persistence_qualified": False,
        "production_ready": False,
    }


if __name__ == "__main__":
    print(json.dumps(collect(), sort_keys=True, indent=2))
