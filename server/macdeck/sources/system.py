"""CPU, memory, storage, network, battery and the busiest processes."""

from __future__ import annotations

import os
import time

import psutil

from ..util import IS_MAC

_last_net: tuple[float, int, int] | None = None


def stats() -> dict:
    global _last_net
    vm = psutil.virtual_memory()
    data_volume = "/System/Volumes/Data" if IS_MAC and os.path.exists("/System/Volumes/Data") else "/"
    disk = psutil.disk_usage(data_volume)
    net = psutil.net_io_counters()
    now = time.time()

    up = down = 0.0
    if _last_net:
        then, sent, received = _last_net
        span = max(now - then, 0.001)
        up, down = (net.bytes_sent - sent) / span, (net.bytes_recv - received) / span
    _last_net = (now, net.bytes_sent, net.bytes_recv)

    return {
        "cpu": psutil.cpu_percent(interval=None),
        "cores": psutil.cpu_percent(interval=None, percpu=True),
        "mem": {"used": vm.total - vm.available, "total": vm.total, "percent": vm.percent},
        "disk": {"used": disk.used, "total": disk.total, "percent": disk.percent},
        "net": {"up": up, "down": down},
        "battery": _battery(),
        "uptime": int(now - psutil.boot_time()),
        "top": _busiest(6),
    }


def _battery() -> dict | None:
    try:
        b = psutil.sensors_battery()
    except (OSError, NotImplementedError):
        return None
    if not b:
        return None
    return {"percent": round(b.percent), "charging": bool(b.power_plugged)}


def _busiest(count: int) -> list[dict]:
    procs = []
    for p in psutil.process_iter(["name", "cpu_percent", "memory_info"]):
        info = p.info
        procs.append(
            {
                "name": info["name"] or "?",
                "cpu": info["cpu_percent"] or 0.0,
                "mem": info["memory_info"].rss if info["memory_info"] else 0,
            }
        )
    procs.sort(key=lambda x: x["cpu"], reverse=True)
    return procs[:count]
