#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PtP Link Tester - basit masaustu arayuzu (tkinter, harici paket yok).

Cift tiklayarak acilir (.pyw -> konsol penceresi acmaz) ya da:
    python ptp_gui.pyw

Tum olcum mantigi ptp_link_test.py icindedir; bu dosya ayni klasorde olmalidir.
"""

import json
import os
import queue
import re
import socket
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ptp_link_test as ptp  # noqa: E402
from ptp_link_test import T  # noqa: E402

SETTINGS_FILE = os.path.join(HERE, "ptp_gui_settings.json")
Q = queue.Queue()
LANGS = {"auto": "Otomatik / Auto", "tr": "Türkçe", "en": "English"}
ptp.EN.update({
    "Sunucu aranıyor — tüm bağdaştırıcılardan sinyal gönderiliyor…":
        "Searching for the server — sending a signal on all adapters…",
    "Sunucu aranıyor… %d. deneme, %d sn — %s":
        "Searching for the server… attempt %d, %d s — %s",
    "Bulundu: %s (id %s)  →  %s":
        "Found: %s (id %s)  →  %s",
    "Bağlantı doğrulanamadı — yeniden aranıyor…":
        "Connection could not be verified — searching again…",
    "Gecikme testi...":
        "Latency test...",
    "%s testi (%d sn)...":
        "%s test (%d s)...",
    "Arama durduruldu.":
        "Search stopped.",
    "Test sırasında hata: %s":
        "Error during the test: %s",
    "Canlı izleme hatası: %s":
        "Live monitor error: %s",
    "Ağ taranıyor…":
        "Scanning the network…",
    "Arama hatası: %s":
        "Search error: %s",
    "Hiçbir sunucu sinyali alınamadı. Karşı makinede Sunucu modu açık mı, kablo takılı mı?":
        "No server signal received. Is Server mode running on the other computer, is the cable plugged in?",
    "Sunucu bulunamadı":
        "Server not found",
    "Sunucu %s (id %s) — %d yol:":
        "Server %s (id %s) — %d path(s):",
    "Sinyal var ama bağlantı kurulamadı":
        "Signal received but could not connect",
    "Doğrulanan en iyi yol: %s":
        "Best verified path: %s",
    "Bulundu: %s":
        "Found: %s",
    "  internetsiz yerel hız / gecikme testi":
        "  offline local speed / latency test",
    "Hız Testi":
        "Speed Test",
    "Canlı İzleme (hizalama)":
        "Live Monitor (alignment)",
    "Sunucu (karşı uç)":
        "Server (other end)",
    "Hedef IP":
        "Target IP",
    "Süre (sn)":
        "Time (s)",
    "Akış":
        "Streams",
    "Başlat":
        "Start",
    "Durdur":
        "Stop",
    "JSON Kaydet":
        "Save JSON",
    "Sunucuyu otomatik bul (IP üzerinden sinyal)":
        "Find the server automatically (signal over IP)",
    "Ara":
        "Search",
    "Güvenlik Duvarı İzni":
        "Allow in Firewall",
    "İzni Kaldır":
        "Remove Permission",
    "Bağlantı yolu: —":
        "Connection path: —",
    "GECİKME (RTT)":
        "LATENCY (RTT)",
    "PAKET KAYBI":
        "PACKET LOSS",
    "Hazır":
        "Ready",
    "Testi Başlat":
        "Start Test",
    "İzlemeyi Başlat":
        "Start Monitor",
    "Sunucuyu Başlat":
        "Start Server",
    "Port, süre ve akış sayı olmalı.":
        "Port, time and streams must be numbers.",
    "Hatalı değer":
        "Invalid value",
    "Port 1-65535, süre 1-599, akış 1-32 olmalı.":
        "Port must be 1-65535, time 1-599, streams 1-32.",
    "Hatalı IP":
        "Invalid IP",
    "Geçerli bir IP adresi girin (örn. 192.168.2.10)\nya da 'Sunucuyu otomatik bul' kutusunu işaretleyin.":
        "Enter a valid IP address (e.g. 192.168.2.10)\nor tick 'Find the server automatically'.",
    "%s başlatıldı → %s (port %d)":
        "%s started → %s (port %d)",
    "Hız testi":
        "Speed test",
    "Canlı izleme":
        "Live monitor",
    "otomatik bul":
        "find automatically",
    "Sunucu başlatılamadı":
        "Could not start the server",
    "Port %d açılamadı:\n%s\n\n%s":
        "Could not open port %d:\n%s\n\n%s",
    "Sunucu çalışıyor: TCP+UDP port %d (IPv4%s)":
        "Server running: TCP+UDP port %d (IPv4%s)",
    "Kimlik sinyali yayınlanıyor (id %s). Karşı uçta 'otomatik bul' yeterli.":
        "Broadcasting identity signal (id %s). 'Find automatically' is enough on the other side.",
    "Bağlı ağ bağdaştırıcıları:":
        "Connected network adapters:",
    "● Sunucu çalışıyor — sinyal yayınlanıyor (id %s, port %d)":
        "● Server running — broadcasting signal (id %s, port %d)",
    "Sunucu dinliyor. Güvenlik duvarı sorarsa Özel + Ortak ağlara izin verin.":
        "Server is listening. If the firewall asks, allow Private + Public networks.",
    "Sunucu durduruldu.":
        "Server stopped.",
    "Durduruluyor… mevcut adım bitince test sonlanacak.":
        "Stopping… the test ends when the current step finishes.",
    "Port sayı olmalı.":
        "Port must be a number.",
    "Güvenlik duvarı":
        "Firewall",
    "Bu buton yalnızca Windows içindir.":
        "This button is for Windows only.",
    "Yönetici izni verilmedi ya da komut çalıştırılamadı.":
        "Administrator permission was not given, or the command could not run.",
    "Güvenlik duvarı izni kaldırma komutu çalıştırıldı.":
        "Ran the command that removes the firewall permission.",
    "Güvenlik duvarı izni eklendi (yalnızca yerel ağ): TCP %d, UDP %d, UDP %d (tüm ağ profilleri).":
        "Firewall permission added (local network only): TCP %d, UDP %d, UDP %d (all network profiles).",
    "ölçülüyor… %s s":
        "measuring… %s s",
    "KABLOSUZ (Wi-Fi!)":
        "WIRELESS (Wi-Fi!)",
    "Bağlantı yolu: %s  ←  %s · %s":
        "Connection path: %s  ←  %s · %s",
    "%s · %.1f s · %d akış":
        "%s · %.1f s · %d streams",
    "Değerlendirme:":
        "Assessment:",
    "Test tamamlandı.":
        "Test complete.",
    "● %s   (toplam kayıp %%%.2f, %d yoklama)":
        "● %s   (total loss %.2f%%, %d probes)",
    "Canlı izleniyor — %s":
        "Monitoring live — %s",
    "HATA: ":
        "ERROR: ",
    "Hata":
        "Error",
    "Durduruldu.":
        "Stopped.",
    "std sapma %.2f":
        "std dev %.2f",
    "yanıt yok":
        "no reply",
    "%d/%d yanıt":
        "%d/%d replies",
    " · toplam %%%.2f":
        " · total %.2f%%",
    "Grafik test başlayınca görünecek":
        "The graph appears when a test starts",
    "kırmızı çizgi = kayıp yoklama":
        "red line = lost probe",
    "MÜKEMMEL":
        "EXCELLENT",
    "İYİ":
        "GOOD",
    "KÖTÜ":
        "POOR",
})
FW_REMOTE = "localsubnet,169.254.0.0/16,fe80::/10"

# ---- renkler ----
BG = "#f4f5f7"
CARD = "#ffffff"
INK = "#1d2330"
MUTED = "#6b7280"
ACCENT = "#2563eb"
GOOD = "#16a34a"
WARN = "#d97706"
BAD = "#dc2626"
QUALITY_COLORS = {"MUKEMMEL": GOOD, "IYI": GOOD, "ORTA": WARN, "KOTU": BAD, "YANIT YOK": BAD}
QUALITY_TEXT = {"MUKEMMEL": "MÜKEMMEL", "IYI": "İYİ", "ORTA": "ORTA", "KOTU": "KÖTÜ",
                "YANIT YOK": "YANIT YOK"}


# --------------------------------------------------------------------------- #
# ptp_link_test ciktisini arayuze yonlendir
# --------------------------------------------------------------------------- #
class _QueueWriter:
    """run_latency'nin '\\r Yoklama x/y' ilerleme satirlarini durum cubuguna tasir."""

    def write(self, s):
        s = s.strip()
        if s:
            Q.put(("status", s))

    def flush(self):
        pass


