#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Local PtP Link Tester  (PC <-> Laptop over Tenda O9)
====================================================

Internet gerektirmeden iki yerel makine arasindaki baglantiyi olcer:
  * Throughput (Upload / Download, Mbps) - TCP, coklu paralel akis
  * RTT (min / ort / max, ms)            - UDP echo
  * Jitter (ms)                          - ardisik RTT farklarinin ortalamasi
  * Paket kaybi (%)                      - zaman asimina ugrayan yoklamalar

Modlar:
  --mode server                      Karsi uc: dinler (TCP + UDP, varsayilan port 52010)
                                     ve IP uzerinden kesif isareti yayar
  --mode client [--target <IP>]      Tam test + ozet rapor (IP verilmezse otomatik bulur)
  --mode live   [--target <IP>]      Anten hizalama icin saniyelik canli izleme
  --mode discover                    Agdaki sunuculari ve ulasilabilen yollari listeler

Otomatik kesif: istemci tum ag bagdastiricilarindan IPv4 yayin (broadcast) ve
IPv6 link-local coklu yayin (multicast) ile 'PTPQ' sorusu gonderir; sunucu kendi
kimligiyle (rastgele id) yanit verir ve ayrica saniyede bir 'PTPB' isareti yayar.
Her aday adres TCP 'hello' ile dogrulanir; id eslesmeyen adres kullanilmaz.
IP ayari hic yapilmamis olsa bile (APIPA / farkli alt ag) IPv6 link-local yolu
ayni kabloya bagli iki makineyi birbirine baglar.

Sadece Python standart kutuphanesi kullanir (Python 3.8+). Harici paket yok,
DNS sorgusu yok, internet erisimi yok.

