"""
assistant_core.py - The brain of JARVIS
Handles command parsing, AI responses via Groq (free), live news, and weather
"""

import os
import re
import json
import time
import threading
import subprocess
import webbrowser
import urllib.request
import urllib.parse
from datetime import datetime
from pathlib import Path

try:
    from groq import Groq
    HAS_GROQ = True
except ImportError:
    HAS_GROQ = False

try:
    import pyautogui
    HAS_PYAUTOGUI = True
except ImportError:
    HAS_PYAUTOGUI = False

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


class AssistantCore:
    """Central brain coordinating all assistant modules."""

    def __init__(self):
        self.conversation_history = []
        self.status_callback = None
        self.response_callback = None
        self.habit_data = self._load_habit_data()
        self.running = True

        # Groq AI
        self.ai_client = None
        if HAS_GROQ:
            api_key = os.environ.get("GROQ_API_KEY", "")
            if api_key:
                try:
                    self.ai_client = Groq(api_key=api_key)
                    print("[Core] Groq AI connected!")
                except Exception as e:
                    print(f"[Core] Groq init failed: {e}")

        # News API key
        self.news_api_key = os.environ.get("NEWS_API_KEY", "")
        if self.news_api_key:
            print("[Core] News API connected!")
        else:
            print("[Core] No NEWS_API_KEY found")

        print("[Core] Assistant core initialized")

    def set_callbacks(self, status_cb=None, response_cb=None):
        self.status_callback = status_cb
        self.response_callback = response_cb

    def _update_status(self, status: str):
        if self.status_callback:
            self.status_callback(status)

    def _send_response(self, text: str, source: str = "assistant"):
        if self.response_callback:
            self.response_callback(text, source)

    # ─── HABIT TRACKING ───────────────────────────────────────────────────────

    def _load_habit_data(self) -> dict:
        habit_file = Path("data/habits.json")
        if habit_file.exists():
            try:
                return json.loads(habit_file.read_text())
            except Exception:
                pass
        return {"commands": {}, "apps": {}, "sessions": 0, "last_seen": None}

    def _save_habit_data(self):
        try:
            Path("data").mkdir(exist_ok=True)
            Path("data/habits.json").write_text(
                json.dumps(self.habit_data, indent=2)
            )
        except Exception as e:
            print(f"[Core] Could not save habit data: {e}")

    def _track_command(self, command: str):
        key = command.lower().strip()[:50]
        self.habit_data["commands"][key] = (
            self.habit_data["commands"].get(key, 0) + 1
        )
        self._save_habit_data()

    def _track_app(self, app_name: str):
        self.habit_data["apps"][app_name] = (
            self.habit_data["apps"].get(app_name, 0) + 1
        )
        self._save_habit_data()

    def get_suggestions(self) -> list:
        cmds = self.habit_data.get("commands", {})
        sorted_cmds = sorted(cmds.items(), key=lambda x: x[1], reverse=True)
        return [cmd for cmd, _ in sorted_cmds[:5]]

    # ─── COMMAND PROCESSING ────────────────────────────────────────────────────

    def process_command(self, user_input: str) -> str:
        self._update_status("processing")
        self._track_command(user_input)

        text = user_input.strip().lower()

        # ── News ──
        if any(w in text for w in ["latest news", "top news", "headlines", "what's happening", "whats happening"]):
            return self._cmd_news(None)

        if "news about " in text:
            topic = text.split("news about ")[-1].strip()
            return self._cmd_news(topic)

        if "news on " in text:
            topic = text.split("news on ")[-1].strip()
            return self._cmd_news(topic)

        # ── Weather ──
        if "weather" in text:
            city = None
            for phrase in ["weather in", "weather at", "weather for"]:
                if phrase in text:
                    city = text.split(phrase)[-1].strip()
                    break
            return self._cmd_weather(city)

        # ── Time / Date ──
        if any(w in text for w in ["time", "what time", "current time"]):
            return self._cmd_time()

        if any(w in text for w in ["date", "today", "what day"]):
            return self._cmd_date()

        # ── System controls ──
        if "screenshot" in text:
            return self._cmd_screenshot()

        if "volume up" in text:
            return self._cmd_volume("up")
        if "volume down" in text:
            return self._cmd_volume("down")
        if "mute" in text:
            return self._cmd_volume("mute")

        # ── App control ──
        if "open " in text:
            app = re.sub(r"^.*open\s+", "", text).strip()
            return self._cmd_open_app(app)

        if "close " in text:
            app = re.sub(r"^.*close\s+", "", text).strip()
            return self._cmd_close_app(app)

        # ── Web search ──
        if text.startswith("search for ") or text.startswith("google "):
            query = re.sub(r"^(search for|google)\s+", "", text)
            return self._cmd_web_search(query)

        if text.startswith("go to ") or "open website" in text:
            url = re.sub(r"^(go to|open website)\s+", "", text)
            return self._cmd_open_url(url)

        # ── System info ──
        if any(w in text for w in ["cpu", "memory", "ram", "battery", "system info"]):
            return self._cmd_system_info()

        # ── Suggestions ──
        if "suggest" in text or "what can you do" in text:
            return self._cmd_suggestions()

        # ── Greetings ──
        if any(w in text for w in ["hello", "hi", "hey", "howdy"]):
            return f"Hello! I'm JARVIS, your local AI assistant. How can I help you today? It's currently {datetime.now().strftime('%I:%M %p')}."

        # ── AI fallback ──
        return self._cmd_ai_response(user_input)

    # ─── NEWS ─────────────────────────────────────────────────────────────────

    def _cmd_news(self, topic: str = None) -> str:
        """Fetch live news headlines from NewsAPI."""
        if not self.news_api_key:
            return (
                "News API key not found.\n"
                "Get a free key at newsapi.org and run:\n"
                "setx NEWS_API_KEY your-key-here\n"
                "Then restart JARVIS."
            )

        try:
            if topic:
                query = urllib.parse.quote(topic)
                url = (
                    f"https://newsapi.org/v2/everything?"
                    f"q={query}&sortBy=publishedAt&pageSize=5&language=en&"
                    f"apiKey={self.news_api_key}"
                )
            else:
                url = (
                    f"https://newsapi.org/v2/top-headlines?"
                    f"language=en&pageSize=5&"
                    f"apiKey={self.news_api_key}"
                )

            req = urllib.request.Request(url, headers={"User-Agent": "JARVIS/1.0"})
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode())

            if data.get("status") != "ok":
                return f"News API error: {data.get('message', 'Unknown error')}"

            articles = data.get("articles", [])
            if not articles:
                return f"No news found{' about ' + topic if topic else ''}."

            header = f"📰 Latest news{' about ' + topic if topic else ''}:\n\n"
            headlines = ""
            for i, article in enumerate(articles[:5], 1):
                title = article.get("title", "No title")
                source = article.get("source", {}).get("name", "Unknown")
                if f" - {source}" in title:
                    title = title.replace(f" - {source}", "")
                headlines += f"{i}. {title}\n   [{source}]\n\n"

            return header + headlines.strip()

        except Exception as e:
            return f"Could not fetch news: {e}"

    # ─── WEATHER ──────────────────────────────────────────────────────────────

    def _cmd_weather(self, city: str = None) -> str:
        """Fetch live weather using Open-Meteo (free, no key needed)."""
        try:
            if not city:
                city = "Delhi"

            geo_url = (
                f"https://geocoding-api.open-meteo.com/v1/search?"
                f"name={urllib.parse.quote(city)}&count=1&language=en&format=json"
            )
            req = urllib.request.Request(geo_url, headers={"User-Agent": "JARVIS/1.0"})
            with urllib.request.urlopen(req, timeout=10) as response:
                geo_data = json.loads(response.read().decode())

            results = geo_data.get("results", [])
            if not results:
                return f"Could not find city: {city}"

            lat = results[0]["latitude"]
            lon = results[0]["longitude"]
            city_name = results[0]["name"]
            country = results[0].get("country", "")

            weather_url = (
                f"https://api.open-meteo.com/v1/forecast?"
                f"latitude={lat}&longitude={lon}&"
                f"current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code&"
                f"temperature_unit=celsius&wind_speed_unit=kmh&timezone=auto"
            )
            req = urllib.request.Request(weather_url, headers={"User-Agent": "JARVIS/1.0"})
            with urllib.request.urlopen(req, timeout=10) as response:
                weather_data = json.loads(response.read().decode())

            current = weather_data.get("current", {})
            temp = current.get("temperature_2m", "N/A")
            humidity = current.get("relative_humidity_2m", "N/A")
            wind = current.get("wind_speed_10m", "N/A")
            code = current.get("weather_code", 0)
            condition = self._weather_code(code)

            return (
                f"🌤 Weather in {city_name}, {country}:\n\n"
                f"Condition: {condition}\n"
                f"Temperature: {temp}°C\n"
                f"Humidity: {humidity}%\n"
                f"Wind Speed: {wind} km/h"
            )

        except Exception as e:
            return f"Could not fetch weather: {e}"

    def _weather_code(self, code: int) -> str:
        codes = {
            0: "☀️ Clear sky", 1: "🌤 Mainly clear", 2: "⛅ Partly cloudy",
            3: "☁️ Overcast", 45: "🌫 Foggy", 48: "🌫 Icy fog",
            51: "🌦 Light drizzle", 53: "🌦 Moderate drizzle",
            61: "🌧 Slight rain", 63: "🌧 Moderate rain", 65: "🌧 Heavy rain",
            71: "🌨 Slight snow", 73: "🌨 Moderate snow", 75: "❄️ Heavy snow",
            80: "🌦 Rain showers", 81: "🌧 Heavy showers",
            95: "⛈ Thunderstorm", 99: "⛈ Heavy thunderstorm",
        }
        return codes.get(code, "🌡 Unknown conditions")

    # ─── SYSTEM COMMANDS ──────────────────────────────────────────────────────

    def _cmd_time(self) -> str:
        return f"The current time is {datetime.now().strftime('%I:%M %p')}."

    def _cmd_date(self) -> str:
        return f"Today is {datetime.now().strftime('%A, %B %d, %Y')}."

    def _cmd_screenshot(self) -> str:
        if not HAS_PYAUTOGUI:
            return "pyautogui is not installed."
        try:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = str(Path.home() / "Desktop" / f"screenshot_{ts}.png")
            pyautogui.screenshot().save(path)
            return f"Screenshot saved to Desktop as screenshot_{ts}.png"
        except Exception as e:
            return f"Screenshot failed: {e}"

    def _cmd_volume(self, direction: str) -> str:
        if not HAS_PYAUTOGUI:
            return "pyautogui is not installed."
        try:
            if direction == "up":
                for _ in range(5): pyautogui.press("volumeup")
                return "Volume increased."
            elif direction == "down":
                for _ in range(5): pyautogui.press("volumedown")
                return "Volume decreased."
            elif direction == "mute":
                pyautogui.press("volumemute")
                return "Audio muted/unmuted."
        except Exception as e:
            return f"Volume control failed: {e}"

    def _cmd_open_app(self, app_name: str) -> str:
        self._track_app(app_name)
        app_map = {
            "notepad": "notepad.exe", "calculator": "calc.exe",
            "paint": "mspaint.exe", "task manager": "taskmgr.exe",
            "file explorer": "explorer.exe", "explorer": "explorer.exe",
            "chrome": "start chrome", "firefox": "start firefox",
            "edge": "start msedge", "word": "start winword",
            "excel": "start excel", "powerpoint": "start powerpnt",
            "vs code": "code", "vscode": "code", "terminal": "wt",
            "cmd": "cmd", "settings": "start ms-settings:",
            "control panel": "control",
        }
        exe = app_map.get(app_name.lower(), app_name)
        try:
            subprocess.Popen(exe, shell=True)
            return f"Opening {app_name}..."
        except Exception as e:
            return f"Could not open {app_name}: {e}"

    def _cmd_close_app(self, app_name: str) -> str:
        if not HAS_PSUTIL:
            return "psutil is not installed."
        try:
            killed = False
            for proc in psutil.process_iter(["name", "pid"]):
                if app_name.lower() in proc.info["name"].lower():
                    proc.kill()
                    killed = True
            return f"Closed {app_name}." if killed else f"No process found for '{app_name}'."
        except Exception as e:
            return f"Could not close {app_name}: {e}"

    def _cmd_web_search(self, query: str) -> str:
        webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")
        return f"Searching Google for: {query}"

    def _cmd_open_url(self, url: str) -> str:
        if not url.startswith("http"):
            url = "https://" + url
        webbrowser.open(url)
        return f"Opening {url} in your browser."

    def _cmd_system_info(self) -> str:
        if not HAS_PSUTIL:
            return "psutil not installed."
        try:
            cpu = psutil.cpu_percent(interval=1)
            mem = psutil.virtual_memory()
            info = f"CPU: {cpu}% | RAM: {mem.used//(1024**2)}MB / {mem.total//(1024**2)}MB ({mem.percent}%)"
            battery = psutil.sensors_battery()
            if battery:
                info += f" | Battery: {battery.percent:.0f}%"
                if battery.power_plugged:
                    info += " (charging)"
            return info
        except Exception as e:
            return f"Could not retrieve system info: {e}"

    def _cmd_suggestions(self) -> str:
        suggestions = self.get_suggestions()
        base = (
            "I can help you with:\n"
            "• 'Latest news' or 'News about cricket'\n"
            "• 'Weather in Mumbai'\n"
            "• 'Open notepad' / 'Close chrome'\n"
            "• 'Take a screenshot'\n"
            "• 'Volume up/down'\n"
            "• 'Search for anything'\n"
            "• 'System info'\n"
            "• Or just chat with me!"
        )
        if suggestions:
            base += f"\n\nYour frequent commands: {', '.join(suggestions[:3])}"
        return base

    def _cmd_ai_response(self, user_input: str) -> str:
        if not self.ai_client:
            return (
                "I'm in offline mode. Try:\n"
                "• 'Latest news'\n"
                "• 'Weather in Delhi'\n"
                "• 'Open notepad'\n"
                "• 'Take a screenshot'"
            )

        self.conversation_history.append({"role": "user", "content": user_input})
        history = self.conversation_history[-10:]

        try:
            response = self.ai_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                max_tokens=500,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are JARVIS, a helpful local Windows AI assistant. "
                            "Be concise (1-3 sentences), friendly, and practical. "
                            f"Current date/time: {datetime.now().strftime('%A, %B %d %Y at %I:%M %p')}."
                        )
                    }
                ] + history,
            )
            assistant_reply = response.choices[0].message.content
            self.conversation_history.append({"role": "assistant", "content": assistant_reply})
            return assistant_reply
        except Exception as e:
            return f"AI response error: {e}"

    def shutdown(self):
        self.running = False
        self._save_habit_data()
        print("[Core] Shutdown complete")