ptp.log = lambda msg="": Q.put(("log", str(msg)))
sys.stdout = _QueueWriter()
sys.stderr = _QueueWriter()

INTERVAL_RE = re.compile(r"\[\s*([\d.]+) s\]\s+([\d.]+) Mbps")


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def save_settings(d):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=2)
    except Exception:
        pass


# --------------------------------------------------------------------------- #
# Arka plan isleri
# --------------------------------------------------------------------------- #
def _say(msg):
    Q.put(("log", msg))


class Stopped(Exception):
    pass


def _locate(cfg, stop, want_id=None, preferred=None):
    """Sunucu bulunana kadar durmadan arar; hata penceresi acmaz. Durdur'a basilirsa Stopped."""
    Q.put(("status", T("Sunucu aranıyor — tüm bağdaştırıcılardan sinyal gönderiliyor…")))

    def progress(n, secs, why):
        Q.put(("status", T("Sunucu aranıyor… %d. deneme, %d sn — %s") % (n, secs, why)))

    found = ptp.find_server_forever(cfg["port"], preferred=preferred, want_id=want_id,
                                    should_stop=stop.is_set, say=_say, on_attempt=progress)
    if found is None:
        raise Stopped()
    target, hello, path = found
    Q.put(("path", target, path))
    Q.put(("log", T("Bulundu: %s (id %s)  →  %s") % (hello.get("host"), hello.get("id"),
                                                  ptp.describe_path(path))))
    warn = ptp.speed_warning(path)
    if warn:
        Q.put(("log", warn))
    return target, hello, path


