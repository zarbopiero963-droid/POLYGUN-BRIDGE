"""Local host snapshot. Threshold alarms are configurable and not certified capacity tests."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass


@dataclass
class HostSnapshot:
    cpu_count: int
    cpu_percent: float | None
    ram_total_bytes: int | None
    ram_available_bytes: int | None
    disk_total_bytes: int
    disk_free_bytes: int
    uptime_seconds: float | None
    process_ok: bool

    def alarms(self, *, min_free_disk: int, min_free_ram: int | None) -> list[str]:
        found = []
        if self.disk_free_bytes < min_free_disk:
            found.append("disk")
        if (
            min_free_ram is not None
            and self.ram_available_bytes is not None
            and self.ram_available_bytes < min_free_ram
        ):
            found.append("ram")
        return found


_previous = None


def cpu_usage():
    global _previous
    if not os.path.exists("/proc/stat"):
        return None
    with open("/proc/stat", encoding="ascii") as f:
        values = list(map(int, f.readline().split()[1:9]))
    total, idle = sum(values), sum(values[3:5])
    prior = _previous or (0, 0)
    _previous = total, idle
    if total == prior[0]:
        return None
    return round(100 * (1 - (idle - prior[1]) / (total - prior[0])), 1)


def snapshot() -> HostSnapshot:
    usage = shutil.disk_usage("/")
    ram_total = ram_available = None
    meminfo = "/proc/meminfo"
    if os.path.exists(meminfo):
        data = {}
        with open(meminfo, encoding="utf-8") as handle:
            for line in handle:
                key, _, rest = line.partition(":")
                data[key] = int(rest.strip().split()[0]) * 1024
        ram_total = data.get("MemTotal")
        ram_available = data.get("MemAvailable")
    uptime = None
    if os.path.exists("/proc/uptime"):
        with open("/proc/uptime", encoding="utf-8") as handle:
            uptime = float(handle.read().split()[0])
    return HostSnapshot(
        cpu_count=os.cpu_count() or 1,
        cpu_percent=cpu_usage(),
        ram_total_bytes=ram_total,
        ram_available_bytes=ram_available,
        disk_total_bytes=usage.total,
        disk_free_bytes=usage.free,
        uptime_seconds=uptime,
        process_ok=True,
    )


def reconnect_delay(attempt: int, flood_wait_seconds: int = 0) -> float:
    """Bounded backoff. Never an unbounded retry loop."""
    if attempt < 1:
        raise ValueError("attempt starts at 1")
    if attempt > 6:
        raise RuntimeError("reconnect attempts exhausted")
    base = min(60, 2 ** (attempt - 1))
    return float(max(base, flood_wait_seconds))