English: offline throughput / RTT / jitter / packet-loss tester for a local
point-to-point link between two computers. Run --mode server on one, then
--mode client, live or discover on the other. The language follows Windows
(Turkish or English); use --lang tr|en to choose it.
"""

import argparse
import ipaddress
import json
import os
import random
import re
import select
import signal
import socket
import socketserver
import statistics
import struct
import subprocess
import sys
import threading
import time
from datetime import datetime

VERSION = "1.3.1"
DEFAULT_PORT = 52010

MAGIC = b"PTP1"                         # yoklama (istemci -> sunucu)
R_MAGIC = b"PTPR"                       # yoklama yaniti; sunucu buna asla cevap vermez (yanki dongusu olmaz)
PROBE_FMT = "!4sId"                     # magic, sira no, gonderim zamani
PROBE_HDR = struct.calcsize(PROBE_FMT)
CHUNK = 256 * 1024                      # TCP gonderim/alim blogu
SOCK_BUF = 4 * 1024 * 1024              # SO_SNDBUF / SO_RCVBUF hedefi
MAX_STREAM_SECONDS = 600                # sunucu tarafi guvenlik siniri
PROBE_SIZE = 64                         # yoklama paketi boyu (sunucu baska boya cevap vermez)
MAX_STREAMS = 32                        # bir testte en fazla paralel akis
MAX_CONNS = 128                         # sunucuda ayni anda en fazla TCP baglantisi
MAX_CONNS_PER_IP = 40                   # tek bir adresten (32 akis + yedek)
HEADER_SECONDS = 5.0                    # istek basliginin tamami icin toplam sure
MAX_PATHS = 16                          # kesifte sunucu basina en fazla yol
VERIFY_SECONDS = 20.0                   # aday adresleri denemek icin toplam sure
MAX_PEERS = 32                          # kesifte dikkate alinan en fazla sunucu

# Kesif (discovery) sinyalleri
Q_MAGIC = b"PTPQ"                       # istemci -> sunucu : "kim var?" sorusu (nonce ile)
A_MAGIC = b"PTPA"                       # sunucu -> istemci : yanit (id + ayni nonce)
B_MAGIC = b"PTPB"                       # sunucu -> herkes  : saniyelik isaret (port + 1'e)
GROUP6 = "ff02::7074:7031"              # IPv6 link-local coklu yayin grubu
BEACON_INTERVAL = 1.0
IPV6_MULTICAST_IF = getattr(socket, "IPV6_MULTICAST_IF", 9)
IPV6_JOIN_GROUP = getattr(socket, "IPV6_JOIN_GROUP", 12)

_print_lock = threading.Lock()


# --------------------------------------------------------------------------- #
# Dil: metinler kaynakta Turkce, T() secili dile cevirir (source text is Turkish; T() translates)
# --------------------------------------------------------------------------- #
EN = {
    "  (APIPA: bu adaptore IP atanmamis - statik IP verin)":
        "  (APIPA: this adapter has no IP address - assign a static IP)",
    "  (sanal adaptor olabilir: WSL/Hyper-V/Docker)":
        "  (may be a virtual adapter: WSL/Hyper-V/Docker)",
    "baslik zamaninda gelmedi":
        "request header timed out",
    "istek basligi cok uzun":
        "request header too long",
    "[%s] %s akis #%s hata: %s":
        "[%s] %s stream #%s error: %s",
    "[%s] %s -> DOWNLOAD testi basladi":
        "[%s] %s -> DOWNLOAD test started",
    "[%s] %s -> DOWNLOAD bitti (akis #0: %s, %.1f s)":
        "[%s] %s -> DOWNLOAD finished (stream #0: %s, %.1f s)",
    "[%s] %s -> UPLOAD testi basladi":
        "[%s] %s -> UPLOAD test started",
    "[%s] %s -> UPLOAD bitti (akis #0: %s, %.1f s)":
        "[%s] %s -> UPLOAD finished (stream #0: %s, %.1f s)",
    "[%s] Kesif sinyali alindi: %s  (karsi makine: %s)":
        "[%s] Discovery signal received: %s  (other computer: %s)",
    "Windows bu portu ayirmis olabilir (Hyper-V / WSL / Docker) ya da baska bir program kullaniyor. Ayrilmis portlar: netsh int ipv4 show excludedportrange protocol=udp. Iki makinede de ayni baska portu secin.":
        "Windows may have reserved this port (Hyper-V / WSL / Docker), or another program is using it. Reserved ports: netsh int ipv4 show excludedportrange protocol=udp. Choose another port, the same one on both computers.",
    "Port baska bir program tarafindan kullaniliyor olabilir. Iki makinede de ayni baska portu secin.":
        "Another program may be using the port. Choose another port, the same one on both computers.",
    " Local PtP Link Tester v%s  -  SERVER modu":
        " Local PtP Link Tester v%s  -  SERVER mode",
    "HATA: port %d acilamadi: %s":
        "ERROR: could not open port %d: %s",
    " Bagli ag bagdastiricilari:":
        " Connected network adapters:",
    "   (bilgi alinamadi)":
        "   (no information available)",
    " Dinleniyor : TCP+UDP port %d  (IPv4%s)":
        " Listening  : TCP+UDP port %d  (IPv4%s)",
    " Kesif isareti yayiliyor (id %s). Karsi uc IP girmeden bulabilir:":
        " Broadcasting discovery beacon (id %s). The other side can find it without an IP:",
    " Durdurmak icin CTRL + C":
        " Press CTRL + C to stop",
    "\nSunucu durduruluyor...":
        "\nStopping server...",
    "\r  Yoklama %3d/%d  kayip: %d ":
        "\r  Probe %3d/%d  lost: %d ",
    "akis #%d: %s":
        "stream #%d: %s",
    "  (isinma, sayilmaz)":
        "  (warm-up, not counted)",
    "gecersiz sunucu yaniti":
        "invalid server reply",
    "  Sunucuya ulasilamadi. Kontrol edin:":
        "  Could not reach the server. Check:",
    "   1) Karsi makinede 'python ptp_link_test.py --mode server' calisiyor mu?":
        "   1) Is 'python ptp_link_test.py --mode server' running on the other computer?",
    "   2) Hedef IP dogru mu? (%s) Sunucu ekranindaki IP listesine bakin.":
        "   2) Is the target IP correct? (%s) See the IP list on the server screen.",
    "   3) Windows Guvenlik Duvari: sunucu makinede TCP+UDP %d gelen izni var mi?":
        "   3) Windows Firewall: is inbound TCP+UDP %d allowed on the server computer?",
    "      Interneti olmayan ag 'Ortak/Public' profiline duser; izni oraya da verin.":
        "      A network without internet gets the 'Public' profile; allow it there too.",
    "   4) Iki makine ayni alt agda mi? (or. 192.168.2.10 / 192.168.2.20, mask 255.255.255.0)":
        "   4) Are both computers in the same subnet? (e.g. 192.168.2.10 / 192.168.2.20, mask 255.255.255.0)",
    "   5) Laptopta Wi-Fi acik ve ayni alt agdaysa trafik yanlis arayuzden gidebilir.":
        "   5) If Wi-Fi is on and in the same subnet, traffic may take the wrong adapter.",
    "   6) Kesif isareti hic gelmiyorsa: kablo / PoE / Tenda kopru baglantisini kontrol edin.":
        "   6) If no discovery beacon arrives at all: check the cable / PoE / wireless bridge.",
    "%s  <-  yerel %s  [%s]":
        "%s  <-  local %s  [%s]",
    "NOT: sunucu bu makinede (loopback). Gercek PtP linki olculmuyor.":
        "NOTE: the server is on this computer (loopback). The real PtP link is not being measured.",
    "UYARI: trafik Wi-Fi (%s) uzerinden gidiyor; PtP yerine kablosuz ag olculur. Wi-Fi'i kapatin.":
        "WARNING: traffic goes over Wi-Fi (%s); this measures the wireless network, not the PtP link. Turn Wi-Fi off.",
    "UYARI: trafik sanal bir bagdastiricidan (%s) gidiyor; yanlis yol olabilir.":
        "WARNING: traffic goes through a virtual adapter (%s); this may be the wrong path.",
    "UYARI: %s baglanti hizi %s. Sonuc ~%d Mbps ile sinirli kalir (kablo / port / PoE adaptoru).":
        "WARNING: %s link speed is %s. The result is limited to ~%d Mbps (cable / port / PoE adapter).",
    "Adaylar sure icinde dogrulanamadi. ":
        "Candidates could not be verified in time. ",
    "%s: kimlik uyusmadi":
        "%s: identity mismatch",
    "Sunucu sinyali alindi ama hicbir adresten TCP baglantisi kurulamadi. ":
        "Server signal received, but no address accepted a TCP connection. ",
    "  %s baska bir sunucu (id %s); ag taraniyor...":
        "  %s is a different server (id %s); scanning the network...",
    "  %s adresine ulasilamadi (%s); ag taraniyor...":
        "  Could not reach %s (%s); scanning the network...",
    "Agda hicbir PtP sunucu sinyali alinamadi (karsi makinede sunucu acik mi, kablo / Tenda bagli mi?).":
        "No PtP server signal on the network (is the server running on the other computer, is the cable / bridge connected?).",
    "  Sinyal: %s (id %s) - %d yol":
        "  Signal: %s (id %s) - %d path(s)",
    "Kablolu bagdastirici bagli degil (%s: kablo yok). Kablo / PoE adaptoru / Tenda bagliligini kontrol edin.":
        "Wired adapter not connected (%s: no cable). Check the cable / PoE adapter / bridge.",
    "  ...hala araniyor (%d. deneme, %d sn)":
        "  ...still searching (attempt %d, %d s)",
    "[%s] %s -> yeni yol: %s":
        "[%s] %s -> new path: %s",
    "[%s] 3 sn yanit yok - baglanti yeniden araniyor...":
        "[%s] No reply for 3 s - searching for the connection again...",
    "Kesif":
        "Discovery",
    "  %s  (aramaya devam ediliyor)":
        "  %s  (still searching)",
    "Sunucu yeniden bulundu":
        "Server found again",
    "Daha iyi bir yol bulundu":
        "Better path found",
    "UDP yoklamalarinin hicbiri donmedi: guvenlik duvari UDP %d'yi engelliyor olabilir.":
        "No UDP probe came back: a firewall may be blocking UDP %d.",
    "Paket kaybi yuksek (%%%.1f). Hizalama, parazit veya sinyal doygunlugu (TX power) kontrol edin.":
        "High packet loss (%.1f%%). Check alignment, interference or signal saturation (TX power).",
    "Az miktarda paket kaybi var (%%%.1f). Canli modda izleyin.":
        "Some packet loss (%.1f%%). Watch it in live mode.",
    "Ortalama RTT 150 m PtP icin yuksek (%.1f ms; tipik 1-3 ms).":
        "Average RTT is high for a 150 m PtP link (%.1f ms; typical 1-3 ms).",
    "Jitter yuksek (%.1f ms). Kanal paraziti / yeniden iletim olasi.":
        "High jitter (%.1f ms). Channel interference / retransmissions are likely.",
    "%s ~%.0f Mbps: bir Ethernet ucu 100 Mbps'te kilitli olabilir (kablo/port/PoE adaptoru).":
        "%s ~%.0f Mbps: one Ethernet end may be stuck at 100 Mbps (cable/port/PoE adapter).",
    "%s %.0f Mbps: 11ac PtP icin dusuk. Sinyal (dBm), kanal genisligi (80 MHz) ve parazit kontrol edin.":
        "%s %.0f Mbps: low for 11ac PtP. Check signal (dBm), channel width (80 MHz) and interference.",
    "%s saniyelik hizlar cok dalgalaniyor (%.0f - %.0f Mbps).":
        "%s per-second speed fluctuates a lot (%.0f - %.0f Mbps).",
    "Upload/Download arasinda belirgin asimetri var: bir uctaki sinyal/TX power veya hizalama farkli olabilir.":
        "Upload and download differ clearly: signal/TX power or alignment may differ at one end.",
    "Belirgin bir sorun tespit edilmedi.":
        "No obvious problem found.",
    " OZET RAPOR  -  %s":
        " SUMMARY  -  %s",
    " Hedef          : %s:%d  (%s)":
        " Target         : %s:%d  (%s)",
    " Yol            : %s":
        " Path           : %s",
    " Kaynak arayuz  : %s":
        " Source address : %s",
    " Sistem ping    : %d/%d yanit":
        " System ping    : %d/%d replies",
    " GECIKME (UDP, %d yoklama)":
        " LATENCY (UDP, %d probes)",
    "   RTT min/ort/max : %s / %s / %s ms":
        "   RTT min/avg/max : %s / %s / %s ms",
    "   Jitter          : %s ms   (std sapma %s ms)":
        "   Jitter          : %s ms   (std dev %s ms)",
    "   Paket kaybi     : %%%.2f  (%d/%d yanit)":
        "   Packet loss     : %.2f%%  (%d/%d replies)",
    "   Ortalama hiz    : %.1f Mbps   (%d paralel akis)":
        "   Average speed   : %.1f Mbps   (%d parallel streams)",
    "   Aktarilan veri  : %s  /  %.1f s":
        "   Data transferred: %s  /  %.1f s",
    "   Saniyelik min/max: %s / %s Mbps":
        "   Per-second min/max: %s / %s Mbps",
    "   Hatalar         : %s":
        "   Errors          : %s",
    " DEGERLENDIRME":
        " ASSESSMENT",
    " Sonuclar kaydedildi: %s":
        " Results saved: %s",
    " HATA: JSON kaydedilemedi: %s":
        " ERROR: could not save JSON: %s",
    " Local PtP Link Tester v%s  -  CLIENT (tam test)":
        " Local PtP Link Tester v%s  -  CLIENT (full test)",
    "[1/4] Sunucu araniyor / dogrulaniyor%s":
        "[1/4] Finding / verifying the server%s",
    " (otomatik kesif)":
        " (automatic discovery)",
    " (once %s)":
        " (%s first)",
    "  Bulunana kadar durmadan aranir. Vazgecmek icin CTRL + C":
        "  Keeps searching until found. Press CTRL + C to give up",
    "  Sunucu      : %s (v%s, id %s), TCP baglanti %.2f ms":
        "  Server      : %s (v%s, id %s), TCP connect %.2f ms",
    "  Yol         : %s":
        "  Path        : %s",
    "  Sistem ping : %d/%d yanit%s":
        "  System ping : %d/%d replies%s",
    "  Not: ICMP (ping) karsi tarafta engelli olabilir; TCP/UDP testleri bundan bagimsizdir.":
        "  Note: ICMP (ping) may be blocked on the other side; the TCP/UDP tests do not depend on it.",
    "  Sistem ping calistirilamadi: %s":
        "  Could not run system ping: %s",
    "[2/4] Gecikme / jitter / kayip testi (%d yoklama, %.0f ms aralik)":
        "[2/4] Latency / jitter / loss test (%d probes, %.0f ms apart)",
    "[2/4] Gecikme testi atlandi":
        "[2/4] Latency test skipped",
    "[3/4] Upload testi (%d s + %d s isinma, %d akis)":
        "[3/4] Upload test (%d s + %d s warm-up, %d streams)",
    "[3/4] Upload testi atlandi":
        "[3/4] Upload test skipped",
    "[4/4] Download testi (%d s + %d s isinma, %d akis)":
        "[4/4] Download test (%d s + %d s warm-up, %d streams)",
    "[4/4] Download testi atlandi":
        "[4/4] Download test skipped",
    "\nTest kullanici tarafindan durduruldu; o ana kadarki sonuclar raporlaniyor.":
        "\nTest stopped by the user; reporting the results so far.",
    "\nHATA: test sirasinda baglanti sorunu: %s":
        "\nERROR: connection problem during the test: %s",
    "Sunucu araniyor%s...":
        "Searching for the server%s...",
    " CANLI IZLEME  -  hedef %s:%d   (%d yoklama/sn, zaman asimi %.0f ms)":
        " LIVE MONITOR  -  target %s:%d   (%d probes/s, timeout %.0f ms)",
    " Yol: %s":
        " Path: %s",
    " Baglanti koparsa / daha iyi yol cikarsa otomatik yeniden aranir. Cikis: CTRL + C":
        " Searches again if the link drops or a better path appears. Exit: CTRL + C",
    " Saat      RTT ort  (min / max)      Jitter   Kayip   Top.kayip  Durum":
        " Time      RTT avg  (min / max)      Jitter   Loss    Tot.loss   Status",
    " %s       -- ms (  --  /   --  )      -- ms  %5.1f%%  %6.2f%%    YANIT YOK":
        " %s       -- ms (  --  /   --  )      -- ms  %5.1f%%  %6.2f%%    NO REPLY",
    " Canli izleme ozeti: %d sn, %d yoklama, kayip %%%.2f, RTT ort %s ms, jitter %s ms":
        " Live summary: %d s, %d probes, loss %.2f%%, RTT avg %s ms, jitter %s ms",
    "Kesif sinyali gonderiliyor (tum bagdastiricilar, IPv4 yayin + IPv6 coklu yayin)...":
        "Sending discovery signal (all adapters, IPv4 broadcast + IPv6 multicast)...",
    "Hicbir sunucu bulunamadi.":
        "No server found.",
    "(otomatik)":
        "(automatic)",
    "Sunucu %s  (id %s, v%s)":
        "Server %s  (id %s, v%s)",
    "Dogrulanan en iyi yol: %s":
        "Best verified path: %s",
    "HATA: %s":
        "ERROR: %s",
    "Local PtP Link Tester - internetsiz yerel ag hiz/gecikme testi (Tenda O9 PtP).":
        "Local PtP Link Tester - offline speed/latency test for a local point-to-point link.",
    "server: dinle | client: tam test | live: canli izleme | discover: sunuculari listele":
        "server: listen | client: full test | live: live monitor | discover: list servers",
    "Sunucu IP'si (istege bagli; verilmezse / ulasilamazsa otomatik bulunur)":
        "Server IP (optional; found automatically if missing or unreachable)",
    "TCP+UDP port":
        "TCP+UDP port",
    "Sunucu dinleme adresi":
        "Address the server listens on",
    "Her hiz testinin olcum suresi (sn)":
        "Measuring time of each speed test (s)",
    "Hiz testinde sayilmayan isinma suresi (sn)":
        "Warm-up time not counted in the speed test (s)",
    "Paralel TCP akis sayisi":
        "Number of parallel TCP streams",
    "Gecikme testi yoklama sayisi":
        "Number of probes in the latency test",
    "Yoklamalar arasi sure (sn)":
        "Time between probes (s)",
    "Yoklama zaman asimi (sn)":
        "Probe timeout (s)",
    "TCP baglanti zaman asimi (sn)":
        "TCP connect timeout (s)",
    "Calistirilacak testler (virgulle): latency,upload,download":
        "Tests to run (comma separated): latency,upload,download",
    "Sistem ping kontrolunu atla":
        "Skip the system ping check",
    "Canli modda saniyedeki yoklama sayisi":
        "Probes per second in live mode",
    "Client testinden sonra canli izlemeye gec":
        "Switch to live mode after the client test",
    "DOSYA":
        "FILE",
    "Sonuclari JSON dosyasina kaydet":
        "Save the results to a JSON file",
    "Dil: auto = Windows dili Turkce ise Turkce, degilse Ingilizce":
        "Language: auto = Turkish if Windows is in Turkish, otherwise English",
    "HATA: --target gecerli bir IP adresi olmali (or. 192.168.2.10 veya fe80::1%12).":
        "ERROR: --target must be a valid IP address (e.g. 192.168.2.10 or fe80::1%12).",
    "HATA: --streams 1-%d, --duration 1-%d, --count >= 1 ve --interval > 0 olmali.":
        "ERROR: --streams must be 1-%d, --duration 1-%d, --count >= 1 and --interval > 0.",
    "\nDurduruldu.":
        "\nStopped.",
    "kablolu":
        "wired",
    "KABLOSUZ":
        "WIRELESS",
    "sanal":
        "virtual",
    "bu makine":
        "this computer",
    "tur bilinmiyor":
        "unknown type",
    "MUKEMMEL":
        "EXCELLENT",
    "IYI":
        "GOOD",
    "ORTA":
        "FAIR",
    "KOTU":
        "POOR",
    "YANIT YOK":
        "NO REPLY",
    "yanit":
        "reply",
    "isaret":
        "beacon",
    "yanit-yayin":
        "bcast-reply",
    "manuel":
        "manual",
}
LANG = "tr"


def detect_lang():
    """Sistem dili Turkce ise 'tr', degilse 'en'."""
    if os.name == "nt":
        try:
            import ctypes
            return "tr" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x1F else "en"
        except Exception:
            return "en"
    env = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    return "tr" if env.lower().startswith("tr") else "en"


def set_lang(code="auto"):
    global LANG
    LANG = code if code in ("tr", "en") else detect_lang()
    return LANG


def T(text):
    return EN.get(text, text) if LANG == "en" else text


set_lang()


# --------------------------------------------------------------------------- #
# Yardimcilar
# --------------------------------------------------------------------------- #
def setup_console():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def log(msg=""):
    with _print_lock:
        print(msg, flush=True)


def now_str():
    return datetime.now().strftime("%H:%M:%S")


def local_ipv4s():
    """Makinenin yerel IPv4 adresleri (DNS/internet gerektirmez)."""
    ips = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    # Varsayilan arayuzu bulmak icin UDP 'connect' (paket gondermez).
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ips.add(s.getsockname()[0])
    except OSError:
        pass
    finally:
        s.close()
    ips = [ip for ip in ips if not ip.startswith("127.") and ip != "0.0.0.0"]

    def rank(ip):  # 192.168/10.x once, 172.x (cogu zaman WSL/Hyper-V) sonra, APIPA en son
        if ip.startswith("169.254."):
            return (3, ip)
        if ip.startswith("172."):
            return (2, ip)
        return (1, ip)
    return sorted(ips, key=rank)


def ip_note(ip):
    if ip.startswith("169.254."):
        return T("  (APIPA: bu adaptore IP atanmamis - statik IP verin)")
    if ip.startswith("172."):
        return T("  (sanal adaptor olabilir: WSL/Hyper-V/Docker)")
    return ""


# --------------------------------------------------------------------------- #
# Ag bagdastiricilari (ad, tur, hiz) ve adres yardimcilari
# --------------------------------------------------------------------------- #
VIRTUAL_HINTS = ("vethernet", "hyper-v", "virtual", "wsl", "tailscale", "zerotier", "vpn",
                 "tap-", "wintun", "wireguard", "loopback", "bluetooth", "vmware", "virtualbox",
                 "docker", "npcap", "miniport", "teredo", "isatap", "pseudo",
                 "remote ndis", "rndis", "internet sharing", "android", "iphone")  # telefon paylasimi
WIRELESS_HINTS = ("wi-fi", "wifi", "wireless", "wlan", "802.11", "kablosuz")
KIND_RANK = {"wired": 0, "unknown": 1, "wireless": 2, "virtual": 3, "loopback": 4}
KIND_TEXT = {"wired": "kablolu", "wireless": "KABLOSUZ", "virtual": "sanal",
             "loopback": "bu makine", "unknown": "tur bilinmiyor"}

_PS_IFACES = (
    "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
    "$a=@{};Get-NetAdapter -IncludeHidden -ErrorAction SilentlyContinue|"
    "ForEach-Object{$a[[int]$_.ifIndex]=$_};"
    "$r=@(Get-NetIPAddress -ErrorAction SilentlyContinue|ForEach-Object{"
    "$n=$a[[int]$_.InterfaceIndex];"
    "[pscustomobject]@{alias=[string]$_.InterfaceAlias;index=[int]$_.InterfaceIndex;"
    "ip=[string]$_.IPAddress;prefix=[int]$_.PrefixLength;"
    "v6=($_.AddressFamily.ToString() -eq 'IPv6');"
    "speed=$(if($n){[double]$n.Speed}else{0});"
    "desc=$(if($n){[string]$n.InterfaceDescription}else{''});"
    "up=$(if($n){[string]$n.Status -eq 'Up'}else{$true})}});"
    "ConvertTo-Json -InputObject $r -Compress"
)
_iface_lock = threading.Lock()
_iface_cache = {"t": -1e9, "data": []}


def interfaces(max_age=5.0):
    """Windows: her IP icin {alias, index, ip, prefix, v6, speed, desc, up}.
    PowerShell yoksa / Windows degilse bos liste (kesif yine calisir, sadece adlar eksik kalir)."""
    if os.name != "nt":
        return []
    with _iface_lock:
        if time.monotonic() - _iface_cache["t"] < max_age:
            return _iface_cache["data"]
        data = []
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", _PS_IFACES],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            parsed = json.loads(r.stdout.decode("utf-8-sig", errors="replace") or "[]")
            data = parsed if isinstance(parsed, list) else [parsed]
            for e in data:
                e["ip"] = str(e.get("ip", "")).split("%")[0]
        except Exception:
            data = _iface_cache["data"]
        _iface_cache.update(t=time.monotonic(), data=data)
        return data


def iface_for_ip(ip):
    for e in interfaces():
        if e.get("ip") == ip:
            return e
    return None


def iface_for_index(idx):
    for e in interfaces():
        if e.get("index") == idx:
            return e
    return None


def iface_kind(ent):
    if not ent:
        return "unknown"
    text = ("%s %s" % (ent.get("alias", ""), ent.get("desc", ""))).lower()
    if any(h in text for h in VIRTUAL_HINTS):
        return "virtual"
    if any(h in text for h in WIRELESS_HINTS):
        return "wireless"
    return "wired"


def fmt_speed(bps):
    if not bps:
        return "?"
    if bps >= 1e9:
        return "%g Gbps" % round(bps / 1e9, 1)
    return "%g Mbps" % round(bps / 1e6)


def parse_addr(target, port, socktype=socket.SOCK_STREAM):
    """'192.168.2.10' veya 'fe80::1%12' -> (aile, sockaddr). DNS kullanmaz."""
    info = socket.getaddrinfo(target, port, 0, socktype, 0, socket.AI_NUMERICHOST)
    fam = socket.AF_INET if any(i[0] == socket.AF_INET for i in info) else info[0][0]
    for i in info:
        if i[0] == fam:
            return fam, i[4]
    return info[0][0], info[0][4]


def is_valid_target(target):
    try:
        parse_addr(target, 1)
        return True
    except (OSError, ValueError, UnicodeError):
        return False


def _local_v4_list(max_age=5.0):
    """{yerel IPv4: prefix} - APIPA dahil, loopback haric."""
    ips = {}
    for e in interfaces(max_age):
        if not e.get("v6") and e.get("ip") and not e["ip"].startswith("127."):
            ips[e["ip"]] = e.get("prefix")
    for ip in local_ipv4s():
        ips.setdefault(ip, None)
    return ips


def _bcast_targets(ip, prefix):
    targets = {"255.255.255.255"}
    try:
        if prefix and 0 < int(prefix) < 31:
            targets.add(str(ipaddress.IPv4Interface("%s/%d" % (ip, int(prefix))).network.broadcast_address))
    except ValueError:
        pass
    if ip.startswith("169.254."):
        targets.add("169.254.255.255")
    return targets


def _if_indices():
    try:
        idx = [i for i, _ in socket.if_nameindex()]
    except (OSError, AttributeError):
        idx = []
    if not idx:
        idx = sorted({e.get("index") for e in interfaces() if e.get("index")})
    return idx


def _join_group6(sock, idx):
    try:
        mreq = socket.inet_pton(socket.AF_INET6, GROUP6) + struct.pack("@I", idx)
        sock.setsockopt(socket.IPPROTO_IPV6, IPV6_JOIN_GROUP, mreq)
        return True
    except OSError:
        return False


def _send6(sock, pkt, group, port, idx):
    try:
        sock.setsockopt(socket.IPPROTO_IPV6, IPV6_MULTICAST_IF, idx)
        sock.sendto(pkt, (group, port, 0, idx))
    except OSError:
        pass


def tune_socket(sock):
    for opt in (socket.SO_SNDBUF, socket.SO_RCVBUF):
        try:
            sock.setsockopt(socket.SOL_SOCKET, opt, SOCK_BUF)
        except OSError:
            pass


def disable_udp_connreset(sock):
    """Windows: ICMP 'port unreachable' sonrasi recvfrom'un 10054 firlatmasini engelle."""
    ioctl_code = getattr(socket, "SIO_UDP_CONNRESET", None)
    if ioctl_code is not None and hasattr(sock, "ioctl"):
        try:
            sock.ioctl(ioctl_code, False)
        except OSError:
            pass