def _ensure(cfg, stop, ip, sid):
    """Her adimdan once: hala ayni sunucuya mi bagliyiz? Degilse yeniden ara."""
    try:
        if ptp.tcp_hello(ip, cfg["port"], 1.5).get("id") == sid:
            return ip
    except Exception:
        pass
    Q.put(("log", T("Bağlantı doğrulanamadı — yeniden aranıyor…")))
    return _locate(cfg, stop, want_id=sid)[0]


def client_worker(cfg, stop):
    port = cfg["port"]
    try:
        ip, hello, path = _locate(cfg, stop, preferred=None if cfg["auto"] else cfg["target"])
        sid = hello.get("id")
        res = {
            "tool": "ptp_link_test", "version": ptp.VERSION, "mode": "client-gui",
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "client_host": socket.gethostname(), "target": ip, "port": port, "path": path,
            "local_ip": path.get("local"), "server_id": sid,
            "server_host": hello.get("host"), "server_version": hello.get("version"),
            "tcp_connect_ms": hello.get("tcp_connect_ms"),
            "settings": {"duration_s": cfg["duration"], "omit_s": 1, "streams": cfg["streams"],
                         "count": 50, "interval_s": 0.1, "timeout_s": 1.0},
        }

        Q.put(("phase", "latency"))
        Q.put(("status", T("Gecikme testi...")))
        ip = _ensure(cfg, stop, ip, sid)
        lat = ptp.run_latency(ip, port, 50, 0.1, 1.0)
        res["latency"] = lat
        Q.put(("latency", lat))

        for direction in ("upload", "download"):
            if stop.is_set():
                break
            ip = _ensure(cfg, stop, ip, sid)
            Q.put(("phase", direction))
            Q.put(("status", T("%s testi (%d sn)...") % (direction.capitalize(), cfg["duration"] + 1)))
            tp = ptp.run_throughput(ip, port, direction, cfg["duration"], 1, cfg["streams"], 4.0)
            res[direction] = tp
            Q.put(("throughput", direction, tp))
            time.sleep(0.3)

        res["target"] = ip
        res["assessment"] = ptp.assess(res)
        Q.put(("client_done", res))
    except Stopped:
        Q.put(("log", T("Arama durduruldu.")))
    except Exception as exc:
        Q.put(("error", T("Test sırasında hata: %s") % exc))
    finally:
        Q.put(("finished", stop))


def live_worker(cfg, stop):
    link = None
    try:
        ip, hello, path = _locate(cfg, stop, preferred=None if cfg["auto"] else cfg["target"])
        link = ptp.LiveLink(cfg["port"], ip, path, hello.get("id"), probes=5, say=_say,
                            on_switch=lambda t, p: Q.put(("path", t, p)))
        all_samples = []
        for window in link.windows(stop.is_set):
            all_samples.extend(window)
            all_samples = all_samples[-3600:]
            Q.put(("live", ptp.latency_stats(window), ptp.latency_stats(all_samples)))
    except Stopped:
        Q.put(("log", T("Arama durduruldu.")))
    except Exception as exc:
        Q.put(("error", T("Canlı izleme hatası: %s") % exc))
    finally:
        if link:
            link.close()
        Q.put(("finished", stop))


def search_worker(port):
    Q.put(("status", T("Ağ taranıyor…")))
    try:
        peers = ptp.discover(port, 2.0)
    except Exception as exc:
        Q.put(("log", T("Arama hatası: %s") % exc))
        return
    Q.put(("log", "─" * 60))
    if not peers:
        Q.put(("log", T("Hiçbir sunucu sinyali alınamadı. Karşı makinede Sunucu modu açık mı, kablo takılı mı?")))
        Q.put(("status", T("Sunucu bulunamadı")))
        return
    for peer in peers:
        Q.put(("log", T("Sunucu %s (id %s) — %d yol:") % (peer.get("host"), peer["id"], len(peer["paths"]))))
        for p in peer["paths"]:
            Q.put(("log", "   %-11s %s" % (T(p["via"]), ptp.describe_path(p))))
    try:
        t, h, p = ptp.verify_peers(peers, port)
    except LookupError as exc:
        Q.put(("log", str(exc)))
        Q.put(("status", T("Sinyal var ama bağlantı kurulamadı")))
        return
    Q.put(("path", t, p))
    Q.put(("log", T("Doğrulanan en iyi yol: %s") % ptp.describe_path(p)))
    warn = ptp.speed_warning(p)
    if warn:
        Q.put(("log", warn))
    Q.put(("status", T("Bulundu: %s") % t))


