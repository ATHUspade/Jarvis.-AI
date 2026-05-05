"""
startup.py - Registers JARVIS to run on Windows startup
Run this once as Administrator to add JARVIS to the Windows startup registry.
"""

import sys
import os
import winreg
from pathlib import Path


STARTUP_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "JARVIS_Assistant"


def get_executable_path() -> str:
    """Return the path to the JARVIS executable or Python script."""
    # If built into .exe via PyInstaller
    if getattr(sys, "frozen", False):
        return sys.executable

    # Otherwise, point to the main.py via pythonw.exe (no console window)
    python_dir = Path(sys.executable).parent
    pythonw = python_dir / "pythonw.exe"
    if not pythonw.exists():
        pythonw = Path(sys.executable)  # fallback to python.exe

    main_script = Path(__file__).parent / "main.py"
    return f'"{pythonw}" "{main_script}"'


def register_startup():
    """Add JARVIS to Windows startup registry."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            STARTUP_KEY,
            0,
            winreg.KEY_SET_VALUE
        )
        exe_path = get_executable_path()
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, exe_path)
        winreg.CloseKey(key)
        print(f"[Startup] Registered: {exe_path}")
        print("[Startup] JARVIS will now launch on Windows startup.")
        return True
    except PermissionError:
        print("[Startup] ERROR: Run this script as Administrator.")
        return False
    except Exception as e:
        print(f"[Startup] Registration failed: {e}")
        return False


def unregister_startup():
    """Remove JARVIS from Windows startup registry."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            STARTUP_KEY,
            0,
            winreg.KEY_SET_VALUE
        )
        winreg.DeleteValue(key, APP_NAME)
        winreg.CloseKey(key)
        print("[Startup] JARVIS removed from startup.")
        return True
    except FileNotFoundError:
        print("[Startup] JARVIS was not in startup registry.")
        return True
    except Exception as e:
        print(f"[Startup] Removal failed: {e}")
        return False


def check_startup_status() -> bool:
    """Check if JARVIS is currently registered for startup."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            STARTUP_KEY,
            0,
            winreg.KEY_READ
        )
        winreg.QueryValueEx(key, APP_NAME)
        winreg.CloseKey(key)
        return True
    except FileNotFoundError:
        return False
    except Exception:
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("  JARVIS - Startup Registration")
    print("=" * 50)

    if len(sys.argv) > 1 and sys.argv[1] == "--remove":
        unregister_startup()
    else:
        status = check_startup_status()
        if status:
            print("[Startup] JARVIS is already registered for startup.")
            choice = input("Remove from startup? (y/n): ").strip().lower()
            if choice == "y":
                unregister_startup()
        else:
            register_startup()
