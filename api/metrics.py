import time
from typing import Any

import psutil


def get_system_metrics() -> dict[str, Any]:
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    return {
        "ts": time.time(),
        "cpu_percent": psutil.cpu_percent(interval=None),
        "memory_percent": memory.percent,
        "memory_used_gb": round(memory.used / 1_000_000_000, 2),
        "memory_total_gb": round(memory.total / 1_000_000_000, 2),
        "disk_percent": disk.percent,
    }
