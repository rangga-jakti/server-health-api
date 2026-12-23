import psutil


def get_cpu():
    frequency = psutil.cpu_freq()
    return {
        "cpu_percent": psutil.cpu_percent(interval=1),
        "cpu_count": psutil.cpu_count(),
        "cpu_freq": frequency._asdict() if frequency else None,
    }


def get_ram():
    ram = psutil.virtual_memory()
    return {
        "total": ram.total,
        "available": ram.available,
        "used": ram.used,
        "ram_percent": ram.percent,
    }


def get_disk():
    disk = psutil.disk_usage("/")
    return {
        "total": disk.total,
        "used": disk.used,
        "free": disk.free,
        "disk_percent": disk.percent,
    }


def get_processes():
    processes = []
    fields = ["pid", "name", "cpu_percent", "memory_percent", "status"]
    for proc in psutil.process_iter(fields):
        try:
            processes.append(proc.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return sorted(
        processes,
        key=lambda item: item.get("cpu_percent") or 0,
        reverse=True,
    )[:10]


def get_network():
    net = psutil.net_io_counters()
    if net is None:
        return {
            "bytes_sent": 0,
            "bytes_recv": 0,
            "packets_sent": 0,
            "packets_recv": 0,
            "active_connections": 0,
        }
    try:
        active_connections = len(psutil.net_connections())
    except (psutil.AccessDenied, PermissionError):
        active_connections = 0
    return {
        "bytes_sent": net.bytes_sent,
        "bytes_recv": net.bytes_recv,
        "packets_sent": net.packets_sent,
        "packets_recv": net.packets_recv,
        "active_connections": active_connections,
    }


def get_summary():
    return {
        "cpu": get_cpu(),
        "ram": get_ram(),
        "disk": get_disk(),
        "network": get_network(),
    }