def recv_line(sock, limit=4096, total=HEADER_SECONDS):
    """Tek satir oku. Sure satirin tamami icindir: bayt bayt gonderen baglantiyi acik tutamaz."""
    buf = b""
    deadline = time.monotonic() + total
    while b"\n" not in buf:
        left = deadline - time.monotonic()
        if left <= 0:
            raise socket.timeout(T("baslik zamaninda gelmedi"))
        sock.settimeout(left)
        data = sock.recv(1024)
        if not data:
            break
        buf += data
        if len(buf) > limit:
            raise ValueError(T("istek basligi cok uzun"))
    line, _, rest = buf.partition(b"\n")
    return line, rest


def send_json_line(sock, obj):
    sock.sendall((json.dumps(obj) + "\n").encode("utf-8"))


def clean_text(value, limit=64):
    """Agdan gelen metin: kisalt, yazdirilamayan karakterleri (ANSI kacis, satir sonu) temizle."""
    if not isinstance(value, (str, int, float)):
        return "?"
    return "".join(c if c.isprintable() else "?" for c in str(value)[:limit]) or "?"


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{8}", value) is not None


def clean_peer_info(info, port):
    """Kesif paketinin semasini dogrula. Gecersizse None."""
    if not isinstance(info, dict) or not valid_id(info.get("id")):
        return None
    if type(info.get("port")) is not int or info["port"] != port:
        return None
    return {"id": info["id"], "port": port, "host": clean_text(info.get("host")),
            "version": clean_text(info.get("version"), 16),
            "nonce": info.get("nonce"), "mode": info.get("mode")}


def fmt_bytes(n):
    if n >= 1024 ** 3:
        return "%.2f GB" % (n / 1024 ** 3)
    return "%.1f MB" % (n / 1024 ** 2)


