"""
tray.py - Windows system tray icon for JARVIS
Allows JARVIS to run minimized in the system tray.
Requires: pip install pystray pillow
"""

import threading
import sys

try:
    import pystray
    from pystray import MenuItem as item
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False


def create_tray_icon_image(size=64, color="#58a6ff"):
    """Generate a simple hexagon icon for the tray."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Draw a filled circle as the tray icon
    margin = 4
    draw.ellipse(
        [margin, margin, size - margin, size - margin],
        fill=color
    )

    # Draw a simple "J" letter
    draw.text(
        (size // 2 - 6, size // 2 - 10),
        "J",
        fill="white"
    )

    return img


class TrayIcon:
    """
    Manages the Windows system tray icon.
    Provides right-click menu for quick actions.
    """

    def __init__(self, on_show_cb=None, on_quit_cb=None, on_voice_cb=None):
        self.on_show = on_show_cb
        self.on_quit = on_quit_cb
        self.on_voice = on_voice_cb
        self._icon = None
        self._thread = None

    def start(self, root_window=None):
        """Start the tray icon in a background thread."""
        if not HAS_TRAY:
            print("[Tray] pystray/Pillow not installed. Tray icon disabled.")
            print("[Tray] Install with: pip install pystray pillow")
            return False

        self._root = root_window
        self._thread = threading.Thread(target=self._run_tray, daemon=True)
        self._thread.start()
        return True

    def _run_tray(self):
        """Create and run the tray icon."""
        img = create_tray_icon_image()

        menu = pystray.Menu(
            item("Show JARVIS", self._show, default=True),
            item("Toggle Voice", self._toggle_voice),
            pystray.Menu.SEPARATOR,
            item("Quit", self._quit),
        )

        self._icon = pystray.Icon(
            "JARVIS",
            img,
            "JARVIS Assistant",
            menu
        )

        self._icon.run()

    def _show(self, icon=None, item=None):
        """Restore the main window from tray."""
        if self.on_show and self._root:
            self._root.after(0, self.on_show)

    def _toggle_voice(self, icon=None, item=None):
        """Toggle voice recognition from tray."""
        if self.on_voice and self._root:
            self._root.after(0, self.on_voice)

    def _quit(self, icon=None, item=None):
        """Quit JARVIS from tray."""
        if self._icon:
            self._icon.stop()
        if self.on_quit and self._root:
            self._root.after(0, self.on_quit)

    def update_tooltip(self, text: str):
        """Update the tray icon tooltip."""
        if self._icon:
            self._icon.title = f"JARVIS — {text}"

    def stop(self):
        """Stop the tray icon."""
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass
