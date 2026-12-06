# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""This PC: processor threads, memory, and how fast openEMS runs on it (Ivan, 6/12/2026: «time estimated from CPU
and RAM»). No extra package: /proc/meminfo on Linux, GlobalMemoryStatusEx on Windows, sysctl on macOS.

openEMS speed: the speed it printed in the last runs on this PC when there are some (MC/s = million cells
updated per second), otherwise a guess from the cores: ~35 MC/s per physical core, up to ~400 MC/s (memory
bandwidth). Measured: GitHub runner 4 vCPU 195 MC/s, cloud container 4 cores ~100 MC/s.
"""
from __future__ import annotations

import os
import subprocess
import sys

MCS_PER_CORE = 35.0
MCS_MAX = 400.0


def threads() -> int:
    return max(1, os.cpu_count() or 1)


def physical_cores() -> int:
    n = threads()
    return n // 2 if n >= 4 else n          # hyper-threading assumed on desktop CPUs with 4+ threads


def ram_gb() -> float | None:
    """Total memory of the PC in GB (None when unknown)."""
    try:
        if sys.platform.startswith("linux"):
            with open("/proc/meminfo") as fh:
                for line in fh:
                    if line.startswith("MemTotal:"):
                        return int(line.split()[1]) / 1024 ** 2
        elif sys.platform == "win32":
            import ctypes

            class _MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = _MS()
            m.dwLength = ctypes.sizeof(_MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return m.ullTotalPhys / 1024 ** 3
        elif sys.platform == "darwin":
            out = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=5)
            return int(out.stdout.strip()) / 1024 ** 3
    except Exception:
        return None
    return None


def measured_mcs() -> float | None:
    """openEMS speed of the last runs on this PC (MC/s), from the local simulation folders."""
    try:
        from . import openems_local
        sp = [j["speed_mcs"] for j in openems_local.list_jobs()[:10] if j.get("speed_mcs")]
    except Exception:
        return None
    if not sp:
        return None
    sp.sort()
    return float(sp[len(sp) // 2])


def openems_speed() -> tuple[float, bool]:
    """(MC/s, measured?) for this PC."""
    m = measured_mcs()
    if m:
        return m, True
    return min(MCS_MAX, MCS_PER_CORE * physical_cores()), False