# --------------------------------------------------------------------------- #
# SERVER
# --------------------------------------------------------------------------- #
class _Handler(socketserver.BaseRequestHandler):
    def handle(self):
        sock = self.request
        peer = self.client_address[0]
        tune_socket(sock)
        sock.settimeout(15)
        try:
            line, rest = recv_line(sock)
            req = json.loads(line.decode("utf-8"))
        except Exception:
            return
        if not isinstance(req, dict):
            return
        cmd = req.get("cmd")
        stream = req.get("stream", 0)
        if type(stream) is not int or not 0 <= stream < MAX_STREAMS:
            return
        try:
            if cmd == "hello":
                ident = getattr(self.server, "ident", None) or {}
                send_json_line(sock, {"ok": True, "version": VERSION, "id": ident.get("id"),
                                      "host": socket.gethostname(), "seen_as": peer})
            elif cmd == "download":
                self._download(sock, peer, stream)
            elif cmd == "upload":
                self._upload(sock, peer, stream, len(rest))
        except Exception as exc:  # baglanti hatalari sunucuyu durdurmamali
            log(T("[%s] %s akis #%s hata: %s") % (now_str(), peer, stream, exc))

    @staticmethod
    def _download(sock, peer, stream):
        if stream == 0:
            log(T("[%s] %s -> DOWNLOAD testi basladi") % (now_str(), peer))
        payload = memoryview(os.urandom(CHUNK))
        sock.settimeout(10)
        sent = 0
        t0 = time.perf_counter()
        try:
            while time.perf_counter() - t0 < MAX_STREAM_SECONDS:
                sent += sock.send(payload)
        except OSError:
            pass  # istemci baglantiyi kapatti -> normal bitis
        dt = time.perf_counter() - t0
        if stream == 0:
            log(T("[%s] %s -> DOWNLOAD bitti (akis #0: %s, %.1f s)")
                % (now_str(), peer, fmt_bytes(sent), dt))

    @staticmethod
    def _upload(sock, peer, stream, already):
        if stream == 0:
            log(T("[%s] %s -> UPLOAD testi basladi") % (now_str(), peer))
        buf = bytearray(CHUNK)
        mv = memoryview(buf)
        got = already
        sock.settimeout(10)
        t0 = time.perf_counter()
        try:
            while time.perf_counter() - t0 < MAX_STREAM_SECONDS:
                n = sock.recv_into(mv)
                if n == 0:
                    break
                got += n
        except OSError:
            pass
        dt = time.perf_counter() - t0
        if stream == 0:
            log(T("[%s] %s -> UPLOAD bitti (akis #0: %s, %.1f s)")
                % (now_str(), peer, fmt_bytes(got), dt))


class _TCPServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    request_queue_size = 64
    # Windows'ta SO_REUSEADDR ayni portun ikinci kez acilmasina izin verir; kapali tut.
    allow_reuse_address = os.name != "nt"

    def __init__(self, *args, **kwargs):
        self._conn_lock = threading.Lock()
        self._conns = {}          # adres -> acik baglanti sayisi
        super().__init__(*args, **kwargs)

    def _take(self, ip):
        with self._conn_lock:
            n = self._conns.get(ip, 0)
            if n >= MAX_CONNS_PER_IP or sum(self._conns.values()) >= MAX_CONNS:
                return False
            self._conns[ip] = n + 1
            return True

    def _give(self, ip):
        with self._conn_lock:
            n = self._conns.get(ip, 0) - 1
            if n > 0:
                self._conns[ip] = n
            else:
                self._conns.pop(ip, None)

    def process_request(self, request, client_address):
        ip = client_address[0]
        if not self._take(ip):  # sinir doldu: yeni baglantiyi kapat
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._give(ip)
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._give(client_address[0])


class _TCPServer6(_TCPServer):
    address_family = socket.AF_INET6

    def server_bind(self):
        try:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        except (OSError, AttributeError):
            pass
        super().server_bind()


def _answer_query(sock, data, addr, ident, on_query):
    try:
        q = json.loads(data[4:].decode("utf-8"))
    except Exception:
        return
    if not isinstance(q, dict):
        return
    nonce = q.get("nonce")
    if not isinstance(nonce, str) or len(nonce) > 32:
        return
    reply = dict(ident, nonce=nonce, seen_as=addr[0].split("%")[0], mode="unicast")
    try:
        sock.sendto(A_MAGIC + json.dumps(reply).encode("utf-8"), addr)
    except OSError:
        # Farkli alt ag -> geri donus yolu yok. IPv4'te yayinla yanit ver (en iyi caba).
        if sock.family == socket.AF_INET:
            reply["mode"] = "broadcast"
            try:
                sock.sendto(A_MAGIC + json.dumps(reply).encode("utf-8"), ("255.255.255.255", addr[1]))
            except OSError:
                pass
    if on_query:
        on_query(addr, q)


def _udp_echo_loop(sock, stop, ident=None, on_query=None):
    sock.settimeout(0.5)
    while not stop.is_set():
        try:
            data, addr = sock.recvfrom(4096)
        except socket.timeout:
            continue
        except OSError:
            if stop.is_set():
                break
            continue
        head = data[:4]
        try:
            if head == MAGIC and len(data) == PROBE_SIZE:
                sock.sendto(R_MAGIC + data[4:], addr)
            elif head == Q_MAGIC and ident is not None:
                _answer_query(sock, data, addr, ident, on_query)
        except Exception:  # bozuk paket / gonderim hatasi sunucuyu durdurmamali
            pass


def _beacon_send(pkt, port):
    """Isareti tum IPv4 bagdastiricilarindan yayinla + tum arayuzlerde IPv6 coklu yayin."""
    for ip, prefix in _local_v4_list(max_age=15).items():
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            s.bind((ip, 0))
            for t in _bcast_targets(ip, prefix):
                try:
                    s.sendto(pkt, (t, port))
                except OSError:
                    pass
        except OSError:
            pass
        finally:
            s.close()
    try:
        s6 = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    except OSError:
        return
    try:
        for idx in _if_indices():
            _send6(s6, pkt, GROUP6, port, idx)
    finally:
        s6.close()


class LinkServer:
    """Sunucu: TCP + UDP dinleyici (IPv4 ve IPv6) + kesif yaniti + saniyelik isaret.
    CLI ve arayuz ayni sinifi kullanir."""

    def __init__(self, port=DEFAULT_PORT, bind="0.0.0.0", beacon=True):
        self.port = port
        self.bind = bind
        self.beacon = beacon
        self.ident = {"id": os.urandom(4).hex(), "host": socket.gethostname(),
                      "port": port, "version": VERSION}
        self.stop = threading.Event()
        self.tcp4 = self.tcp6 = self.udp4 = self.udp6 = None
        self._seen = set()

    @property
    def ipv6(self):
        return self.udp6 is not None

    def start(self):
        self.tcp4 = _TCPServer((self.bind, self.port), _Handler)
        self.tcp4.ident = self.ident
        try:
            self.udp4 = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            disable_udp_connreset(self.udp4)
            self.udp4.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            self.udp4.bind((self.bind, self.port))
        except OSError:
            self.tcp4.server_close()
            if self.udp4:
                self.udp4.close()
            raise
        if self.bind in ("0.0.0.0", ""):
            try:  # IPv6 link-local: IP ayari bozuk olsa bile ayni kablodaki makineye ulasir
                self.tcp6 = _TCPServer6(("::", self.port), _Handler)
                self.tcp6.ident = self.ident
                self.udp6 = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
                disable_udp_connreset(self.udp6)
                try:
                    self.udp6.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
                except (OSError, AttributeError):
                    pass
                self.udp6.bind(("::", self.port))
            except OSError:
                for obj in (self.tcp6, self.udp6):
                    try:
                        obj.server_close() if hasattr(obj, "server_close") else obj.close()
                    except Exception:
                        pass
                self.tcp6 = self.udp6 = None
        for srv in (self.tcp4, self.tcp6):
            if srv:
                threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.5},
                                 daemon=True).start()
        for s in (self.udp4, self.udp6):
            if s:
                threading.Thread(target=_udp_echo_loop, args=(s, self.stop, self.ident, self._on_query),
                                 daemon=True).start()
        if self.beacon:
            threading.Thread(target=self._beacon_loop, daemon=True).start()

    def _on_query(self, addr, q):
        key = addr[0]
        if key in self._seen or len(self._seen) >= 256:
            return
        self._seen.add(key)
        log(T("[%s] Kesif sinyali alindi: %s  (karsi makine: %s)") % (now_str(), key, clean_text(q.get("host"))))

    def _beacon_loop(self):
        pkt = B_MAGIC + json.dumps(self.ident).encode("utf-8")
        tick = 0
        while not self.stop.is_set():
            if self.udp6 is not None and tick % 5 == 0:
                for idx in _if_indices():   # yeni takilan kablo / yeni arayuz icin tekrar katil
                    _join_group6(self.udp6, idx)
            try:
                _beacon_send(pkt, self.port + 1)
            except Exception:
                pass
            tick += 1
            self.stop.wait(BEACON_INTERVAL)

    def shutdown(self):
        self.stop.set()
        for srv in (self.tcp4, self.tcp6):
            if srv:
                try:
                    srv.shutdown()
                    srv.server_close()
                except Exception:
                    pass
        for s in (self.udp4, self.udp6):
            if s:
                try:
                    s.close()
                except Exception:
                    pass


def adapter_report():
    """Sunucu ekrani icin: fiziksel bagdastiricilar ve IPv4 adresleri."""
    lines = []
    rows = {}
    for e in interfaces():
        if not e.get("up"):
            continue
        kind = iface_kind(e)
        if kind == "virtual":
            continue
        r = rows.setdefault(e["alias"], {"kind": kind, "speed": e.get("speed"), "v4": [], "v6": []})
        if e.get("v6"):
            if e["ip"].lower().startswith("fe80"):
                r["v6"].append("%s%%%d" % (e["ip"], e["index"]))
        elif not e["ip"].startswith("127."):
            r["v4"].append(e["ip"])
    for alias, r in rows.items():
        lines.append("%s (%s, %s): %s" % (alias, T(KIND_TEXT[r["kind"]]), fmt_speed(r["speed"]),
                                           ", ".join(r["v4"] + r["v6"][:1]) or "-"))
    return lines


def port_error_hint(exc):
    """Port acilamadiginda olasi neden (WinError 10013: Windows portu ayirmis olabilir)."""
    if getattr(exc, "winerror", None) == 10013:
        return (T("Windows bu portu ayirmis olabilir (Hyper-V / WSL / Docker) ya da baska bir program "
                "kullaniyor. Ayrilmis portlar: netsh int ipv4 show excludedportrange protocol=udp. "
                "Iki makinede de ayni baska portu secin."))
    return T("Port baska bir program tarafindan kullaniliyor olabilir. Iki makinede de ayni baska portu secin.")


def run_server(args):
    log("=" * 64)
    log(T(" Local PtP Link Tester v%s  -  SERVER modu") % VERSION)
    log("=" * 64)
    srv = LinkServer(args.port, args.bind)
    try:
        srv.start()
    except OSError as exc:
        log(T("HATA: port %d acilamadi: %s") % (args.port, exc))
        log(port_error_hint(exc) + " (--port)")
        return 2
    rep = adapter_report()
    log(T(" Bagli ag bagdastiricilari:"))
    for ln in rep or [T("   (bilgi alinamadi)")]:
        log("   * " + ln)
    if not rep:
        for ip in local_ipv4s():
            log("   * %s%s" % (ip, ip_note(ip)))
    log(T(" Dinleniyor : TCP+UDP port %d  (IPv4%s)") % (args.port, " + IPv6" if srv.ipv6 else ""))
    log(T(" Kesif isareti yayiliyor (id %s). Karsi uc IP girmeden bulabilir:") % srv.ident["id"])
    log("   python ptp_link_test.py --mode client")
    log(T(" Durdurmak icin CTRL + C"))
    log("-" * 64)
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        log(T("\nSunucu durduruluyor..."))
    finally:
        srv.shutdown()
    return 0


