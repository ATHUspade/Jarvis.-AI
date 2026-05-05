import os
import sys
import json
import tkinter as tk
from tkinter import messagebox
from pathlib import Path

CONFIG_FILE = Path.home() / ".jarvis_config.json"

def load_config():
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except Exception as e:
            print("Config load error:", e)
    return {}

def save_config(data):
    try:
        CONFIG_FILE.write_text(json.dumps(data, indent=2))
    except Exception as e:
        print("Config save error:", e)

def get_groq_key():
    key = os.environ.get("GROQ_API_KEY", "")
    if not key:
        config = load_config()
        key = config.get("groq_api_key", "")
    return key


# ── Setup Window ─────────────────────
def show_key_setup(on_complete):
    win = tk.Tk()
    win.title("JARVIS Setup")
    win.geometry("400x250")

    key_var = tk.StringVar()

    tk.Label(win, text="Enter Groq API Key").pack(pady=10)

    entry = tk.Entry(win, textvariable=key_var, show="*", width=40)
    entry.pack(pady=10)

    def submit():
        key = key_var.get().strip()

        if not key.startswith("gsk_"):
            messagebox.showerror("Error", "Invalid Groq key")
            return

        config = load_config()
        config["groq_api_key"] = key
        save_config(config)

        os.environ["GROQ_API_KEY"] = key

        print("✅ API Key Saved")

        win.destroy()
        on_complete()

    tk.Button(win, text="Start", command=submit).pack(pady=20)

    win.mainloop()


# ── Launch ───────────────────────────
def launch_jarvis():
    try:
        from modules.gui import AssistantGUI
        from modules.assistant_core import AssistantCore

        print("🚀 Launching JARVIS...")

        key = get_groq_key()

        if not key:
            print("❌ No API key found")
        else:
            print("✅ API key detected")

        os.environ["GROQ_API_KEY"] = key

        core = AssistantCore()
        app = AssistantGUI(core)
        app.run()

    except Exception as e:
        print("ERROR:", e)
        messagebox.showerror("Error", str(e))
        sys.exit(1)


# ── Main ─────────────────────────────
def main():
    key = get_groq_key()

    if key:
        print("✅ Using saved API key")
        os.environ["GROQ_API_KEY"] = key
        launch_jarvis()
    else:
        print("⚠ No API key — showing setup")
        show_key_setup(on_complete=launch_jarvis)


if __name__ == "__main__":
    main()