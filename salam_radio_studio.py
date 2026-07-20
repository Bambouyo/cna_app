"""SALAM RADIO AUTOMATION STUDIO — broadcast automation console.

Required environment variables (see .env.example):
    SALAM_FTP_HOST, SALAM_FTP_USER, SALAM_FTP_PASS
    SALAM_ACCESS_PASSWORD or SALAM_ACCESS_PASSWORD_HASH
    SALAM_ZENO_ADMIN_PASSWORD, SALAM_ZENO_MOUNT
Everything else has a sane default (see AppConfig.from_env).

Third-party dependencies: pygame, Pillow (optional: mutagen for accurate
track-duration reads).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import math
import os
import random
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import dataclass
from ftplib import FTP, all_errors as FTP_ERRORS
from pathlib import Path
from typing import Callable

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pygame
from PIL import Image, ImageTk

try:
    from mutagen.mp3 import MP3
except ImportError:
    MP3 = None

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.FileHandler("salam_studio.log", encoding="utf-8"), logging.StreamHandler()],
)
log = logging.getLogger("salam_studio")


# ══════════════════════════════════════════
#  CONFIGURATION (env-driven, no secrets in source)
# ══════════════════════════════════════════
@dataclass(frozen=True)
class AppConfig:
    ftp_host: str
    ftp_user: str
    ftp_pass: str
    ftp_journal_path: str
    ftp_horoscope_path: str
    ftp_sante_path: str

    local_journal: Path
    local_horoscope: Path
    local_sante: Path

    access_password_hash: str
    zeno_admin_password: str
    zeno_mount: str
    now_playing_webhook_url: str
    google_meet_url: str
    website_url: str

    logo_path: Path
    config_file: Path
    clock_dir: Path
    sfx_dir: Path

    @staticmethod
    def _load_dotenv(path: Path = Path(".env")) -> None:
        """Populate os.environ from a local .env file without a third-party dep."""
        if not path.exists():
            return
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

    @classmethod
    def from_env(cls) -> "AppConfig":
        cls._load_dotenv()

        password_hash = os.environ.get("SALAM_ACCESS_PASSWORD_HASH", "")
        plain_password = os.environ.get("SALAM_ACCESS_PASSWORD")
        if not password_hash and plain_password:
            log.warning(
                "SALAM_ACCESS_PASSWORD is set in plaintext; prefer SALAM_ACCESS_PASSWORD_HASH "
                "(sha256 hex digest) instead."
            )
            password_hash = hashlib.sha256(plain_password.encode("utf-8")).hexdigest()

        return cls(
            ftp_host=os.environ.get("SALAM_FTP_HOST", ""),
            ftp_user=os.environ.get("SALAM_FTP_USER", ""),
            ftp_pass=os.environ.get("SALAM_FTP_PASS", ""),
            ftp_journal_path=os.environ.get("SALAM_FTP_JOURNAL_PATH", "/www/Journal.mp3"),
            ftp_horoscope_path=os.environ.get("SALAM_FTP_HOROSCOPE_PATH", "/www/horoscopes.mp3"),
            ftp_sante_path=os.environ.get("SALAM_FTP_SANTE_PATH", "/www/conseil_sante.mp3"),
            local_journal=Path(os.environ.get("SALAM_LOCAL_JOURNAL", "Journal.mp3")),
            local_horoscope=Path(os.environ.get("SALAM_LOCAL_HOROSCOPE", "horoscopes.mp3")),
            local_sante=Path(os.environ.get("SALAM_LOCAL_SANTE", "conseil_sante.mp3")),
            access_password_hash=password_hash,
            zeno_admin_password=os.environ.get("SALAM_ZENO_ADMIN_PASSWORD", ""),
            zeno_mount=os.environ.get("SALAM_ZENO_MOUNT", ""),
            now_playing_webhook_url=os.environ.get(
                "SALAM_NOWPLAYING_WEBHOOK_URL", "https://salamradiodakar.com/now_playing.php"
            ),
            google_meet_url=os.environ.get("SALAM_GOOGLE_MEET_URL", "https://meet.google.com/abc-defg-hij"),
            website_url=os.environ.get("SALAM_WEBSITE_URL", "https://salamradiodakar.com"),
            logo_path=Path(os.environ.get("SALAM_LOGO_PATH", "logo_salam.png")),
            config_file=Path(os.environ.get("SALAM_CONFIG_FILE", "salam_config.json")),
            clock_dir=Path(os.environ.get("SALAM_CLOCK_DIR", "horloge")),
            sfx_dir=Path(os.environ.get("SALAM_SFX_DIR", "sfx")),
        )

    def verify_password(self, attempt: str) -> bool:
        if not self.access_password_hash:
            log.error("No access password configured (SALAM_ACCESS_PASSWORD_HASH) — denying login.")
            return False
        attempt_hash = hashlib.sha256(attempt.encode("utf-8")).hexdigest()
        return hmac.compare_digest(attempt_hash, self.access_password_hash)


# ══════════════════════════════════════════
#  PALETTE DE COULEURS (SALAM RADIO)
# ══════════════════════════════════════════
class Palette:
    BG = "#F8F6F0"
    PANEL = "#FFFFFF"
    BG2 = "#EBE5DF"
    BG3 = "#E0DADB"
    BORDER = "#D1C9BE"
    ACCENT = "#D12C65"
    NAVY = "#262E5C"
    TEXT = "#1A1D36"
    TEXT_DIM = "#5D6385"
    GREEN = "#27AE60"
    RED = "#E74C3C"
    ORANGE = "#F39C12"


HTTP_TIMEOUT = 6  # seconds; keeps background network calls from hanging a thread forever
SCHEDULED_ACTIONS = ["▶ PLAY", "⏹ STOP", "⏭ SUIVANT", "🌐 WEBHOOK (n8n)"] + [
    f"🎙 JINGLE {i + 1}" for i in range(6)
]


# ══════════════════════════════════════════
#  AUDIO ENGINE
# ══════════════════════════════════════════
class AudioEngine:
    """Thin, testable wrapper around pygame.mixer."""

    CHANNEL_CLOCK = 5
    CHANNEL_SFX = 6

    def __init__(self) -> None:
        pygame.mixer.init()
        self.volume = 0.85

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self.volume)

    def load(self, path: str) -> None:
        pygame.mixer.music.load(path)

    def play(self) -> None:
        pygame.mixer.music.set_volume(self.volume)
        pygame.mixer.music.play()

    def pause(self) -> None:
        pygame.mixer.music.pause()

    def unpause(self) -> None:
        pygame.mixer.music.unpause()

    def stop(self) -> None:
        pygame.mixer.music.stop()

    def is_busy(self) -> bool:
        return pygame.mixer.music.get_busy()

    def position_ms(self) -> int:
        return pygame.mixer.music.get_pos()

    def fade_music_volume_to(self, target_ratio: float, steps: int = 8, step_delay: float = 0.04) -> None:
        """Linearly ramps the *music* channel volume toward volume * target_ratio."""
        current = pygame.mixer.music.get_volume()
        target = self.volume * target_ratio
        if steps <= 0:
            pygame.mixer.music.set_volume(target)
            return
        delta = (target - current) / steps
        for _ in range(steps):
            current += delta
            pygame.mixer.music.set_volume(max(0.0, current))
            time.sleep(step_delay)

    def play_on_channel(self, channel_id: int, path: str) -> pygame.mixer.Channel:
        channel = pygame.mixer.Channel(channel_id)
        sound = pygame.mixer.Sound(path)
        sound.set_volume(self.volume)
        channel.play(sound)
        return channel

    @staticmethod
    def estimate_duration_seconds(path: str) -> int:
        if MP3 is not None:
            try:
                return max(1, int(MP3(path).info.length))
            except Exception:
                pass
        try:
            # Fallback heuristic: assumes ~128kbps CBR; inaccurate for VBR files.
            return max(10, int(os.path.getsize(path) / 128000 * 8))
        except OSError:
            return 10


# ══════════════════════════════════════════
#  FTP CHRONICLE FETCHER
# ══════════════════════════════════════════
class FtpChronicleFetcher:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def fetch(self, remote_path: str, local_path: Path) -> bool:
        if not self.config.ftp_host:
            log.error("FTP host not configured; cannot fetch %s", remote_path)
            return False
        try:
            with FTP(timeout=15) as ftp:
                ftp.connect(self.config.ftp_host)
                ftp.login(user=self.config.ftp_user, passwd=self.config.ftp_pass)
                with open(local_path, "wb") as f:
                    ftp.retrbinary(f"RETR {remote_path}", f.write)
            return True
        except (*FTP_ERRORS, OSError) as exc:
            log.error("FTP fetch failed for %s: %s", remote_path, exc)
            return False


# ══════════════════════════════════════════
#  METADATA / WEBHOOK PUBLISHER
# ══════════════════════════════════════════
class MetadataPublisher:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def publish_now_playing(self, title: str, on_done: Callable[[str], None] | None = None) -> None:
        threading.Thread(target=self._publish_worker, args=(title, on_done), daemon=True).start()

    def _publish_worker(self, title: str, on_done: Callable[[str], None] | None) -> None:
        if self.config.zeno_admin_password and self.config.zeno_mount:
            try:
                encoded_title = urllib.parse.quote(title)
                url = (
                    "http://stream.zeno.fm:80/admin/metadata"
                    f"?pass={self.config.zeno_admin_password}&mode=updinfo"
                    f"&mount={self.config.zeno_mount}&song={encoded_title}"
                )
                urllib.request.urlopen(url, timeout=HTTP_TIMEOUT)
                if on_done:
                    on_done(f"Zeno API maj: {title[:15]}...")
            except (urllib.error.URLError, OSError) as exc:
                log.warning("Zeno metadata update failed: %s", exc)

        try:
            payload = json.dumps({"status": "playing", "titre": title}).encode("utf-8")
            request = urllib.request.Request(
                self.config.now_playing_webhook_url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(request, timeout=HTTP_TIMEOUT)
        except (urllib.error.URLError, OSError) as exc:
            log.warning("Now-playing webhook failed: %s", exc)

    def trigger_webhook_event(self, event_name: str) -> None:
        def worker() -> None:
            try:
                payload = json.dumps({"status": event_name}).encode("utf-8")
                request = urllib.request.Request(
                    self.config.now_playing_webhook_url,
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                urllib.request.urlopen(request, timeout=HTTP_TIMEOUT)
            except (urllib.error.URLError, OSError) as exc:
                log.warning("Scheduled webhook trigger failed: %s", exc)

        threading.Thread(target=worker, daemon=True).start()


# ══════════════════════════════════════════
#  GENERIC TIME-BASED EVENT SCHEDULER
# ══════════════════════════════════════════
class EventScheduler:
    """Polls the clock once a second and dispatches events whose HH:MM matches now."""

    def __init__(self, stop_event: threading.Event) -> None:
        self._stop_event = stop_event
        self.events: list[dict] = []

    def run(self, dispatch: Callable[[dict], None]) -> None:
        last_fired_minute = ""
        while not self._stop_event.is_set():
            now = time.localtime()
            current_minute = f"{now.tm_hour:02d}:{now.tm_min:02d}"
            if current_minute != last_fired_minute:
                for event in self.events:
                    if event["time"] == current_minute:
                        dispatch(event)
                last_fired_minute = current_minute
            self._stop_event.wait(10)


# ══════════════════════════════════════════
#  MAIN APPLICATION
# ══════════════════════════════════════════
class SalamAutomationStudio:
    def __init__(self, root: tk.Tk, config: AppConfig) -> None:
        self.root = root
        self.config = config
        self.root.title("SALAM RADIO AUTOMATION STUDIO v5.0 - BROADCAST EDITION")
        self.root.geometry("1100x720")
        self.root.configure(bg=Palette.BG)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.audio = AudioEngine()
        self.ftp = FtpChronicleFetcher(config)
        self.metadata = MetadataPublisher(config)
        self.scheduler = EventScheduler(threading.Event())
        self._stop_event = threading.Event()

        self.automation_active = False
        self.is_playing = False
        self.auto_dj_active = False
        self.random_active = False
        self.crossfade_en_cours = False
        self.auto_annonce_active = False
        self.annonce_en_cours = False
        self.playing_scheduled_segment = False  # replaces the old "AUTOMATIQUE" title sniffing

        self.playlist: list[str] = []
        self.current_track_index = -1
        self.current_track_duration = 0
        self.jingles_paths: dict[int, str] = {}
        self.jingles_buttons: list[tk.Button] = []

        self.logo_img = None

        self.setup_styles()
        self.load_local_config()
        self.build_main_interface()
        self.refresh_playlist_view()
        self.start_clock_thread()
        self.start_vu_meter_loop()
        self.start_scheduler_loop()

        self.root.bind("<F1>", lambda e: self.play_sfx(self.config.sfx_dir / "applaudissements.mp3"))
        self.root.bind("<F2>", lambda e: self.play_sfx(self.config.sfx_dir / "rire.mp3"))
        self.root.bind("<F3>", lambda e: self.play_sfx(self.config.sfx_dir / "airhorn.mp3"))
        self.root.bind("<F4>", lambda e: self.play_sfx(self.config.sfx_dir / "bed_info.mp3"))

        self.build_login_overlay()

    def setup_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook", background=Palette.BG, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=Palette.BG2,
            foreground=Palette.NAVY,
            borderwidth=1,
            font=("Rajdhani", 9, "bold"),
            padding=[10, 5],
        )
        style.map("TNotebook.Tab", background=[("selected", Palette.PANEL)], foreground=[("selected", Palette.ACCENT)])
        style.configure("TCombobox", fieldbackground=Palette.PANEL, background=Palette.BG2, foreground=Palette.TEXT)

    # ══════════════════════════════════════════
    #  PERSISTENCE & LOGIN
    # ══════════════════════════════════════════
    def save_local_config(self) -> None:
        payload = {"jingles": self.jingles_paths, "events": self.scheduler.events, "playlist": self.playlist}
        try:
            self.config.config_file.write_text(json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8")
        except OSError as exc:
            log.error("Could not save local config: %s", exc)

    def load_local_config(self) -> None:
        if not self.config.config_file.exists():
            return
        try:
            data = json.loads(self.config.config_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            log.error("Could not load local config: %s", exc)
            return
        self.jingles_paths = {int(k): v for k, v in data.get("jingles", {}).items()}
        self.scheduler.events = data.get("events", [])
        self.playlist = data.get("playlist", [])

    def build_login_overlay(self) -> None:
        self.login_frame = tk.Frame(self.root, bg=Palette.BG)
        self.login_frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        box = tk.Frame(self.login_frame, bg=Palette.PANEL, highlightbackground=Palette.BORDER, highlightthickness=1)
        box.place(relx=0.5, rely=0.5, anchor="center", width=360, height=280)
        tk.Label(box, text="SALAM RADIO DAKAR", font=("Orbitron", 16, "bold"), fg=Palette.ACCENT, bg=Palette.PANEL).pack(
            pady=(30, 2)
        )
        tk.Label(box, text="STUDIO SÉCURISÉ V5.0", font=("Rajdhani", 9), fg=Palette.NAVY, bg=Palette.PANEL).pack(
            pady=(0, 25)
        )
        self.pwd_entry = tk.Entry(
            box,
            show="*",
            bg=Palette.BG,
            fg=Palette.TEXT,
            insertbackground=Palette.ACCENT,
            bd=1,
            relief="solid",
            font=("Rajdhani", 12),
            justify="center",
        )
        self.pwd_entry.pack(pady=10, ipady=8, fill="x", padx=30)
        self.pwd_entry.focus_set()
        self.pwd_entry.bind("<Return>", lambda e: self.check_login())
        tk.Button(
            box,
            text="DÉVERROUILLER",
            font=("Orbitron", 10, "bold"),
            bg=Palette.BG2,
            fg=Palette.NAVY,
            bd=1,
            relief="solid",
            command=self.check_login,
            cursor="hand2",
        ).pack(pady=15, ipady=5, fill="x", padx=30)
        self.lbl_login_err = tk.Label(
            box, text="MOT DE PASSE INCORRECT", font=("Rajdhani", 10, "bold"), fg=Palette.RED, bg=Palette.PANEL
        )
        self.lbl_login_err.pack_forget()

    def check_login(self) -> None:
        if self.config.verify_password(self.pwd_entry.get()):
            self.login_frame.destroy()
            self.root.after(100, self.activate_automation)
        else:
            self.lbl_login_err.pack(pady=5)
            self.root.after(2000, lambda: self.lbl_login_err.pack_forget())

    def activate_automation(self) -> None:
        self.automation_active = True
        self.btn_toggle_auto.config(text="ARRÊTER L'AUTOMATION", fg=Palette.RED)
        self.btn_force_diff.config(state="normal")
        self.log_auto("Actif. En attente d'événements...")
        self.log_sys("Automation Plannifiée Globale Active")
        threading.Thread(target=self.hourly_automation_loop, daemon=True).start()

    # ══════════════════════════════════════════
    #  UI BUILD (unchanged layout, cleaned wiring)
    # ══════════════════════════════════════════
    def build_main_interface(self) -> None:
        self.header = tk.Frame(
            self.root, bg=Palette.PANEL, height=80, highlightbackground=Palette.BORDER, highlightthickness=1
        )
        self.header.pack(fill="x", side="top")
        self.header.pack_propagate(False)

        lbl_logo = tk.Label(self.header, bg=Palette.PANEL)
        lbl_logo.pack(side="left", padx=(15, 5))
        try:
            img = Image.open(self.config.logo_path)
            img = img.resize((60, 60), Image.Resampling.LANCZOS)
            self.logo_img = ImageTk.PhotoImage(img)
            lbl_logo.config(image=self.logo_img)
        except (OSError, FileNotFoundError):
            lbl_logo.config(text="[LOGO]", font=("Orbitron", 12, "bold"), fg=Palette.ACCENT)

        title_frame = tk.Frame(self.header, bg=Palette.PANEL)
        title_frame.pack(side="left", padx=5, pady=15)
        tk.Label(
            title_frame, text="SALAM RADIO DAKAR", font=("Orbitron", 16, "bold"), fg=Palette.NAVY, bg=Palette.PANEL
        ).pack(anchor="w")
        tk.Label(
            title_frame,
            text="AUTOMATION STUDIO v5.0 — BROADCAST EDITION",
            font=("Rajdhani", 9),
            fg=Palette.TEXT_DIM,
            bg=Palette.PANEL,
        ).pack(anchor="w")

        self.clock_frame = tk.Frame(self.header, bg=Palette.PANEL)
        self.clock_frame.pack(side="left", expand=True, anchor="center")
        self.lbl_clock = tk.Label(
            self.clock_frame, text="00:00:00", font=("Orbitron", 22, "bold"), fg=Palette.NAVY, bg=Palette.PANEL
        )
        self.lbl_clock.pack()
        self.lbl_date = tk.Label(
            self.clock_frame, text="", font=("Rajdhani", 9, "bold"), fg=Palette.ACCENT, bg=Palette.PANEL
        )
        self.lbl_date.pack()

        self.btn_on_air = tk.Button(
            self.header,
            text="OFF AIR",
            font=("Orbitron", 9, "bold"),
            bg=Palette.BG2,
            fg=Palette.NAVY,
            bd=1,
            relief="solid",
            padx=15,
            command=self.toggle_on_air,
        )
        self.btn_on_air.pack(side="right", padx=20, pady=20)

        self.main_container = tk.Frame(self.root, bg=Palette.BG)
        self.main_container.pack(fill="both", expand=True, side="top", padx=10, pady=10)

        self.left_panel = tk.Frame(
            self.main_container, bg=Palette.PANEL, width=310, highlightbackground=Palette.BORDER, highlightthickness=1
        )
        self.left_panel.pack(side="left", fill="both", expand=True, padx=(0, 5))
        self.left_panel.pack_propagate(False)
        self.build_left_panel()

        self.center_panel = tk.Frame(
            self.main_container, bg=Palette.PANEL, width=380, highlightbackground=Palette.BORDER, highlightthickness=1
        )
        self.center_panel.pack(side="left", fill="both", expand=True, padx=5)
        self.center_panel.pack_propagate(False)
        self.build_center_panel()

        self.right_panel = tk.Frame(
            self.main_container, bg=Palette.PANEL, width=360, highlightbackground=Palette.BORDER, highlightthickness=1
        )
        self.right_panel.pack(side="left", fill="both", expand=True, padx=(5, 0))
        self.right_panel.pack_propagate(False)
        self.build_right_panel()

        self.build_bottom_bar()

    def build_left_panel(self) -> None:
        ph = tk.Frame(self.left_panel, bg=Palette.BG2, height=35, highlightbackground=Palette.BORDER, highlightthickness=1)
        ph.pack(fill="x")
        ph.pack_propagate(False)
        tk.Label(ph, text="▶ AUTOMATION GLOBALE", font=("Orbitron", 9, "bold"), fg=Palette.NAVY, bg=Palette.BG2).pack(
            side="left", padx=10, pady=8
        )

        status_box = tk.Frame(self.left_panel, bg=Palette.BG, highlightbackground=Palette.BORDER, highlightthickness=1)
        status_box.pack(fill="x", padx=15, pady=15)
        tk.Label(status_box, text="PLANNING CHRONIQUES :", font=("Rajdhani", 9, "bold"), fg=Palette.NAVY, bg=Palette.BG).pack(
            anchor="w", padx=10, pady=(10, 0)
        )
        tk.Label(
            status_box,
            text="• 07h/10h05 -> 🔮 Horoscope\n• 08h/09h05 -> 🍏 Santé\n• Heures Piles -> 📻 Journal",
            font=("Share Tech Mono", 9),
            fg=Palette.TEXT_DIM,
            bg=Palette.BG,
            justify="left",
        ).pack(anchor="w", padx=10, pady=(5, 10))

        self.lbl_auto_status = tk.Label(
            self.left_panel, text="Statut : Automation inactive", font=("Rajdhani", 11, "bold"), fg=Palette.NAVY, bg=Palette.PANEL
        )
        self.lbl_auto_status.pack(pady=10)

        self.btn_toggle_auto = tk.Button(
            self.left_panel,
            text="DÉMARRER L'AUTOMATION",
            font=("Orbitron", 8, "bold"),
            bg=Palette.BG2,
            fg=Palette.NAVY,
            bd=1,
            relief="solid",
            command=self.toggle_automation,
        )
        self.btn_toggle_auto.pack(fill="x", padx=25, pady=8, ipady=6)

        self.btn_force_diff = tk.Button(
            self.left_panel,
            text="FORCER JOURNAL",
            font=("Orbitron", 8, "bold"),
            bg=Palette.BG2,
            fg=Palette.NAVY,
            bd=1,
            relief="solid",
            command=self.force_journal_broadcast,
            state="disabled",
        )
        self.btn_force_diff.pack(fill="x", padx=25, pady=8, ipady=6)

        tk.Frame(self.left_panel, bg=Palette.BORDER, height=1).pack(fill="x", padx=15, pady=15)

        meet_box = tk.Frame(self.left_panel, bg=Palette.BG, highlightbackground=Palette.BORDER, highlightthickness=1)
        meet_box.pack(fill="x", padx=15, pady=5)
        tk.Label(meet_box, text="🎙️ INTERVENTIONS EXTERNES", font=("Orbitron", 8, "bold"), fg=Palette.ACCENT, bg=Palette.BG).pack(
            pady=(10, 5)
        )
        tk.Label(meet_box, text="Connectez-vous avec vos invités", font=("Rajdhani", 9), fg=Palette.TEXT_DIM, bg=Palette.BG).pack()
        tk.Button(
            meet_box,
            text="🎥 OUVRIR GOOGLE MEET",
            font=("Rajdhani", 9, "bold"),
            bg=Palette.NAVY,
            fg="white",
            bd=0,
            cursor="hand2",
            command=lambda: webbrowser.open(self.config.google_meet_url),
        ).pack(fill="x", padx=15, pady=15, ipady=4)

    def build_center_panel(self) -> None:
        ph = tk.Frame(self.center_panel, bg=Palette.BG2, height=35, highlightbackground=Palette.BORDER, highlightthickness=1)
        ph.pack(fill="x")
        ph.pack_propagate(False)
        tk.Label(ph, text="◉ LECTEUR STUDIO", font=("Orbitron", 9, "bold"), fg=Palette.NAVY, bg=Palette.BG2).pack(
            side="left", padx=10, pady=8
        )

        np_sec = tk.Frame(self.center_panel, bg=Palette.BG, height=110, highlightbackground=Palette.BORDER, highlightthickness=1)
        np_sec.pack(fill="x", padx=15, pady=15)
        np_sec.pack_propagate(False)

        cover_canvas = tk.Canvas(np_sec, width=54, height=54, bg=Palette.PANEL, highlightthickness=1, highlightbackground=Palette.BORDER)
        cover_canvas.place(x=12, y=18)
        cover_canvas.create_rectangle(12, 12, 42, 42, outline=Palette.ACCENT, width=1)

        self.lbl_track_title = tk.Label(np_sec, text="EN ATTENTE...", font=("Rajdhani", 12, "bold"), fg=Palette.NAVY, bg=Palette.BG, anchor="w")
        self.lbl_track_title.place(x=80, y=14, width=280)
        self.lbl_track_artist = tk.Label(np_sec, text="Aucune piste chargée", font=("Rajdhani", 9), fg=Palette.TEXT_DIM, bg=Palette.BG, anchor="w")
        self.lbl_track_artist.place(x=80, y=36, width=280)
        self.lbl_track_next = tk.Label(np_sec, text="SUIVANT: —", font=("Rajdhani", 9, "bold"), fg=Palette.ACCENT, bg=Palette.BG, anchor="w")
        self.lbl_track_next.place(x=80, y=62, width=280)

        prog_sec = tk.Frame(self.center_panel, bg=Palette.PANEL)
        prog_sec.pack(fill="x", padx=15, pady=(5, 0))
        self.lbl_time_el = tk.Label(prog_sec, text="00:00", font=("Share Tech Mono", 11), fg=Palette.NAVY, bg=Palette.PANEL)
        self.lbl_time_el.pack(side="left")
        self.lbl_time_rem = tk.Label(prog_sec, text="-00:00", font=("Share Tech Mono", 11), fg=Palette.TEXT_DIM, bg=Palette.PANEL)
        self.lbl_time_rem.pack(side="right")

        clock_ctrl_frame = tk.Frame(self.center_panel, bg=Palette.PANEL)
        clock_ctrl_frame.pack(fill="x", padx=15, pady=2)
        tk.Button(
            clock_ctrl_frame,
            text="🎙️ HEURE",
            font=("Orbitron", 8, "bold"),
            bg=Palette.BG2,
            fg=Palette.NAVY,
            bd=1,
            relief="solid",
            command=self.trigger_manual_time_announcement,
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.btn_auto_clock = tk.Button(
            clock_ctrl_frame,
            text="AUTO: OFF",
            font=("Orbitron", 7, "bold"),
            bg=Palette.BG2,
            fg=Palette.TEXT_DIM,
            bd=1,
            relief="solid",
            command=self.toggle_auto_announcement,
            width=12,
        )
        self.btn_auto_clock.pack(side="right", padx=(4, 0))

        pbar_bg = tk.Frame(self.center_panel, bg=Palette.BG2, height=6)
        pbar_bg.pack(fill="x", padx=15, pady=4)
        self.pbar_fill = tk.Frame(pbar_bg, bg=Palette.ACCENT, width=0, height=6)
        self.pbar_fill.place(x=0, y=0)

        self.vu_canvas = tk.Canvas(self.center_panel, width=320, height=18, bg=Palette.PANEL, highlightthickness=1, highlightbackground=Palette.BORDER)
        self.vu_canvas.pack(fill="x", padx=15, pady=5)

        adj_sec = tk.Frame(self.center_panel, bg=Palette.PANEL)
        adj_sec.pack(fill="x", padx=15, pady=2)
        self.btn_autodj = tk.Button(adj_sec, text="AUTO-DJ: OFF", font=("Orbitron", 8, "bold"), bg=Palette.BG2, fg=Palette.TEXT_DIM, bd=1, command=self.toggle_auto_dj, width=14)
        self.btn_autodj.pack(side="left", padx=3)
        self.btn_random = tk.Button(adj_sec, text="ALÉA: OFF", font=("Orbitron", 8, "bold"), bg=Palette.BG2, fg=Palette.TEXT_DIM, bd=1, command=self.toggle_random_mode, width=14)
        self.btn_random.pack(side="left", padx=3)

        trans_sec = tk.Frame(self.center_panel, bg=Palette.PANEL)
        trans_sec.pack(pady=4)
        tk.Button(trans_sec, text="⏮", font=("Helvetica", 11), bg=Palette.BG, fg=Palette.NAVY, bd=1, command=self.previous_track).pack(side="left", padx=3)
        self.btn_play = tk.Button(trans_sec, text="▶", font=("Helvetica", 12, "bold"), bg=Palette.BG, fg=Palette.GREEN, bd=1, width=5, command=self.toggle_play_manual)
        self.btn_play.pack(side="left", padx=3)
        tk.Button(trans_sec, text="⏹", font=("Helvetica", 11), bg=Palette.BG, fg=Palette.RED, bd=1, command=self.stop_audio_manual).pack(side="left", padx=3)
        tk.Button(trans_sec, text="⏭", font=("Helvetica", 11), bg=Palette.BG, fg=Palette.NAVY, bd=1, command=self.next_track).pack(side="left", padx=3)

        mix_sec = tk.Frame(self.center_panel, bg=Palette.PANEL)
        mix_sec.pack(fill="x", padx=20, pady=2)
        tk.Label(mix_sec, text="MASTER", font=("Orbitron", 7), fg=Palette.TEXT_DIM, bg=Palette.PANEL).pack(side="left", padx=5)
        self.vol_scale = tk.Scale(mix_sec, from_=0, to=100, orient="horizontal", bg=Palette.PANEL, fg=Palette.ACCENT, highlightthickness=0, troughcolor=Palette.BG2, command=self.update_volume)
        self.vol_scale.set(int(self.audio.volume * 100))
        self.vol_scale.pack(side="left", fill="x", expand=True, padx=10)

        tk.Frame(self.center_panel, bg=Palette.BORDER, height=1).pack(fill="x", padx=15, pady=10)
        web_box = tk.Frame(self.center_panel, bg=Palette.BG, highlightbackground=Palette.BORDER, highlightthickness=1)
        web_box.pack(fill="x", padx=15, pady=5)
        tk.Label(web_box, text="🌐 PORTAIL D'INFORMATION", font=("Orbitron", 8, "bold"), fg=Palette.NAVY, bg=Palette.BG).pack(pady=(10, 5))
        tk.Button(
            web_box,
            text="SUIVRE L'ACTUALITÉ SUR LE SITE",
            font=("Rajdhani", 9, "bold"),
            bg=Palette.ACCENT,
            fg="white",
            bd=0,
            cursor="hand2",
            command=lambda: webbrowser.open(self.config.website_url),
        ).pack(fill="x", padx=15, pady=10, ipady=4)

    def build_right_panel(self) -> None:
        self.notebook = ttk.Notebook(self.right_panel)
        self.notebook.pack(fill="both", expand=True)

        self.tab_sched = tk.Frame(self.notebook, bg=Palette.PANEL)
        self.notebook.add(self.tab_sched, text="PLAYLIST")
        toolbar = tk.Frame(self.tab_sched, bg=Palette.BG2, height=32)
        toolbar.pack(fill="x")
        tk.Button(toolbar, text="+ MULTI-MP3", font=("Rajdhani", 8, "bold"), bg=Palette.PANEL, fg=Palette.NAVY, bd=1, command=self.add_playlist_files).pack(side="left", padx=5, pady=4)
        tk.Button(toolbar, text="🗑 VIDER TOUT", font=("Rajdhani", 8, "bold"), bg=Palette.PANEL, fg=Palette.RED, bd=1, command=self.clear_playlist).pack(side="left", padx=2, pady=4)
        self.pl_listbox = tk.Listbox(
            self.tab_sched, bg=Palette.PANEL, fg=Palette.TEXT, bd=0, highlightbackground=Palette.BORDER,
            font=("Share Tech Mono", 10), selectbackground=Palette.BG2, selectforeground=Palette.ACCENT,
        )
        self.pl_listbox.pack(fill="both", expand=True, padx=10, pady=10)
        self.pl_listbox.bind("<Double-Button-1>", self.on_playlist_double_click)
        self.pl_listbox.bind("<Delete>", lambda e: self.remove_selected_track())
        self.pl_menu = tk.Menu(self.pl_listbox, tearoff=0, bg=Palette.PANEL, fg=Palette.TEXT)
        self.pl_menu.add_command(label="❌ Retirer cette piste", command=self.remove_selected_track)
        self.pl_listbox.bind("<Button-3>", self.show_playlist_context_menu)

        self.tab_jingles = tk.Frame(self.notebook, bg=Palette.PANEL)
        self.notebook.add(self.tab_jingles, text="JINGLES")
        ph_j = tk.Frame(self.tab_jingles, bg=Palette.BG2, height=25)
        ph_j.pack(fill="x")
        tk.Label(ph_j, text="🎙 PADS JINGLES", font=("Orbitron", 7, "bold"), fg=Palette.NAVY, bg=Palette.BG2).pack(side="left", padx=5, pady=5)
        grid_frame = tk.Frame(self.tab_jingles, bg=Palette.PANEL)
        grid_frame.pack(fill="both", expand=True, padx=10, pady=10)
        jingle_colors = [Palette.NAVY, Palette.ACCENT, Palette.ORANGE, Palette.GREEN, "#bb44ff", "#ffd600"]
        for i in range(6):
            btn_text = f"PAD {i + 1}\n[Vide]"
            if i in self.jingles_paths:
                btn_text = f"PAD {i + 1}\n{os.path.basename(self.jingles_paths[i])[:10]}.."
            btn_pad = tk.Button(grid_frame, text=btn_text, font=("Rajdhani", 9, "bold"), bg=Palette.BG, fg=jingle_colors[i], bd=1, relief="solid")
            btn_pad.grid(row=i // 2, column=i % 2, sticky="nsew", padx=4, pady=4)
            btn_pad.bind("<Button-1>", lambda event, idx=i: self.play_jingle(idx))
            btn_pad.bind("<Button-3>", lambda event, idx=i: self.assign_jingle(idx))
            grid_frame.rowconfigure(i // 2, weight=1)
            grid_frame.columnconfigure(i % 2, weight=1)
            self.jingles_buttons.append(btn_pad)

        self.tab_scheduler = tk.Frame(self.notebook, bg=Palette.PANEL)
        self.notebook.add(self.tab_scheduler, text="SCHEDULER")
        sch_top = tk.Frame(self.tab_scheduler, bg=Palette.BG2, height=25)
        sch_top.pack(fill="x")
        tk.Label(sch_top, text="⏰ ÉVÉNEMENTS HORAIRES", font=("Orbitron", 7, "bold"), fg=Palette.NAVY, bg=Palette.BG2).pack(side="left", padx=5, pady=5)
        form_frame = ttk.Frame(self.tab_scheduler, padding=5)
        form_frame.pack(fill="x", padx=5, pady=5)
        tk.Label(form_frame, text="Heure (HH:MM)", font=("Rajdhani", 8), bg=Palette.PANEL, fg=Palette.TEXT_DIM).grid(row=0, column=0, padx=2, sticky="w")
        self.ent_sch_time = tk.Entry(form_frame, bg=Palette.BG, fg=Palette.TEXT, width=8, bd=1, justify="center")
        self.ent_sch_time.insert(0, "12:00")
        self.ent_sch_time.grid(row=1, column=0, padx=2, pady=2)
        tk.Label(form_frame, text="Action", font=("Rajdhani", 8), bg=Palette.PANEL, fg=Palette.TEXT_DIM).grid(row=0, column=1, padx=2, sticky="w")
        self.combo_sch_act = ttk.Combobox(form_frame, values=SCHEDULED_ACTIONS, width=15, state="readonly")
        self.combo_sch_act.set(SCHEDULED_ACTIONS[0])
        self.combo_sch_act.grid(row=1, column=1, padx=2, pady=2)
        tk.Button(form_frame, text="+ INJECTER", font=("Rajdhani", 8, "bold"), bg=Palette.BG2, fg=Palette.NAVY, command=self.add_scheduled_event).grid(row=3, column=0, columnspan=2, pady=5, sticky="ew")
        list_frame = tk.Frame(self.tab_scheduler, bg=Palette.PANEL)
        list_frame.pack(fill="both", expand=True, padx=5, pady=5)
        self.sch_listbox = tk.Listbox(list_frame, bg=Palette.BG, fg=Palette.TEXT, bd=0, font=("Share Tech Mono", 9))
        self.sch_listbox.pack(fill="both", expand=True, side="left")
        tk.Button(list_frame, text="✕", font=("Helvetica", 9), bg=Palette.BG2, fg=Palette.RED, bd=1, command=self.remove_scheduled_event).pack(side="left", fill="y", padx=2)
        self.refresh_scheduler_view()

    def build_bottom_bar(self) -> None:
        ticker_wrap = tk.Frame(self.root, bg=Palette.NAVY, height=24, highlightbackground=Palette.BORDER, highlightthickness=1)
        ticker_wrap.pack(fill="x", side="top")
        ticker_wrap.pack_propagate(False)
        tk.Label(
            ticker_wrap,
            text="⚡ SYSTEM CAPABILITIES v5.0: Now Playing Metadata API // SFX Hotkeys Enabled [F1-F4].",
            font=("Share Tech Mono", 9), fg=Palette.ACCENT, bg=Palette.NAVY,
        ).pack(side="left", padx=10)

        self.sbar = tk.Frame(self.root, bg=Palette.BG2, height=26, highlightbackground=Palette.BORDER, highlightthickness=1)
        self.sbar.pack(fill="x", side="bottom")
        self.sbar.pack_propagate(False)
        self.lbl_sys_msg = tk.Label(self.sbar, text="⏳ PRÊT À DIFFUSER", font=("Share Tech Mono", 9), fg=Palette.GREEN, bg=Palette.BG2)
        self.lbl_sys_msg.pack(side="left", padx=15)

    # ══════════════════════════════════════════
    #  METADATA / SFX
    # ══════════════════════════════════════════
    def broadcast_now_playing(self, title: str) -> None:
        self.metadata.publish_now_playing(title, on_done=lambda msg: self.root.after(0, self.log_sys, msg))

    def play_sfx(self, path: Path) -> None:
        if path.exists():
            try:
                self.audio.play_on_channel(AudioEngine.CHANNEL_SFX, str(path))
                self.log_sys(f"SFX déclenché: {path.name}")
            except pygame.error as exc:
                log.error("SFX playback error for %s: %s", path, exc)

    # ══════════════════════════════════════════
    #  SCHEDULER
    # ══════════════════════════════════════════
    def add_scheduled_event(self) -> None:
        t = self.ent_sch_time.get().strip()
        action = self.combo_sch_act.get()
        if len(t) != 5 or ":" not in t:
            messagebox.showwarning("Format", "Format d'heure: HH:MM")
            return
        try:
            hh, mm = t.split(":")
            if not (0 <= int(hh) <= 23 and 0 <= int(mm) <= 59):
                raise ValueError
        except ValueError:
            messagebox.showwarning("Format", "Heure invalide.")
            return
        self.scheduler.events.append({"time": t, "action": action})
        self.scheduler.events.sort(key=lambda x: x["time"])
        self.save_local_config()
        self.refresh_scheduler_view()

    def remove_scheduled_event(self) -> None:
        sel = self.sch_listbox.curselection()
        if sel:
            self.scheduler.events.pop(sel[0])
            self.save_local_config()
            self.refresh_scheduler_view()

    def refresh_scheduler_view(self) -> None:
        self.sch_listbox.delete(0, tk.END)
        for e in self.scheduler.events:
            self.sch_listbox.insert(tk.END, f" ⏰ {e['time']} ── {e['action']}")

    def start_scheduler_loop(self) -> None:
        threading.Thread(target=self.scheduler.run, args=(self.dispatch_scheduled_event,), daemon=True).start()

    def dispatch_scheduled_event(self, event: dict) -> None:
        self.root.after(10, self._execute_scheduled_action, event["action"])

    def _execute_scheduled_action(self, action: str) -> None:
        if action == "▶ PLAY":
            self.toggle_play_manual()
        elif action == "⏹ STOP":
            self.stop_audio_manual()
        elif action == "⏭ SUIVANT":
            self.next_track()
        elif action == "🌐 WEBHOOK (n8n)":
            self.metadata.trigger_webhook_event("scheduled_trigger")
            self.log_sys("Webhook programmé déclenché")
        elif action.startswith("🎙 JINGLE"):
            try:
                index = int(action.rsplit(" ", 1)[-1]) - 1
            except ValueError:
                return
            self.play_jingle(index)

    # ══════════════════════════════════════════
    #  TALKING CLOCK
    # ══════════════════════════════════════════
    def toggle_auto_announcement(self) -> None:
        self.auto_annonce_active = not self.auto_annonce_active
        self.btn_auto_clock.config(
            text="AUTO: ON" if self.auto_annonce_active else "AUTO: OFF",
            fg=Palette.GREEN if self.auto_annonce_active else Palette.TEXT_DIM,
        )

    def trigger_manual_time_announcement(self) -> None:
        if not self.annonce_en_cours:
            threading.Thread(target=self.run_time_announcement, daemon=True).start()

    def run_time_announcement(self) -> None:
        if not self.config.clock_dir.exists():
            log.warning("Clock voice folder %s missing; skipping announcement.", self.config.clock_dir)
            return
        self.annonce_en_cours = True
        now = time.localtime()
        hour, minute = now.tm_hour, now.tm_min
        hour_file = self.config.clock_dir / (f"HRS{hour:02d}_O.mp3" if minute == 0 else f"HRS{hour:02d}.mp3")
        minute_file = self.config.clock_dir / f"MIN{minute:02d}.mp3"

        if self.audio.is_busy():
            self.audio.fade_music_volume_to(0.3)
        try:
            channel = pygame.mixer.Channel(AudioEngine.CHANNEL_CLOCK)
            if hour_file.exists():
                channel.play(pygame.mixer.Sound(str(hour_file)))
                while channel.get_busy():
                    time.sleep(0.1)
            if minute > 0 and minute_file.exists():
                channel.play(pygame.mixer.Sound(str(minute_file)))
                while channel.get_busy():
                    time.sleep(0.1)
        except pygame.error as exc:
            log.error("Talking clock playback error: %s", exc)
        if self.audio.is_busy():
            self.audio.fade_music_volume_to(1.0)
        pygame.mixer.music.set_volume(self.audio.volume)
        self.annonce_en_cours = False

    # ══════════════════════════════════════════
    #  PLAYLIST & PLAYBACK
    # ══════════════════════════════════════════
    def refresh_playlist_view(self) -> None:
        self.pl_listbox.delete(0, tk.END)
        for f in self.playlist:
            self.pl_listbox.insert(tk.END, f" 🎵 {os.path.basename(f)}")
        if self.playlist and self.current_track_index == -1:
            self.load_track(0)

    def add_playlist_files(self) -> None:
        files = filedialog.askopenfilenames(title="Ajouter MP3", filetypes=[("Audio", "*.mp3")])
        if files:
            self.playlist.extend(files)
            self.save_local_config()
            self.refresh_playlist_view()

    def clear_playlist(self) -> None:
        if messagebox.askyesno("Confirmation", "Vider la playlist ?"):
            self.audio.stop()
            self.playlist.clear()
            self.current_track_index = -1
            self.is_playing = False
            self.btn_play.config(text="▶")
            self.save_local_config()
            self.refresh_playlist_view()

    def show_playlist_context_menu(self, event: tk.Event) -> None:
        try:
            self.pl_listbox.select_clear(0, tk.END)
            self.pl_listbox.select_set(self.pl_listbox.nearest(event.y))
            self.pl_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.pl_menu.grab_release()

    def remove_selected_track(self) -> None:
        sel = self.pl_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if idx == self.current_track_index:
            self.audio.stop()
            self.is_playing = False
            self.btn_play.config(text="▶")
            self.current_track_index = -1
        elif idx < self.current_track_index:
            self.current_track_index -= 1
        self.playlist.pop(idx)
        self.save_local_config()
        self.refresh_playlist_view()

    def update_next_track_label(self) -> None:
        if self.random_active and len(self.playlist) > 1:
            self.lbl_track_next.config(text="SUIVANT: [Aléatoire]")
        elif self.current_track_index + 1 < len(self.playlist):
            self.lbl_track_next.config(text=f"SUIVANT: {os.path.basename(self.playlist[self.current_track_index + 1])[:30]}")
        else:
            self.lbl_track_next.config(text="SUIVANT: —")

    def load_track(self, index: int) -> None:
        if not (0 <= index < len(self.playlist)):
            return
        self.current_track_index = index
        path = self.playlist[index]
        track_name = os.path.basename(path).replace(".mp3", "")
        try:
            self.audio.load(path)
        except pygame.error as exc:
            log.error("Could not load track %s: %s", path, exc)
            return
        self.playing_scheduled_segment = False
        self.current_track_duration = AudioEngine.estimate_duration_seconds(path)
        self.lbl_track_title.config(text=track_name)
        self.lbl_track_artist.config(text="Playlist locale")
        self.pbar_fill.config(width=0)
        self.update_next_track_label()
        self.broadcast_now_playing(track_name)

    def track_progress_loop(self) -> None:
        self.crossfade_en_cours = False
        while self.is_playing and self.audio.is_busy():
            pos = self.audio.position_ms()
            if pos == -1:
                break
            elapsed = int(pos / 1000)
            remaining = max(0, self.current_track_duration - elapsed)
            self.root.after(0, self._update_progress_ui, elapsed, remaining)
            if self.auto_dj_active and remaining <= 3 and not self.crossfade_en_cours and not self.playing_scheduled_segment:
                self.crossfade_en_cours = True
                self.root.after(10, self.run_crossfade_transition)
            time.sleep(0.4)

        if not self.audio.is_busy() and self.is_playing:
            if self.playing_scheduled_segment:
                if self.auto_dj_active and self.playlist:
                    self.root.after(500, self.next_track)
                else:
                    self.root.after(0, self.stop_audio_manual)
            elif self.auto_dj_active:
                self.root.after(100, self.next_track)
            else:
                self.root.after(0, self.stop_audio_manual)

    def _update_progress_ui(self, elapsed: int, remaining: int) -> None:
        self.lbl_time_el.config(text=f"{divmod(elapsed, 60)[0]:02d}:{divmod(elapsed, 60)[1]:02d}")
        self.lbl_time_rem.config(text=f"-{divmod(remaining, 60)[0]:02d}:{divmod(remaining, 60)[1]:02d}")
        if self.current_track_duration > 0:
            ratio = min(1.0, elapsed / self.current_track_duration)
            self.pbar_fill.config(width=int(ratio * 350))

    def run_crossfade_transition(self) -> None:
        def fade() -> None:
            if self.is_playing:
                self.audio.fade_music_volume_to(0.0, steps=10, step_delay=0.25)
            if self.is_playing:
                self.root.after(0, self.next_track)
                pygame.mixer.music.set_volume(self.audio.volume)

        threading.Thread(target=fade, daemon=True).start()

    def next_track(self) -> None:
        if not self.playlist:
            return
        if self.random_active:
            idx = random.randint(0, len(self.playlist) - 1)
            if idx == self.current_track_index and len(self.playlist) > 1:
                idx = (idx + 1) % len(self.playlist)
        else:
            idx = self.current_track_index + 1 if self.current_track_index + 1 < len(self.playlist) else 0
        self.load_track(idx)
        self.play_audio()

    def previous_track(self) -> None:
        if self.current_track_index - 1 >= 0:
            self.load_track(self.current_track_index - 1)
            self.play_audio()

    def on_playlist_double_click(self, event: tk.Event) -> None:
        sel = self.pl_listbox.curselection()
        if sel:
            self.load_track(sel[0])
            self.play_audio()

    def toggle_random_mode(self) -> None:
        self.random_active = not self.random_active
        self.btn_random.config(text="ALÉA: ON" if self.random_active else "ALÉA: OFF", fg=Palette.ACCENT if self.random_active else Palette.TEXT_DIM)
        self.update_next_track_label()

    def toggle_auto_dj(self) -> None:
        self.auto_dj_active = not self.auto_dj_active
        self.btn_autodj.config(text="AUTO-DJ: ON" if self.auto_dj_active else "AUTO-DJ: OFF", fg=Palette.GREEN if self.auto_dj_active else Palette.TEXT_DIM)

    def assign_jingle(self, index: int) -> None:
        f = filedialog.askopenfilename(title=f"PAD {index + 1}", filetypes=[("Audio", "*.mp3 *.wav")])
        if f:
            self.jingles_paths[index] = f
            self.jingles_buttons[index].config(text=f"PAD {index + 1}\n{os.path.basename(f)[:10]}..")
            self.save_local_config()

    def play_jingle(self, index: int) -> None:
        path = self.jingles_paths.get(index)
        if not path:
            return
        try:
            self.audio.play_on_channel(AudioEngine.CHANNEL_SFX, path)
        except pygame.error as exc:
            log.error("Jingle playback error for pad %s: %s", index + 1, exc)

    def play_audio(self) -> None:
        if self.current_track_index == -1:
            return
        self.audio.play()
        self.is_playing = True
        self.btn_play.config(text="⏸")
        threading.Thread(target=self.track_progress_loop, daemon=True).start()

    def toggle_play_manual(self) -> None:
        if self.is_playing:
            self.audio.pause()
            self.is_playing = False
            self.btn_play.config(text="▶")
            return
        if self.current_track_index == -1 and self.playlist:
            self.load_track(0)
        if self.audio.is_busy():
            self.audio.unpause()
            self.is_playing = True
            self.btn_play.config(text="⏸")
        else:
            self.play_audio()

    def stop_audio_manual(self) -> None:
        self.audio.stop()
        self.is_playing = False
        self.btn_play.config(text="▶")
        self.pbar_fill.config(width=0)
        self.lbl_time_el.config(text="00:00")

    def start_vu_meter_loop(self) -> None:
        def draw() -> None:
            while not self._stop_event.is_set():
                # Simulated envelope: pygame doesn't expose real-time amplitude
                # without extra sample analysis, so this is a visual approximation.
                active = pygame.mixer.get_init() and (self.audio.is_busy() or pygame.mixer.get_busy())
                level = self.audio.volume * ((math.sin(time.time() * 32) + 1) / 2) if active else 0.0
                self.root.after(0, self._draw_vu_meter, level)
                time.sleep(0.04)

        threading.Thread(target=draw, daemon=True).start()

    def _draw_vu_meter(self, level: float) -> None:
        try:
            self.vu_canvas.delete("all")
            for i in range(44):
                px = 2 + (i * 8)
                color = Palette.GREEN if i < 28 else (Palette.ORANGE if i < 38 else Palette.RED)
                if i >= int(level * 44):
                    color = Palette.BG2
                self.vu_canvas.create_rectangle(px, 2, px + 7, 8, fill=color, outline="")
                self.vu_canvas.create_rectangle(px, 11, px + 7, 17, fill=color, outline="")
        except tk.TclError:
            pass

    # ══════════════════════════════════════════
    #  FTP AUTOMATION
    # ══════════════════════════════════════════
    def toggle_automation(self) -> None:
        self.automation_active = not self.automation_active
        self.btn_toggle_auto.config(
            text="ARRÊTER L'AUTOMATION" if self.automation_active else "DÉMARRER L'AUTOMATION",
            fg=Palette.RED if self.automation_active else Palette.NAVY,
        )
        self.btn_force_diff.config(state="normal" if self.automation_active else "disabled")
        if self.automation_active:
            threading.Thread(target=self.hourly_automation_loop, daemon=True).start()

    def broadcast_chronicle(self, local_path: Path, title_label: str) -> None:
        if not local_path.exists():
            log.warning("Chronicle file missing: %s", local_path)
            return
        self.root.after(0, self._set_chronicle_now_playing, title_label)
        try:
            self.audio.stop()
            self.audio.load(str(local_path))
        except pygame.error as exc:
            log.error("Could not load chronicle %s: %s", local_path, exc)
            return
        self.current_track_duration = AudioEngine.estimate_duration_seconds(str(local_path))
        self.playing_scheduled_segment = True
        self.root.after(0, self.play_audio)

    def _set_chronicle_now_playing(self, title_label: str) -> None:
        self.log_auto(f"Diffusion : {title_label}...")
        self.lbl_track_title.config(text=f"{title_label} (AUTOMATIQUE)")
        self.lbl_track_artist.config(text="Salam Radio Dakar via FTP")
        self.broadcast_now_playing(f"{title_label} (AUTOMATIQUE)")

    def run_journal_broadcast(self) -> None:
        self.log_auto("Téléchargement Journal...")
        if self.ftp.fetch(self.config.ftp_journal_path, self.config.local_journal):
            self.broadcast_chronicle(self.config.local_journal, "JOURNAL PARLÉ")

    def force_journal_broadcast(self) -> None:
        threading.Thread(target=self.run_journal_broadcast, daemon=True).start()

    def hourly_automation_loop(self) -> None:
        while self.automation_active and not self._stop_event.is_set():
            now = time.localtime()
            h, m = now.tm_hour, now.tm_min
            if m == 5 and h in (7, 10):
                self.log_auto("Téléchargement Horoscope...")
                if self.ftp.fetch(self.config.ftp_horoscope_path, self.config.local_horoscope):
                    self.broadcast_chronicle(self.config.local_horoscope, "🔮 HOROSCOPE")
                    self._stop_event.wait(61)
            elif m == 5 and h in (8, 9):
                self.log_auto("Téléchargement Conseil Santé...")
                if self.ftp.fetch(self.config.ftp_sante_path, self.config.local_sante):
                    self.broadcast_chronicle(self.config.local_sante, "🍏 CONSEIL SANTÉ")
                    self._stop_event.wait(61)
            elif m == 0:
                if self.auto_annonce_active:
                    self.run_time_announcement()
                self.run_journal_broadcast()
                self._stop_event.wait(61)
            self._stop_event.wait(15)

    # ══════════════════════════════════════════
    #  MISC UI HELPERS
    # ══════════════════════════════════════════
    def update_volume(self, val: str) -> None:
        self.audio.set_volume(float(val) / 100)

    def log_sys(self, msg: str) -> None:
        self.lbl_sys_msg.config(text=f"✓ {msg.upper()}")

    def log_auto(self, msg: str) -> None:
        self.lbl_auto_status.config(text=f"Statut : {msg}")

    def toggle_on_air(self) -> None:
        if self.btn_on_air.cget("text") == "OFF AIR":
            self.btn_on_air.config(text="ON AIR", bg=Palette.RED, fg="white")
        else:
            self.btn_on_air.config(text="OFF AIR", bg=Palette.BG2, fg=Palette.NAVY)

    def start_clock_thread(self) -> None:
        days = ["DIMANCHE", "LUNDI", "MARDI", "MERCREDI", "JEUDI", "VENDREDI", "SAMEDI"]
        months = [
            "JANVIER", "FÉVRIER", "MARS", "AVRIL", "MAI", "JUIN",
            "JUILLET", "AOÛT", "SEPTEMBRE", "OCTOBRE", "NOVEMBRE", "DÉCEMBRE",
        ]

        def run_clock() -> None:
            while not self._stop_event.is_set():
                now = time.localtime()
                clock_text = f"{now.tm_hour:02d}:{now.tm_min:02d}:{now.tm_sec:02d}"
                date_text = f"{days[(now.tm_wday + 1) % 7]} {now.tm_mday} {months[now.tm_mon - 1]} {now.tm_year}"
                self.root.after(0, self._update_clock_ui, clock_text, date_text)
                self._stop_event.wait(1)

        threading.Thread(target=run_clock, daemon=True).start()

    def _update_clock_ui(self, clock_text: str, date_text: str) -> None:
        try:
            self.lbl_clock.config(text=clock_text)
            self.lbl_date.config(text=date_text)
        except tk.TclError:
            pass

    def on_close(self) -> None:
        self._stop_event.set()
        self.scheduler._stop_event.set()
        self.automation_active = False
        try:
            pygame.mixer.music.stop()
            pygame.mixer.quit()
        except pygame.error:
            pass
        self.root.destroy()


def main() -> None:
    config = AppConfig.from_env()
    root = tk.Tk()
    SalamAutomationStudio(root, config)
    root.mainloop()


if __name__ == "__main__":
    main()