# --------------------------------------------------------------------------- #
# Gecikme / jitter / kayip
# --------------------------------------------------------------------------- #
class Prober:
    def __init__(self, target, port, timeout, size=PROBE_SIZE):
        fam, sa = parse_addr(target, port, socket.SOCK_DGRAM)
        self.sock = socket.socket(fam, socket.SOCK_DGRAM)
        disable_udp_connreset(self.sock)
        self.sock.connect(sa)
        self.timeout = timeout
        self.pad = b"\x00" * max(0, size - PROBE_HDR)
        self.seq = 0

    def probe(self):
        """Tek yoklama. RTT (ms) ya da kayip ise None dondurur."""
        self.seq = (self.seq + 1) & 0xFFFFFFFF
        seq = self.seq
        t0 = time.perf_counter()
        try:
            self.sock.send(struct.pack(PROBE_FMT, MAGIC, seq, t0) + self.pad)
        except OSError:
            return None
        deadline = t0 + self.timeout
        while True:
            remaining = deadline - time.perf_counter()
            if remaining <= 0:
                return None
            self.sock.settimeout(remaining)
            try:
                data = self.sock.recv(2048)
            except socket.timeout:
                return None
            except OSError:
                # ICMP port unreachable vb. -> kayip say, ama zaman asimini bekle
                time.sleep(max(0.0, deadline - time.perf_counter()))
                return None
            if len(data) >= PROBE_HDR:
                magic, rseq, _ = struct.unpack_from(PROBE_FMT, data)
                if magic in (R_MAGIC, MAGIC) and rseq == seq:  # MAGIC: v1.1 sunuculari
                    return (time.perf_counter() - t0) * 1000.0
            # gec gelen eski yanit -> yoksay, beklemeye devam

    def close(self):
        self.sock.close()


def latency_stats(samples):
    sent = len(samples)
    ok = [r for r in samples if r is not None]
    res = {
        "sent": sent,
        "received": len(ok),
        "loss_pct": round(100.0 * (sent - len(ok)) / sent, 2) if sent else 0.0,
        "rtt_min_ms": None, "rtt_avg_ms": None, "rtt_max_ms": None,
        "rtt_stdev_ms": None, "jitter_ms": None,
    }
    if ok:
        res["rtt_min_ms"] = round(min(ok), 3)
        res["rtt_avg_ms"] = round(statistics.mean(ok), 3)
        res["rtt_max_ms"] = round(max(ok), 3)
        res["rtt_stdev_ms"] = round(statistics.pstdev(ok), 3) if len(ok) > 1 else 0.0
        diffs = [abs(ok[i] - ok[i - 1]) for i in range(1, len(ok))]
        res["jitter_ms"] = round(statistics.mean(diffs), 3) if diffs else 0.0
    return res


def run_latency(target, port, count, interval, timeout):
    prober = Prober(target, port, timeout)
    samples = []
    try:
        t_start = time.perf_counter()
        for i in range(count):
            samples.append(prober.probe())
            lost = samples.count(None)
            with _print_lock:
                sys.stdout.write(T("\r  Yoklama %3d/%d  kayip: %d ") % (i + 1, count, lost))
                sys.stdout.flush()
            wait = t_start + (i + 1) * interval - time.perf_counter()
            if wait > 0:
                time.sleep(wait)
    finally:
        prober.close()
        log("")
    res = latency_stats(samples)
    res.update({"interval_s": interval, "timeout_s": timeout,
                "samples_ms": [None if r is None else round(r, 3) for r in samples]})
    return res


# --------------------------------------------------------------------------- #
# Throughput
# --------------------------------------------------------------------------- #
def _open_stream(target, port, cmd, stream, timeout):
    fam, sa = parse_addr(target, port)
    s = socket.socket(fam, socket.SOCK_STREAM)
    tune_socket(s)  # baglanmadan once: TCP pencere olcegi buna gore belirlenir
    s.settimeout(timeout)
    try:
        s.connect(sa)
    except OSError:
        s.close()
        raise
    send_json_line(s, {"cmd": cmd, "stream": stream})
    return s


def run_throughput(target, port, direction, duration, omit, streams, timeout):
    """direction: 'upload' (client->server) veya 'download' (server->client)."""
    counters = [0] * streams
    stop = threading.Event()
    errors = []
    socks = []
    for i in range(streams):
        socks.append(_open_stream(target, port, direction, i, timeout))

    def rx(i, s):
        mv = memoryview(bytearray(CHUNK))
        s.settimeout(5)
        try:
            while not stop.is_set():
                n = s.recv_into(mv)
                if n == 0:
                    break
                counters[i] += n
        except OSError as exc:
            if not stop.is_set():
                errors.append(T("akis #%d: %s") % (i, exc))

    def tx(i, s):
        payload = memoryview(os.urandom(CHUNK))
        s.settimeout(5)
        try:
            while not stop.is_set():
                counters[i] += s.send(payload)
        except OSError as exc:
            if not stop.is_set():
                errors.append(T("akis #%d: %s") % (i, exc))

    worker = rx if direction == "download" else tx
    threads = [threading.Thread(target=worker, args=(i, s), daemon=True)
               for i, s in enumerate(socks)]
    t_start = time.perf_counter()
    for t in threads:
        t.start()

    total = omit + duration
    if omit <= 0:
        omit_bytes, t_omit = 0, t_start
    else:
        omit_bytes, t_omit = None, None
    last_b, last_t = 0, t_start
    intervals = []
    tick = 1
    while True:
        target_t = t_start + min(tick, total)
        wait = target_t - time.perf_counter()
        if wait > 0:
            time.sleep(wait)
        now = time.perf_counter()
        b = sum(counters)
        elapsed = now - t_start
        warm = t_omit is None
        mbps = (b - last_b) * 8 / max(now - last_t, 1e-9) / 1e6
        if t_omit is None and elapsed >= omit - 1e-3:
            omit_bytes, t_omit = b, now
        if not warm:
            intervals.append(round(mbps, 2))
        log("  [%5.1f s] %8.1f Mbps%s" % (elapsed, mbps, T("  (isinma, sayilmaz)") if warm else ""))
        last_b, last_t = b, now
        if elapsed >= total - 1e-3:
            break
        if not any(t.is_alive() for t in threads):
            break
        tick += 1

    t_end, b_end = time.perf_counter(), sum(counters)
    stop.set()
    for s in socks:
        try:
            if direction == "upload":
                s.shutdown(socket.SHUT_WR)
            else:
                s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            s.close()
        except OSError:
            pass
    for t in threads:
        t.join(timeout=3)

    if t_omit is None:  # test isinma bitmeden sona erdi
        omit_bytes, t_omit = 0, t_start
    measured = max(t_end - t_omit, 1e-9)
    nbytes = b_end - omit_bytes
    res = {
        "direction": direction,
        "streams": streams,
        "duration_s": round(measured, 3),
        "omit_s": omit,
        "bytes": nbytes,
        "total_bytes_incl_warmup": b_end,
        "mbps": round(nbytes * 8 / measured / 1e6, 2),
        "interval_mbps": intervals,
        "interval_min_mbps": min(intervals) if intervals else None,
        "interval_max_mbps": max(intervals) if intervals else None,
        "errors": errors,
    }
    return res


# --------------------------------------------------------------------------- #
# Erisilebilirlik
# --------------------------------------------------------------------------- #
def system_ping(target, count=4):
    if os.name == "nt":
        cmd = ["ping", "-n", str(count), "-w", "1000", target]
        enc = "oem"
    else:
        cmd = ["ping", "-c", str(count), "-W", "1", target]
        enc = "utf-8"
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=count * 2 + 5)
        out = r.stdout.decode(enc, errors="replace")
    except Exception as exc:
        return {"available": False, "error": str(exc)}
    reply_lines = [ln for ln in out.splitlines() if "TTL=" in ln.upper()]
    times = []
    for ln in reply_lines:
        m = re.search(r"[=<]\s*([\d.,]+)\s*ms", ln, re.IGNORECASE)
        if m:
            try:
                times.append(float(m.group(1).replace(",", ".")))
            except ValueError:
                pass
    return {"available": True, "sent": count, "received": len(reply_lines),
            "reachable": len(reply_lines) > 0,
            "times_ms": times}