# --------------------------------------------------------------------------- #
# Arayuz
# --------------------------------------------------------------------------- #
class Card:
    def __init__(self, parent, title, unit):
        self.frame = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground="#e5e7eb")
        tk.Label(self.frame, text=title, bg=CARD, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12, pady=(10, 0))
        row = tk.Frame(self.frame, bg=CARD)
        row.pack(anchor="w", padx=12)
        self.value = tk.Label(row, text="—", bg=CARD, fg=INK, font=("Segoe UI", 22, "bold"))
        self.value.pack(side="left")
        tk.Label(row, text=" " + unit, bg=CARD, fg=MUTED,
                 font=("Segoe UI", 10)).pack(side="left", anchor="s", pady=(0, 6))
        self.sub = tk.Label(self.frame, text=" ", bg=CARD, fg=MUTED, font=("Segoe UI", 8))
        self.sub.pack(anchor="w", padx=12, pady=(0, 10))

    def set(self, value, sub=None, color=INK):
        self.value.config(text=value, fg=color)
        if sub is not None:
            self.sub.config(text=sub)

    def reset(self):
        self.set("—", " ")


class App:
    def __init__(self, root):
        self.root = root
        self.server = None
        self.worker = None
        self.stop = threading.Event()
        self.last_result = None
        self.phase = None
        self.series = []  # canli grafik: (rtt veya None)

        root.title("PtP Link Tester")
        root.configure(bg=BG)
        root.minsize(800, 660)
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=INK, font=("Segoe UI", 10))
        style.configure("TRadiobutton", background=BG, font=("Segoe UI", 10))
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), foreground="white",
                        background=ACCENT, padding=(16, 6))
        style.map("Accent.TButton", background=[("disabled", "#93b4f5"), ("active", "#1d4ed8")])
        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 6))

        s = load_settings()
        self.lang = s.get("lang") if s.get("lang") in LANGS else "auto"
        ptp.set_lang(self.lang)
        self.mode = tk.StringVar(value=s.get("mode", "client"))
        self.target = tk.StringVar(value=s.get("target", "192.168.2.10"))
        self.port = tk.StringVar(value=str(s.get("port", ptp.DEFAULT_PORT)))
        self.duration = tk.StringVar(value=str(s.get("duration", 10)))
        self.streams = tk.StringVar(value=str(s.get("streams", 4)))
        self.auto = tk.BooleanVar(value=s.get("auto", True))

        self._build()
        self._on_mode()
        root.protocol("WM_DELETE_WINDOW", self._on_close)
        root.after(100, self._poll)

    # ---- yerlesim ----
    def _build(self):
        pad = {"padx": 14}
        head = ttk.Frame(self.root)
        head.pack(fill="x", pady=(12, 4), **pad)
        tk.Label(head, text="PtP Link Tester", bg=BG, fg=INK,
                 font=("Segoe UI", 15, "bold")).pack(side="left")
        tk.Label(head, text=T("  internetsiz yerel hız / gecikme testi"), bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left", pady=(5, 0))
        self.cmb_lang = ttk.Combobox(head, values=list(LANGS.values()), width=16, state="readonly",
                                     font=("Segoe UI", 9))
        self.cmb_lang.set(LANGS[self.lang])
        self.cmb_lang.pack(side="right")
        self.cmb_lang.bind("<<ComboboxSelected>>", self._on_lang)

        modes = ttk.Frame(self.root)
        modes.pack(fill="x", pady=4, **pad)
        for val, txt in (("client", T("Hız Testi")), ("live", T("Canlı İzleme (hizalama)")),
                         ("server", T("Sunucu (karşı uç)"))):
            ttk.Radiobutton(modes, text=txt, value=val, variable=self.mode,
                            command=self._on_mode).pack(side="left", padx=(0, 16))

        cfg = ttk.Frame(self.root)
        cfg.pack(fill="x", pady=6, **pad)
        self.inputs = {}

        def field(label, var, width):
            ttk.Label(cfg, text=label).pack(side="left")
            e = ttk.Entry(cfg, textvariable=var, width=width, font=("Segoe UI", 10))
            e.pack(side="left", padx=(4, 12))
            self.inputs[label] = e

        field(T("Hedef IP"), self.target, 15)
        field("Port", self.port, 6)
        field(T("Süre (sn)"), self.duration, 4)
        field(T("Akış"), self.streams, 3)

        self.btn_start = ttk.Button(cfg, text=T("Başlat"), style="Accent.TButton", command=self._start)
        self.btn_start.pack(side="left", padx=(4, 6))
        self.btn_stop = ttk.Button(cfg, text=T("Durdur"), command=self._stop, state="disabled")
        self.btn_stop.pack(side="left", padx=6)
        self.btn_save = ttk.Button(cfg, text=T("JSON Kaydet"), command=self._save, state="disabled")
        self.btn_save.pack(side="left", padx=6)

        row2 = ttk.Frame(self.root)
        row2.pack(fill="x", pady=(0, 2), **pad)
        self.chk_auto = ttk.Checkbutton(row2, text=T("Sunucuyu otomatik bul (IP üzerinden sinyal)"),
                                        variable=self.auto, command=self._on_mode)
        self.chk_auto.pack(side="left")
        self.btn_find = ttk.Button(row2, text=T("Ara"), command=self._find)
        self.btn_find.pack(side="left", padx=(12, 6))
        self.btn_fw = ttk.Button(row2, text=T("Güvenlik Duvarı İzni"), command=self._firewall)
        self.btn_fw.pack(side="left", padx=6)
        ttk.Button(row2, text=T("İzni Kaldır"), command=lambda: self._firewall(remove=True)).pack(side="left")
        self.path_lbl = tk.Label(self.root, text=T("Bağlantı yolu: —"), bg=BG, fg=MUTED, anchor="w",
                                 font=("Segoe UI", 9))
        self.path_lbl.pack(fill="x", **pad)

        cards = ttk.Frame(self.root)
        cards.pack(fill="x", pady=8, **pad)
        self.c_down = Card(cards, "DOWNLOAD", "Mbps")
        self.c_up = Card(cards, "UPLOAD", "Mbps")
        self.c_rtt = Card(cards, T("GECİKME (RTT)"), "ms")
        self.c_jit = Card(cards, "JITTER", "ms")
        self.c_loss = Card(cards, T("PAKET KAYBI"), "%")
        for i, c in enumerate((self.c_down, self.c_up, self.c_rtt, self.c_jit, self.c_loss)):
            c.frame.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            cards.columnconfigure(i, weight=1)

        self.quality = tk.Label(self.root, text="", bg=BG, fg=MUTED, font=("Segoe UI", 12, "bold"),
                                anchor="w")
        self.quality.pack(fill="x", **pad)

        self.canvas = tk.Canvas(self.root, height=130, bg=CARD, highlightthickness=1,
                                highlightbackground="#e5e7eb")
        self.canvas.pack(fill="x", pady=(4, 8), **pad)
        self.canvas.bind("<Configure>", lambda e: self._draw_graph())

        logf = ttk.Frame(self.root)
        logf.pack(fill="both", expand=True, pady=(0, 6), **pad)
        self.logbox = tk.Text(logf, height=10, bg="#111827", fg="#d1d5db", insertbackground="white",
                              font=("Consolas", 9), relief="flat", wrap="word")
        sb = ttk.Scrollbar(logf, command=self.logbox.yview)
        self.logbox.configure(yscrollcommand=sb.set, state="disabled")
        sb.pack(side="right", fill="y")
        self.logbox.pack(side="left", fill="both", expand=True)

        self.status = tk.Label(self.root, text=T("Hazır"), bg="#e5e7eb", fg=INK, anchor="w",
                               font=("Segoe UI", 9), padx=10, pady=4)
        self.status.pack(fill="x", side="bottom")

    def _on_lang(self, _event=None):
        """Dili degistir: pencereyi yeni dilde yeniden kur (kayitlar ve ayarlar korunur)."""
        self.lang = list(LANGS)[self.cmb_lang.current()]
        ptp.set_lang(self.lang)
        save_settings(dict(load_settings(), lang=self.lang))
        old = self.logbox.get("1.0", "end").rstrip("\n")
        for w in self.root.winfo_children():
            w.destroy()
        self._build()
        self._on_mode()
        if old:
            self._log(old)
        if self.last_result:
            self.btn_save.configure(state="normal")

    # ---- yardimcilar ----
    def _log(self, msg):
        self.logbox.configure(state="normal")
        self.logbox.insert("end", msg + "\n")
        self.logbox.see("end")
        self.logbox.configure(state="disabled")

    def _busy(self, busy):
        self.btn_start.configure(state="disabled" if busy else "normal")
        self.btn_stop.configure(state="normal" if busy else "disabled")
        state = "disabled" if busy else "normal"
        for e in self.inputs.values():
            e.configure(state=state)
        for w in (self.chk_auto, self.btn_find):
            w.configure(state=state)
        self.cmb_lang.configure(state="disabled" if busy else "readonly")
        if not busy:
            self._on_mode()

    def _on_mode(self):
        m = self.mode.get()
        enable = {"client": (T("Hedef IP"), "Port", T("Süre (sn)"), T("Akış")),
                  "live": (T("Hedef IP"), "Port"),
                  "server": ("Port",)}[m]
        if m != "server" and self.auto.get():
            enable = tuple(n for n in enable if n != T("Hedef IP"))
        if self.worker is None and self.server is None:
            for name, e in self.inputs.items():
                e.configure(state="normal" if name in enable else "disabled")
            self.chk_auto.configure(state="disabled" if m == "server" else "normal")
            self.btn_find.configure(state="disabled" if m == "server" else "normal")
        self.btn_start.configure(text={"client": T("Testi Başlat"), "live": T("İzlemeyi Başlat"),
                                       "server": T("Sunucuyu Başlat")}[m])

    def _read_cfg(self):
        try:
            cfg = {"target": self.target.get().strip(), "port": int(self.port.get()),
                   "duration": int(self.duration.get()), "streams": int(self.streams.get())}
        except ValueError:
            messagebox.showerror(T("Hatalı değer"), T("Port, süre ve akış sayı olmalı."))
            return None
        if not (1 <= cfg["port"] <= 65535) or not (1 <= cfg["duration"] < ptp.MAX_STREAM_SECONDS) or not (1 <= cfg["streams"] <= ptp.MAX_STREAMS):
            messagebox.showerror(T("Hatalı değer"), T("Port 1-65535, süre 1-599, akış 1-32 olmalı."))
            return None
        cfg["auto"] = bool(self.auto.get())
        if self.mode.get() != "server" and not cfg["auto"] and not ptp.is_valid_target(cfg["target"]):
            messagebox.showerror(T("Hatalı IP"), T("Geçerli bir IP adresi girin (örn. 192.168.2.10)\n"
                                 "ya da 'Sunucuyu otomatik bul' kutusunu işaretleyin."))
            return None
        save_settings(dict(cfg, mode=self.mode.get(), lang=self.lang))
        return cfg

    def _reset_view(self):
        for c in (self.c_down, self.c_up, self.c_rtt, self.c_jit, self.c_loss):
            c.reset()
        self.quality.config(text="")
        self.series = []
        self._draw_graph()

    # ---- butonlar ----
    def _start(self):
        cfg = self._read_cfg()
        if not cfg:
            return
        m = self.mode.get()
        self.stop = threading.Event()
        if m == "server":
            self._start_server(cfg)
            return
        self._reset_view()
        self.last_result = None
        self.btn_save.configure(state="disabled")
        target = client_worker if m == "client" else live_worker
        self._log("─" * 60)
        self._log(T("%s başlatıldı → %s (port %d)") % (T("Hız testi") if m == "client" else T("Canlı izleme"),
                                                    T("otomatik bul") if cfg["auto"] else cfg["target"],
                                                    cfg["port"]))
        self.worker = threading.Thread(target=target, args=(cfg, self.stop), daemon=True)
        self.worker.start()
        self._busy(True)

    def _start_server(self, cfg):
        try:
            self.server = ptp.LinkServer(cfg["port"])
            self.server.start()
        except OSError as exc:
            self.server = None
            messagebox.showerror(T("Sunucu başlatılamadı"),
                                 T("Port %d açılamadı:\n%s\n\n%s")
                                 % (cfg["port"], exc, ptp.port_error_hint(exc)))
            return
        self._log("─" * 60)
        self._log(T("Sunucu çalışıyor: TCP+UDP port %d (IPv4%s)")
                  % (cfg["port"], " + IPv6" if self.server.ipv6 else ""))
        self._log(T("Kimlik sinyali yayınlanıyor (id %s). Karşı uçta 'otomatik bul' yeterli.")
                  % self.server.ident["id"])
        self._log(T("Bağlı ağ bağdaştırıcıları:"))
        rows = ptp.adapter_report()
        for ln in rows:
            self._log("   • " + ln)
        if not rows:
            for ip in ptp.local_ipv4s():
                self._log("   • %s%s" % (ip, ptp.ip_note(ip)))
        self.quality.config(text=T("● Sunucu çalışıyor — sinyal yayınlanıyor (id %s, port %d)")
                            % (self.server.ident["id"], cfg["port"]), fg=GOOD)
        self.status.config(text=T("Sunucu dinliyor. Güvenlik duvarı sorarsa Özel + Ortak ağlara izin verin."))
        self._busy(True)

    def _stop(self):
        if self.server:
            self.server.shutdown()
            self.server = None
            self._log(T("Sunucu durduruldu."))
            self.quality.config(text="")
            self.status.config(text=T("Hazır"))
            self._busy(False)
            return
        self.stop.set()
        self.btn_stop.configure(state="disabled")
        if self.mode.get() == "client":
            self.status.config(text=T("Durduruluyor… mevcut adım bitince test sonlanacak."))

    def _find(self):
        try:
            port = int(self.port.get())
        except ValueError:
            messagebox.showerror(T("Hatalı değer"), T("Port sayı olmalı."))
            return
        threading.Thread(target=search_worker, args=(port,), daemon=True).start()

    def _firewall(self, remove=False):
        if os.name != "nt":
            messagebox.showinfo(T("Güvenlik duvarı"), T("Bu buton yalnızca Windows içindir."))
            return
        try:
            port = int(self.port.get())
        except ValueError:
            return
        name = "PtP Link Tester"
        cmd = 'netsh advfirewall firewall delete rule name="%s" >nul 2>&1' % name
        # Yalnizca yerel ag: ayni alt ag + IP ayarsiz (APIPA) + IPv6 link-local
        for proto, p in () if remove else (("TCP", port), ("UDP", port), ("UDP", port + 1)):
            cmd += (' & netsh advfirewall firewall add rule name="%s" dir=in action=allow '
                    'protocol=%s localport=%d profile=any remoteip=%s' % (name, proto, p, FW_REMOTE))
        try:
            import ctypes
            rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", "/c " + cmd, None, 0)
        except Exception:
            rc = 0
        if rc <= 32:
            messagebox.showwarning(T("Güvenlik duvarı"),
                                   T("Yönetici izni verilmedi ya da komut çalıştırılamadı."))
            return
        if remove:
            self._log(T("Güvenlik duvarı izni kaldırma komutu çalıştırıldı."))
            return
        self._log(T("Güvenlik duvarı izni eklendi (yalnızca yerel ağ): TCP %d, UDP %d, UDP %d (tüm ağ profilleri).")
                  % (port, port, port + 1))

    def _save(self):
        if not self.last_result:
            return
        name = "ptp_%s_%s.json" % (self.last_result.get("mode", "sonuc"),
                                   datetime.now().strftime("%Y%m%d_%H%M%S"))
        path = filedialog.asksaveasfilename(defaultextension=".json", initialfile=name,
                                            initialdir=HERE, filetypes=[("JSON", "*.json")])
        if path:
            ptp.save_json(path, self.last_result)

    def _on_close(self):
        self.stop.set()
        if self.server:
            self.server.shutdown()
        self.root.destroy()

    # ---- kuyruk islemleri ----
    def _poll(self):
        try:
            while True:
                self._handle(Q.get_nowait())
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def _handle(self, item):
        kind = item[0]
        if kind == "log":
            msg = item[1]
            self._log(msg)
            m = INTERVAL_RE.search(msg)
            if m and self.phase in ("upload", "download"):
                card = self.c_up if self.phase == "upload" else self.c_down
                card.set("%.0f" % float(m.group(2)), T("ölçülüyor… %s s") % m.group(1), MUTED)
        elif kind == "status":
            self.status.config(text=item[1])
        elif kind == "path":
            target, p = item[1], item[2]
            self.target.set(target)
            kinds = {"wired": T("kablolu"), "wireless": T("KABLOSUZ (Wi-Fi!)"), "virtual": T("sanal"),
                     "loopback": T("bu makine"), "unknown": "?"}
            txt = T("Bağlantı yolu: %s  ←  %s · %s") % (target, p.get("iface") or "?",
                                                    kinds.get(p["kind"], p["kind"]))
            if p.get("speed"):
                txt += " · %s" % ptp.fmt_speed(p["speed"])
            warn = ptp.speed_warning(p)
            if warn:
                txt += "   ⚠ " + warn.split(":", 1)[-1].strip()
            self.path_lbl.config(text=txt, fg=WARN if warn else GOOD)
        elif kind == "phase":
            self.phase = item[1]
        elif kind == "latency":
            self._show_latency(item[1])
            self.series = item[1].get("samples_ms", [])
            self._draw_graph()
        elif kind == "throughput":
            direction, tp = item[1], item[2]
            card = self.c_up if direction == "upload" else self.c_down
            color = GOOD if tp["mbps"] >= 300 else (WARN if tp["mbps"] >= 100 else BAD)
            card.set("%.0f" % tp["mbps"], T("%s · %.1f s · %d akış")
                     % (ptp.fmt_bytes(tp["bytes"]), tp["duration_s"], tp["streams"]), color)
        elif kind == "client_done":
            res = item[1]
            self.last_result = res
            self.btn_save.configure(state="normal")
            self._log(T("Değerlendirme:"))
            for n in res["assessment"]:
                self._log("  • " + n)
            ok = res["assessment"] == [T("Belirgin bir sorun tespit edilmedi.")]
            self.quality.config(text=("✔ " if ok else "⚠ ") + res["assessment"][0],
                                fg=GOOD if ok else WARN)
            self.status.config(text=T("Test tamamlandı."))
        elif kind == "live":
            st, cum = item[1], item[2]
            self.series.append(st["rtt_avg_ms"])
            self.series = self.series[-120:]
            self._show_latency(st, cum)
            q = ptp._quality(st)
            self.quality.config(text=T("● %s   (toplam kayıp %%%.2f, %d yoklama)")
                                % (T(QUALITY_TEXT[q]), cum["loss_pct"], cum["sent"]),
                                fg=QUALITY_COLORS[q])
            self.last_result = {"tool": "ptp_link_test", "version": ptp.VERSION, "mode": "live",
                                "timestamp": datetime.now().isoformat(timespec="seconds"),
                                "target": self.target.get(), "summary": cum}
            self.btn_save.configure(state="normal")
            self.status.config(text=T("Canlı izleniyor — %s") % datetime.now().strftime("%H:%M:%S"))
            self._draw_graph()
        elif kind == "error":
            self._log(T("HATA: ") + item[1].splitlines()[0])
            messagebox.showerror(T("Hata"), item[1])
        elif kind == "finished":
            if item[1] is not self.stop:  # onceki bir isten gelen gec mesaj
                return
            self.worker = None
            self.phase = None
            self._busy(False)
            if self.status.cget("text") != T("Test tamamlandı."):
                self.status.config(text=T("Durduruldu.") if self.stop.is_set() else T("Hazır"))

    def _show_latency(self, st, cum=None):
        if st["received"]:
            rc = GOOD if st["rtt_avg_ms"] < 3 else (WARN if st["rtt_avg_ms"] < 6 else BAD)
            jc = GOOD if st["jitter_ms"] < 1 else (WARN if st["jitter_ms"] < 2 else BAD)
            self.c_rtt.set("%.2f" % st["rtt_avg_ms"],
                           "min %.2f / max %.2f" % (st["rtt_min_ms"], st["rtt_max_ms"]), rc)
            self.c_jit.set("%.2f" % st["jitter_ms"], T("std sapma %.2f") % st["rtt_stdev_ms"], jc)
        else:
            self.c_rtt.set("—", T("yanıt yok"), BAD)
            self.c_jit.set("—", " ", BAD)
        lc = GOOD if st["loss_pct"] == 0 else (WARN if st["loss_pct"] <= 1 else BAD)
        sub = T("%d/%d yanıt") % (st["received"], st["sent"])
        if cum:
            sub += T(" · toplam %%%.2f") % cum["loss_pct"]
        self.c_loss.set("%.1f" % st["loss_pct"], sub, lc)

    def _draw_graph(self):
        c = self.canvas
        c.delete("all")
        w, h = max(c.winfo_width(), 100), max(c.winfo_height(), 60)
        left, top, bottom = 44, 12, h - 18
        c.create_text(left, 4, text="RTT (ms)", anchor="nw", fill=MUTED, font=("Segoe UI", 8))
        data = self.series
        if not data:
            c.create_text(w / 2, h / 2, text=T("Grafik test başlayınca görünecek"),
                          fill=MUTED, font=("Segoe UI", 9))
            return
        vals = [v for v in data if v is not None]
        ymax = max(2.0, (max(vals) if vals else 1.0) * 1.25)
        for frac in (0, 0.5, 1):
            y = bottom - frac * (bottom - top)
            c.create_line(left, y, w - 10, y, fill="#eef0f3")
            c.create_text(left - 6, y, text="%.1f" % (ymax * frac), anchor="e",
                          fill=MUTED, font=("Segoe UI", 8))
        n = max(len(data), 2)
        step = (w - 10 - left) / (n - 1)
        pts = []
        for i, v in enumerate(data):
            x = left + i * step
            if v is None:
                c.create_line(x, top, x, bottom, fill="#fca5a5", width=2)
                if len(pts) >= 4:
                    c.create_line(*pts, fill=ACCENT, width=2)
                pts = []
                continue
            pts += [x, bottom - min(v / ymax, 1) * (bottom - top)]
        if len(pts) >= 4:
            c.create_line(*pts, fill=ACCENT, width=2)
        elif len(pts) == 2:
            c.create_oval(pts[0] - 2, pts[1] - 2, pts[0] + 2, pts[1] + 2, fill=ACCENT, outline="")
        c.create_text(w - 10, h - 4, text=T("kırmızı çizgi = kayıp yoklama"), anchor="se",
                      fill=MUTED, font=("Segoe UI", 8))


def main():
    try:  # Windows'ta yuksek DPI'da bulanikligi onle (Tk olusturulmadan once)
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
