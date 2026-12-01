"""Read-only description of the host system.

Phase 1 only reports what the standard library knows. Installed-application
detection, elevation and reboot state arrive in Phase 3.
"""
from __future__ import annotations

import platform
import sys

_WINDOWS_11_FIRST_BUILD = 22000


def describe_system() -> str:
    machine = platform.machine() or "unknown architecture"
    if sys.platform != "win32":
        name = "macOS" if sys.platform == "darwin" else platform.system()
        release = platform.mac_ver()[0] if sys.platform == "darwin" else platform.release()
        return f"{name} {release} ({machine}). Preview only: deployment requires Windows."

    build = sys.getwindowsversion().build
    release = platform.release()
    # Older Python versions report Windows 11 as release "10".
    if release == "10" and build >= _WINDOWS_11_FIRST_BUILD:
        release = "11"
    edition = getattr(platform, "win32_edition", lambda: None)() or "unknown edition"
    return f"Windows {release} {edition}, build {build} ({machine})"