def tcp_hello(target, port, timeout):
    fam, sa = parse_addr(target, port)
    t0 = time.perf_counter()
    s = socket.socket(fam, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(sa)
        connect_ms = (time.perf_counter() - t0) * 1000
        send_json_line(s, {"cmd": "hello"})
        line, _ = recv_line(s, total=timeout - (time.perf_counter() - t0))  # sure: baglanti + yanit
        info = json.loads(line.decode("utf-8"))
        if not isinstance(info, dict) or not valid_id(info.get("id")):
            raise ValueError(T("gecersiz sunucu yaniti"))
        info = {"ok": True, "id": info["id"], "host": clean_text(info.get("host")),
                "version": clean_text(info.get("version"), 16)}
        info["tcp_connect_ms"] = round(connect_ms, 3)
        return info
    finally:
        s.close()


def _route_hint(target):
    """Hedefe giden yerel IP (yanlis arayuz - ornegin Wi-Fi - tespiti icin)."""
    try:
        fam, sa = parse_addr(target, 1, socket.SOCK_DGRAM)
    except (OSError, ValueError, UnicodeError):
        return None
    s = socket.socket(fam, socket.SOCK_DGRAM)
    try:
        s.connect(sa)
        return s.getsockname()[0].split("%")[0]
    except OSError:
        return None
    finally:
        s.close()


def print_unreachable_help(target, port):
    log("")
    log(T("  Sunucuya ulasilamadi. Kontrol edin:"))
    log(T("   1) Karsi makinede 'python ptp_link_test.py --mode server' calisiyor mu?"))
    log(T("   2) Hedef IP dogru mu? (%s) Sunucu ekranindaki IP listesine bakin.") % target)
    log(T("   3) Windows Guvenlik Duvari: sunucu makinede TCP+UDP %d gelen izni var mi?") % port)
    log(T("      Interneti olmayan ag 'Ortak/Public' profiline duser; izni oraya da verin."))
    log(T("   4) Iki makine ayni alt agda mi? (or. 192.168.2.10 / 192.168.2.20, mask 255.255.255.0)"))
    log(T("   5) Laptopta Wi-Fi acik ve ayni alt agdaysa trafik yanlis arayuzden gidebilir."))
    log(T("   6) Kesif isareti hic gelmiyorsa: kablo / PoE / Tenda kopru baglantisini kontrol edin."))


# --------------------------------------------------------------------------- #
# Otomatik kesif: sunucuyu IP girmeden bul, dogru yolu sec ve dogrula
# --------------------------------------------------------------------------- #
_VIA_RANK = {"yanit": 0, "manuel": 0, "isaret": 1, "yanit-yayin": 2}


def path_rank(p):
    if p["family"] == "IPv4" and p["via"] in ("yanit", "manuel"):
        fam = 0
    elif p["family"] == "IPv6":
        fam = 1
    else:
        fam = 2
    plain_lo = 0 if p["target"] in ("127.0.0.1", "::1") else 1
    return (KIND_RANK.get(p["kind"], 1), fam, plain_lo)


def _make_path(target, family, local, ent, via):
    host = target.split("%")[0]
    own = {e.get("ip") for e in interfaces()}
    kind = "loopback" if host in ("127.0.0.1", "::1") or host in own else iface_kind(ent)
    return {"target": target, "family": family, "local": local,
            "iface": (ent or {}).get("alias") or "?", "kind": kind,
            "speed": (ent or {}).get("speed") or 0, "via": via}


def path_for_target(target, via="manuel"):
    """Elle girilen bir adres icin hangi yerel bagdastiricidan gidilecegini bul."""
    local = _route_hint(target)
    fam = "IPv6" if ":" in target else "IPv4"
    ent = None
    if "%" in target:
        try:
            ent = iface_for_index(int(target.rsplit("%", 1)[1]))
        except ValueError:
            pass
    if ent is None and local:
        ent = iface_for_ip(local)
    return _make_path(target, fam, local, ent, via)


def describe_path(p):
    bits = [p.get("iface") or "?", T(KIND_TEXT.get(p["kind"], p["kind"]))]
    if p.get("speed"):
        bits.append(fmt_speed(p["speed"]))
    return T("%s  <-  yerel %s  [%s]") % (p["target"], p.get("local") or p["family"], " / ".join(bits))


def speed_warning(p):
    """Yanlis / yavas yol uyarisi (yoksa None)."""
    if not p:
        return None
    if p["kind"] == "loopback":
        return T("NOT: sunucu bu makinede (loopback). Gercek PtP linki olculmuyor.")
    if p["kind"] == "wireless":
        return (T("UYARI: trafik Wi-Fi (%s) uzerinden gidiyor; PtP yerine kablosuz ag olculur. "
                "Wi-Fi'i kapatin.") % p["iface"])
    if p["kind"] == "virtual":
        return T("UYARI: trafik sanal bir bagdastiricidan (%s) gidiyor; yanlis yol olabilir.") % p["iface"]
    sp = p.get("speed") or 0
    if p["kind"] == "wired" and 0 < sp < 1e9:
        return (T("UYARI: %s baglanti hizi %s. Sonuc ~%d Mbps ile sinirli kalir "
                "(kablo / port / PoE adaptoru).") % (p["iface"], fmt_speed(sp), sp * 0.94 / 1e6))
    return None


def _add_path(peers, info, sa, local_ip, via):
    host = sa[0].split("%")[0]
    if ":" in host:
        scope = sa[3] if len(sa) > 3 else 0
        target = "%s%%%d" % (host, scope) if host.lower().startswith("fe80") and scope else host
        ent = iface_for_index(scope) if scope else None
        path = _make_path(target, "IPv6", None, ent, via)
    else:
        local = local_ip if local_ip and local_ip != "0.0.0.0" else _route_hint(host)
        path = _make_path(host, "IPv4", local, iface_for_ip(local) if local else None, via)
    peer = peers.setdefault(info["id"], {"id": info["id"], "host": info.get("host"),
                                         "port": info.get("port"), "version": info.get("version"),
                                         "paths": {}})
    paths = peer["paths"]
    old = paths.get(path["target"])
    if old is None and len(paths) >= MAX_PATHS:
        # Yer kalmadi: en az guvenilir turden rastgele birini degistir
        # (dogrulanmamis isaret, soruya gelen yanitin yerini alamaz).
        worst = max(_VIA_RANK[q["via"]] for q in paths.values())
        if worst < _VIA_RANK[via]:
            return
        del paths[random.choice([t for t, q in paths.items() if _VIA_RANK[q["via"]] == worst])]
    if old is None or _VIA_RANK[via] < _VIA_RANK[old["via"]]:
        peer["paths"][path["target"]] = path


def discover(port=DEFAULT_PORT, timeout=1.5, sends=3, beacons=True):
    """Tum bagdastiricilardan kesif sorusu gonder, yanit ve isaretleri topla.
    Donus: [{id, host, port, version, paths: [yol, ...]}]  (en iyi yol once)."""
    nonce = os.urandom(6).hex()
    qpkt = Q_MAGIC + json.dumps({"nonce": nonce, "host": socket.gethostname()}).encode("utf-8")
    senders = []      # (tur, soket, yerel ip, hedefler)
    listeners = []

    def add4(ip, targets):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            disable_udp_connreset(s)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            s.bind((ip, 0))
            s.setblocking(False)
            senders.append(("v4", s, ip, targets))
        except OSError:
            s.close()

    for ip, prefix in _local_v4_list().items():
        add4(ip, _bcast_targets(ip, prefix))
    add4("127.0.0.1", {"127.0.0.1"})
    try:
        s6 = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
        try:
            disable_udp_connreset(s6)
            s6.bind(("::", 0))
            s6.setblocking(False)
            senders.append(("v6", s6, None, None))
        except OSError:
            s6.close()
    except OSError:
        pass
    idxs = _if_indices()
    if beacons:  # sunucunun saniyelik isaretini de dinle (port + 1)
        for fam, addr in ((socket.AF_INET, ("0.0.0.0", port + 1)), (socket.AF_INET6, ("::", port + 1))):
            try:
                b = socket.socket(fam, socket.SOCK_DGRAM)
            except OSError:
                continue
            try:
                if fam == socket.AF_INET6:
                    try:
                        b.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
                    except (OSError, AttributeError):
                        pass
                b.bind(addr)
                if fam == socket.AF_INET6:
                    for idx in idxs:
                        _join_group6(b, idx)
                b.setblocking(False)
                listeners.append(b)
            except OSError:
                b.close()

    def send_round():
        for kind, s, _, targets in senders:
            if kind == "v4":
                for t in targets:
                    try:
                        s.sendto(qpkt, (t, port))
                    except OSError:
                        pass
            else:
                for idx in idxs:
                    _send6(s, qpkt, GROUP6, port, idx)
                    _send6(s, qpkt, "ff02::1", port, idx)
                try:
                    s.sendto(qpkt, ("::1", port, 0, 0))
                except OSError:
                    pass

    local_of = {s: ip for _, s, ip, _ in senders}
    socks = [s for _, s, _, _ in senders] + listeners
    peers = {}
    t_end = time.perf_counter() + timeout
    gap = timeout / (sends + 1)
    next_send, sent = 0.0, 0
    try:
        while socks:
            now = time.perf_counter()
            if now >= t_end:
                break
            if sent < sends and now >= next_send:
                send_round()
                sent += 1
                next_send = now + gap
            wake = min(t_end, next_send) if sent < sends else t_end
            ready, _, _ = select.select(socks, [], [], max(0.0, wake - time.perf_counter()))
            for s in ready:
                try:
                    data, sa = s.recvfrom(4096)
                except OSError:
                    continue
                head = data[:4]
                if head not in (A_MAGIC, B_MAGIC):
                    continue
                try:
                    info = json.loads(data[4:].decode("utf-8"))
                except Exception:
                    continue
                info = clean_peer_info(info, port)
                if info is None or (info["id"] not in peers and len(peers) >= MAX_PEERS):
                    continue
                if head == A_MAGIC:
                    if info.get("nonce") != nonce:
                        continue  # eski / baskasina ait yanit
                    via = "yanit-yayin" if info.get("mode") == "broadcast" else "yanit"
                else:
                    via = "isaret"
                _add_path(peers, info, sa, local_of.get(s), via)
    finally:
        for s in socks:
            s.close()
    out = []
    for peer in peers.values():
        peer["paths"] = sorted(peer["paths"].values(), key=path_rank)
        out.append(peer)
    out.sort(key=lambda p: path_rank(p["paths"][0]))
    return out


def verify_peers(peers, port, want_id=None, skip=(), hello_timeout=2.0, say=None):
    """Adaylari sirayla TCP 'hello' ile dene; id eslesen ilk yolu dondur."""
    say = say or (lambda m: None)
    if want_id:
        peers = sorted(peers, key=lambda p: p["id"] != want_id)
    errors = []
    deadline = time.monotonic() + VERIFY_SECONDS
    # Sirayla her sunucudan bir yol dene: cok adres yayan biri digerlerinin sirasini kapatamasin
    rounds = max((len(peer["paths"]) for peer in peers), default=0)
    order = [(peer, peer["paths"][i]) for i in range(rounds) for peer in peers if i < len(peer["paths"])]
    order.sort(key=lambda c: bool(want_id) and c[0]["id"] != want_id)  # aranan sunucunun tum yollari once
    for peer, p in order:
        if p["target"] in skip:
            continue
        left = deadline - time.monotonic()
        if left <= 0:
            raise LookupError(T("Adaylar sure icinde dogrulanamadi. ") + "; ".join(errors[:4]))
        try:
            hello = tcp_hello(p["target"], peer.get("port") or port, min(hello_timeout, left))
        except Exception as exc:
            errors.append("%s: %s" % (p["target"], exc))
            continue
        if hello.get("id") != peer["id"]:
            errors.append(T("%s: kimlik uyusmadi") % p["target"])
            continue
        return p["target"], hello, p
    raise LookupError(T("Sunucu sinyali alindi ama hicbir adresten TCP baglantisi kurulamadi. ")
                      + "; ".join(errors[:4]))


def find_server(port=DEFAULT_PORT, preferred=None, want_id=None, timeout=1.5, say=None):
    """(hedef, hello, yol) dondurur. Once verilen adresi dener, olmazsa agi tarar."""
    say = say or log
    tried = set()
    if preferred:
        try:
            hello = tcp_hello(preferred, port, 2.0)
            if not want_id or hello.get("id") == want_id:
                return preferred, hello, path_for_target(preferred)
            say(T("  %s baska bir sunucu (id %s); ag taraniyor...") % (preferred, hello.get("id")))
        except Exception as exc:
            say(T("  %s adresine ulasilamadi (%s); ag taraniyor...") % (preferred, exc))
        tried.add(preferred)
    peers = discover(port, timeout)
    if not peers:
        raise LookupError(T("Agda hicbir PtP sunucu sinyali alinamadi "
                          "(karsi makinede sunucu acik mi, kablo / Tenda bagli mi?)."))
    for peer in peers:
        say(T("  Sinyal: %s (id %s) - %d yol") % (peer.get("host"), peer["id"], len(peer["paths"])))
    return verify_peers(peers, port, want_id, tried, say=say)


def link_hint():
    """Kablolu bagdastiricilarin fiziksel baglanti durumu (arama sirasinda ipucu)."""
    wired = {}
    for e in interfaces():
        if iface_kind(e) == "wired":
            wired[e["alias"]] = wired.get(e["alias"]) or bool(e.get("up"))
    if not wired:
        return None
    if not any(wired.values()):
        return (T("Kablolu bagdastirici bagli degil (%s: kablo yok). Kablo / PoE adaptoru / Tenda "
                "bagliligini kontrol edin.") % ", ".join(wired))
    return None


def find_server_forever(port=DEFAULT_PORT, preferred=None, want_id=None, should_stop=lambda: False,
                        say=None, on_attempt=None):
    """Sunucu bulunana kadar durmadan arar (hata vermez). Durdurulursa None dondurur."""
    say = say or log
    shown = set()

    def say_once(msg):
        if msg not in shown:
            shown.add(msg)
            say(msg)

    attempt = 0
    t0 = time.monotonic()
    while not should_stop():
        attempt += 1
        try:
            return find_server(port, preferred, want_id, timeout=1.5, say=say_once)
        except LookupError as exc:
            hint = link_hint()
            say_once("  " + (hint or str(exc)))
            if on_attempt:
                on_attempt(attempt, time.monotonic() - t0, hint or str(exc))
            elif attempt % 15 == 0:
                say(T("  ...hala araniyor (%d. deneme, %d sn)") % (attempt, time.monotonic() - t0))
        end = time.monotonic() + 1.0
        while time.monotonic() < end and not should_stop():
            time.sleep(0.1)
    return None


class PathWatcher(threading.Thread):
    """Arka planda duzenli kesif yapar; ayni sunucuya giden en iyi dogrulanmis yolu tutar."""

    def __init__(self, port, server_id, interval=5.0):
        super().__init__(daemon=True)
        self.port = port
        self.server_id = server_id
        self.interval = interval
        self.best = None
        self._halt = threading.Event()

    def run(self):
        while not self._halt.wait(self.interval):
            try:
                found = discover(self.port, 1.0, 2, beacons=False)
                peers = [p for p in found if p["id"] == self.server_id]
                if not peers and len(found) == 1:   # sunucu yeniden baslatildi -> yeni id
                    self.server_id = found[0]["id"]
                    peers = found
                self.best = verify_peers(peers, self.port, hello_timeout=1.5)[2] if peers else None
            except Exception:
                self.best = None

    def halt(self):
        self._halt.set()


class LiveLink:
    """Canli izleme: her saniye bir pencere yoklama dondurur. 3 sn yanit gelmezse
    yeniden arar; arka plandaki kesif daha iyi (or. kablolu IPv4) bir yol bulursa gecer."""

    def __init__(self, port, target, path, server_id, probes=5, timeout=None,
                 say=None, on_switch=None, watch_interval=5.0):
        self.port, self.target, self.path, self.server_id = port, target, path, server_id
        self.probes = max(1, probes)
        spacing = 1.0 / self.probes
        self.timeout = timeout or (spacing * 0.95 if self.probes > 1 else 1.0)
        self.say = say or log
        self.on_switch = on_switch
        self.watch_interval = watch_interval
        self.prober = None
        self.watcher = None

    def _switch(self, target, path, why):
        self.say(T("[%s] %s -> yeni yol: %s") % (now_str(), why, describe_path(path)))
        w = speed_warning(path)
        if w:
            self.say("  " + w)
        if self.prober:
            self.prober.close()
        self.prober = Prober(target, self.port, self.timeout)
        self.target, self.path = target, path
        if self.on_switch:
            self.on_switch(target, path)

    def windows(self, should_stop=lambda: False):
        spacing = 1.0 / self.probes
        self.prober = Prober(self.target, self.port, self.timeout)
        if self.server_id:
            self.watcher = PathWatcher(self.port, self.server_id, self.watch_interval)
            self.watcher.start()
        dead = 0
        try:
            while not should_stop():
                window = []
                t0 = time.perf_counter()
                for k in range(self.probes):
                    window.append(self.prober.probe())
                    wait = t0 + (k + 1) * spacing - time.perf_counter()
                    if wait > 0:
                        time.sleep(wait)
                yield window
                dead = 0 if any(r is not None for r in window) else dead + 1
                best = self.watcher.best if self.watcher else None
                if dead >= 3:
                    dead = 0
                    self.say(T("[%s] 3 sn yanit yok - baglanti yeniden araniyor...") % now_str())
                    if best and best["target"] != self.target:
                        self._switch(best["target"], best, T("Kesif"))
                        continue
                    try:
                        t, hello, p = find_server(self.port, want_id=self.server_id, timeout=1.2,
                                                  say=self.say)
                    except LookupError as exc:
                        self.say(T("  %s  (aramaya devam ediliyor)") % exc)
                        continue
                    if hello.get("id") and hello["id"] != self.server_id:
                        self.server_id = hello["id"]
                        if self.watcher:
                            self.watcher.server_id = self.server_id
                    if t != self.target:
                        self._switch(t, p, T("Sunucu yeniden bulundu"))
                elif best and best["target"] != self.target and path_rank(best) < path_rank(self.path):
                    self._switch(best["target"], best, T("Daha iyi bir yol bulundu"))
        finally:
            self.close()

    def close(self):
        if self.watcher:
            self.watcher.halt()
            self.watcher = None
        if self.prober:
            self.prober.close()
            self.prober = None


# --------------------------------------------------------------------------- #
# Rapor
# --------------------------------------------------------------------------- #
def _f(v, unit="", nd=2):
    return "-" if v is None else ("%.*f%s" % (nd, v, unit))


def assess(result):
    notes = []
    lat = result.get("latency")
    if lat:
        if lat["received"] == 0:
            notes.append(T("UDP yoklamalarinin hicbiri donmedi: guvenlik duvari UDP %d'yi engelliyor olabilir.")
                         % result["port"])
        else:
            if lat["loss_pct"] > 1:
                notes.append(T("Paket kaybi yuksek (%%%.1f). Hizalama, parazit veya sinyal doygunlugu (TX power) kontrol edin.")
                             % lat["loss_pct"])
            elif lat["loss_pct"] > 0:
                notes.append(T("Az miktarda paket kaybi var (%%%.1f). Canli modda izleyin.") % lat["loss_pct"])
            if lat["rtt_avg_ms"] is not None and lat["rtt_avg_ms"] > 5:
                notes.append(T("Ortalama RTT 150 m PtP icin yuksek (%.1f ms; tipik 1-3 ms).") % lat["rtt_avg_ms"])
            if lat["jitter_ms"] is not None and lat["jitter_ms"] > 2:
                notes.append(T("Jitter yuksek (%.1f ms). Kanal paraziti / yeniden iletim olasi.") % lat["jitter_ms"])
    for key in ("upload", "download"):
        t = result.get(key)
        if not t:
            continue
        if 85 <= t["mbps"] <= 97:
            notes.append(T("%s ~%.0f Mbps: bir Ethernet ucu 100 Mbps'te kilitli olabilir (kablo/port/PoE adaptoru).")
                         % (key.capitalize(), t["mbps"]))
        elif t["mbps"] < 300:
            notes.append(T("%s %.0f Mbps: 11ac PtP icin dusuk. Sinyal (dBm), kanal genisligi (80 MHz) ve parazit kontrol edin.")
                         % (key.capitalize(), t["mbps"]))
        if t["interval_min_mbps"] and t["interval_max_mbps"] and \
                t["interval_min_mbps"] < 0.5 * t["interval_max_mbps"]:
            notes.append(T("%s saniyelik hizlar cok dalgalaniyor (%.0f - %.0f Mbps).")
                         % (key.capitalize(), t["interval_min_mbps"], t["interval_max_mbps"]))
    up, down = result.get("upload"), result.get("download")
    if up and down and min(up["mbps"], down["mbps"]) < 0.6 * max(up["mbps"], down["mbps"]):
        notes.append(T("Upload/Download arasinda belirgin asimetri var: bir uctaki sinyal/TX power veya hizalama farkli olabilir."))
    warn = speed_warning(result.get("path"))
    if warn:
        notes.insert(0, warn)
    if not notes:
        notes.append(T("Belirgin bir sorun tespit edilmedi."))
    return notes


def print_summary(result):
    W = 64
    log("")
    log("=" * W)
    log(T(" OZET RAPOR  -  %s") % result["timestamp"])
    log("=" * W)
    log(T(" Hedef          : %s:%d  (%s)") % (result["target"], result["port"],
                                         result.get("server_host") or "?"))
    if result.get("path"):
        log(T(" Yol            : %s") % describe_path(result["path"]))
    elif result.get("local_ip"):
        log(T(" Kaynak arayuz  : %s") % result["local_ip"])
    sp = result.get("system_ping")
    if sp and sp.get("available"):
        log(T(" Sistem ping    : %d/%d yanit") % (sp["received"], sp["sent"]))
    lat = result.get("latency")
    if lat:
        log("-" * W)
        log(T(" GECIKME (UDP, %d yoklama)") % lat["sent"])
        log(T("   RTT min/ort/max : %s / %s / %s ms") % (_f(lat["rtt_min_ms"]), _f(lat["rtt_avg_ms"]),
                                                   _f(lat["rtt_max_ms"])))
        log(T("   Jitter          : %s ms   (std sapma %s ms)") % (_f(lat["jitter_ms"]),
                                                            _f(lat["rtt_stdev_ms"])))
        log(T("   Paket kaybi     : %%%.2f  (%d/%d yanit)") % (lat["loss_pct"], lat["received"], lat["sent"]))
    for key, label in (("upload", "UPLOAD   (Client -> Server)"),
                       ("download", "DOWNLOAD (Server -> Client)")):
        t = result.get(key)
        if not t:
            continue
        log("-" * W)
        log(" %s" % label)
        log(T("   Ortalama hiz    : %.1f Mbps   (%d paralel akis)") % (t["mbps"], t["streams"]))
        log(T("   Aktarilan veri  : %s  /  %.1f s") % (fmt_bytes(t["bytes"]), t["duration_s"]))
        log(T("   Saniyelik min/max: %s / %s Mbps") % (_f(t["interval_min_mbps"], nd=1),
                                                   _f(t["interval_max_mbps"], nd=1)))
        if t["errors"]:
            log(T("   Hatalar         : %s") % "; ".join(t["errors"][:3]))
    log("-" * W)
    log(T(" DEGERLENDIRME"))
    for n in result["assessment"]:
        log("   * %s" % n)
    log("=" * W)


def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        log(T(" Sonuclar kaydedildi: %s") % os.path.abspath(path))
    except OSError as exc:
        log(T(" HATA: JSON kaydedilemedi: %s") % exc)


# --------------------------------------------------------------------------- #
# CLIENT
# --------------------------------------------------------------------------- #
def run_client(args):
    tests = [t.strip().lower() for t in args.tests.split(",") if t.strip()]
    log("=" * 64)
    log(T(" Local PtP Link Tester v%s  -  CLIENT (tam test)") % VERSION)
    log("=" * 64)

    # 1) Sunucuyu bul + dogrula
    log(T("[1/4] Sunucu araniyor / dogrulaniyor%s")
        % ((T(" (once %s)") % args.target) if args.target else T(" (otomatik kesif)")))
    log(T("  Bulunana kadar durmadan aranir. Vazgecmek icin CTRL + C"))
    target, hello, path = find_server_forever(args.port, preferred=args.target, say=log)
    result = {
        "tool": "ptp_link_test", "version": VERSION, "mode": "client",
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "client_host": socket.gethostname(),
        "target": target, "port": args.port, "path": path,
        "local_ip": path.get("local"), "server_id": hello.get("id"),
        "server_host": hello.get("host"), "server_version": hello.get("version"),
        "tcp_connect_ms": hello.get("tcp_connect_ms"),
        "settings": {"duration_s": args.duration, "omit_s": args.omit, "streams": args.streams,
                     "count": args.count, "interval_s": args.interval,
                     "timeout_s": args.timeout, "tests": tests},
    }
    log(T("  Sunucu      : %s (v%s, id %s), TCP baglanti %.2f ms")
        % (hello.get("host"), hello.get("version"), hello.get("id"), hello.get("tcp_connect_ms", 0)))
    log(T("  Yol         : %s") % describe_path(path))
    warn = speed_warning(path)
    if warn:
        log("  " + warn)
    if not args.no_ping:
        sp = system_ping(target)
        result["system_ping"] = sp
        if sp.get("available"):
            log(T("  Sistem ping : %d/%d yanit%s") % (
                sp["received"], sp["sent"],
                ("  (%s ms)" % ", ".join("%g" % x for x in sp["times_ms"])) if sp["times_ms"] else ""))
            if sp["received"] == 0:
                log(T("  Not: ICMP (ping) karsi tarafta engelli olabilir; TCP/UDP testleri bundan bagimsizdir."))
        else:
            log(T("  Sistem ping calistirilamadi: %s") % sp.get("error"))

    try:
        if "latency" in tests:
            log(T("[2/4] Gecikme / jitter / kayip testi (%d yoklama, %.0f ms aralik)")
                % (args.count, args.interval * 1000))
            result["latency"] = run_latency(target, args.port, args.count,
                                            args.interval, args.timeout)
        else:
            log(T("[2/4] Gecikme testi atlandi"))

        if "upload" in tests:
            log(T("[3/4] Upload testi (%d s + %d s isinma, %d akis)")
                % (args.duration, args.omit, args.streams))
            result["upload"] = run_throughput(target, args.port, "upload", args.duration,
                                              args.omit, args.streams, args.connect_timeout)
            time.sleep(0.5)
        else:
            log(T("[3/4] Upload testi atlandi"))

        if "download" in tests:
            log(T("[4/4] Download testi (%d s + %d s isinma, %d akis)")
                % (args.duration, args.omit, args.streams))
            result["download"] = run_throughput(target, args.port, "download", args.duration,
                                                args.omit, args.streams, args.connect_timeout)
        else:
            log(T("[4/4] Download testi atlandi"))
    except KeyboardInterrupt:
        log(T("\nTest kullanici tarafindan durduruldu; o ana kadarki sonuclar raporlaniyor."))
    except OSError as exc:
        log(T("\nHATA: test sirasinda baglanti sorunu: %s") % exc)
        result["error"] = str(exc)

    result["assessment"] = assess(result)
    print_summary(result)
    if args.save_json:
        save_json(args.save_json, result)
    if args.live_after:
        log("")
        return run_live(args, target, path, hello.get("id"))
    return 0


# --------------------------------------------------------------------------- #
# LIVE
# --------------------------------------------------------------------------- #
def _quality(stats):
    if stats["received"] == 0:
        return "YANIT YOK"
    loss, avg, jit = stats["loss_pct"], stats["rtt_avg_ms"], stats["jitter_ms"] or 0
    if loss == 0 and avg < 3 and jit < 1:
        return "MUKEMMEL"
    if loss <= 10 and avg < 6 and jit < 3:
        return "IYI"
    if loss <= 30 and avg < 20:
        return "ORTA"
    return "KOTU"


def run_live(args, target=None, path=None, server_id=None):
    probes = max(1, args.live_probes)
    spacing = 1.0 / probes
    timeout = min(args.timeout, spacing * 0.95) if probes > 1 else args.timeout
    if target is None:
        log(T("Sunucu araniyor%s...") % ((T(" (once %s)") % args.target) if args.target else ""))
        log(T("  Bulunana kadar durmadan aranir. Vazgecmek icin CTRL + C"))
        target, hello, path = find_server_forever(args.port, preferred=args.target, say=log)
        server_id = hello.get("id")
    link = LiveLink(args.port, target, path, server_id, probes, timeout, say=log)
    all_samples = []
    seconds = []
    log("=" * 78)
    log(T(" CANLI IZLEME  -  hedef %s:%d   (%d yoklama/sn, zaman asimi %.0f ms)")
        % (target, args.port, probes, timeout * 1000))
    log(T(" Yol: %s") % describe_path(path))
    warn = speed_warning(path)
    if warn:
        log(" " + warn)
    log(T(" Baglanti koparsa / daha iyi yol cikarsa otomatik yeniden aranir. Cikis: CTRL + C"))
    log("=" * 78)
    log(T(" Saat      RTT ort  (min / max)      Jitter   Kayip   Top.kayip  Durum"))
    try:
        for window in link.windows():
            all_samples.extend(window)
            st = latency_stats(window)
            cum = latency_stats(all_samples)
            seconds.append({"time": now_str(), "rtt_avg_ms": st["rtt_avg_ms"],
                            "jitter_ms": st["jitter_ms"], "loss_pct": st["loss_pct"]})
            if st["received"]:
                log(" %s  %6.2f ms (%5.2f / %6.2f)  %6.2f ms  %5.1f%%  %6.2f%%    %s"
                    % (now_str(), st["rtt_avg_ms"], st["rtt_min_ms"], st["rtt_max_ms"],
                       st["jitter_ms"], st["loss_pct"], cum["loss_pct"], T(_quality(st))))
            else:
                log(T(" %s       -- ms (  --  /   --  )      -- ms  %5.1f%%  %6.2f%%    YANIT YOK")
                    % (now_str(), st["loss_pct"], cum["loss_pct"]))
    except KeyboardInterrupt:
        pass
    finally:
        link.close()
    cum = latency_stats(all_samples)
    log("-" * 78)
    log(T(" Canli izleme ozeti: %d sn, %d yoklama, kayip %%%.2f, RTT ort %s ms, jitter %s ms")
        % (len(seconds), cum["sent"], cum["loss_pct"], _f(cum["rtt_avg_ms"]), _f(cum["jitter_ms"])))
    if args.save_json:
        path = args.save_json
        if args.mode == "client":  # client raporunun uzerine yazma
            root, ext = os.path.splitext(path)
            path = root + "_live" + (ext or ".json")
        save_json(path, {
            "tool": "ptp_link_test", "version": VERSION, "mode": "live",
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "client_host": socket.gethostname(), "target": link.target, "port": args.port,
            "path": link.path, "probes_per_second": probes, "summary": cum, "per_second": seconds,
        })
    return 0


def run_discover(args):
    log(T("Kesif sinyali gonderiliyor (tum bagdastiricilar, IPv4 yayin + IPv6 coklu yayin)..."))
    peers = discover(args.port, 2.0)
    if not peers:
        log(T("Hicbir sunucu bulunamadi."))
        print_unreachable_help(T("(otomatik)"), args.port)
        return 1
    for peer in peers:
        log(T("Sunucu %s  (id %s, v%s)") % (peer.get("host"), peer["id"], peer.get("version")))
        for p in peer["paths"]:
            log("   %-11s %s" % (T(p["via"]), describe_path(p)))
    try:
        target, hello, path = verify_peers(peers, args.port)
        log(T("Dogrulanan en iyi yol: %s") % describe_path(path))
        warn = speed_warning(path)
        if warn:
            log(warn)
    except LookupError as exc:
        log(T("HATA: %s") % exc)
        return 1
    return 0


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def build_parser():
    p = argparse.ArgumentParser(
        description=T("Local PtP Link Tester - internetsiz yerel ag hiz/gecikme testi (Tenda O9 PtP)."),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("--mode", required=True, choices=["server", "client", "live", "discover"],
                   help=T("server: dinle | client: tam test | live: canli izleme | discover: sunuculari listele"))
    p.add_argument("--target", help=T("Sunucu IP'si (istege bagli; verilmezse / ulasilamazsa otomatik bulunur)"))
    p.add_argument("--port", type=int, default=DEFAULT_PORT, help=T("TCP+UDP port"))
    p.add_argument("--bind", default="0.0.0.0", help=T("Sunucu dinleme adresi"))
    p.add_argument("--duration", type=int, default=10, help=T("Her hiz testinin olcum suresi (sn)"))
    p.add_argument("--omit", type=int, default=1, help=T("Hiz testinde sayilmayan isinma suresi (sn)"))
    p.add_argument("--streams", type=int, default=4, help=T("Paralel TCP akis sayisi"))
    p.add_argument("--count", type=int, default=50, help=T("Gecikme testi yoklama sayisi"))
    p.add_argument("--interval", type=float, default=0.1, help=T("Yoklamalar arasi sure (sn)"))
    p.add_argument("--timeout", type=float, default=1.0, help=T("Yoklama zaman asimi (sn)"))
    p.add_argument("--connect-timeout", type=float, default=5.0, help=T("TCP baglanti zaman asimi (sn)"))
    p.add_argument("--tests", default="latency,upload,download",
                   help=T("Calistirilacak testler (virgulle): latency,upload,download"))
    p.add_argument("--no-ping", action="store_true", help=T("Sistem ping kontrolunu atla"))
    p.add_argument("--live-probes", type=int, default=5, help=T("Canli modda saniyedeki yoklama sayisi"))
    p.add_argument("--live-after", action="store_true", help=T("Client testinden sonra canli izlemeye gec"))
    p.add_argument("--save-json", metavar=T("DOSYA"), help=T("Sonuclari JSON dosyasina kaydet"))
    p.add_argument("--lang", choices=["auto", "tr", "en"], default="auto",
                   help=T("Dil: auto = Windows dili Turkce ise Turkce, degilse Ingilizce"))
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    return p


def main(argv=None):
    setup_console()
    if hasattr(signal, "SIGBREAK"):  # Windows: CTRL+BREAK da CTRL+C gibi temiz kapansin
        signal.signal(signal.SIGBREAK, signal.default_int_handler)
    pre = argparse.ArgumentParser(add_help=False, allow_abbrev=False)  # --help de secilen dilde ciksin
    pre.add_argument("--lang", choices=["auto", "tr", "en"], default="auto")
    set_lang(pre.parse_known_args(argv)[0].lang)
    args = build_parser().parse_args(argv)
    if args.target and not is_valid_target(args.target):
        log(T("HATA: --target gecerli bir IP adresi olmali (or. 192.168.2.10 veya fe80::1%12)."))
        return 2
    if not 1 <= args.streams <= MAX_STREAMS or not 1 <= args.duration < MAX_STREAM_SECONDS \
            or args.count < 1 or args.interval <= 0:
        log(T("HATA: --streams 1-%d, --duration 1-%d, --count >= 1 ve --interval > 0 olmali.")
            % (MAX_STREAMS, MAX_STREAM_SECONDS - 1))
        return 2
    try:
        if args.mode == "server":
            return run_server(args)
        if args.mode == "client":
            return run_client(args)
        if args.mode == "discover":
            return run_discover(args)
        return run_live(args)
    except KeyboardInterrupt:
        log(T("\nDurduruldu."))
        return 130


if __name__ == "__main__":
    sys.exit(main())
