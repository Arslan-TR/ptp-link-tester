<p align="center"><img src="assets/banner.png" alt="PtP Link Tester: a wireless link between two dish antennas" width="100%"></p>

<p align="center"><b>Measures the real speed, latency and loss of the link between two computers, without internet.</b></p>

<p align="center">İki bilgisayar arasındaki hattı internetsiz test edin.</p>

<p align="center"><b>English</b> · <img src="assets/flag-tr.svg" alt="🇹🇷" height="14"> <a href="README.tr.md"><b>Türkçe README (tam sürüm)</b></a></p>

<p align="center">
  <a href="https://github.com/Arslan-TR/ptp-link-tester/releases/latest"><img src="https://img.shields.io/github/v/release/Arslan-TR/ptp-link-tester?label=latest%20release&color=2568f0" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-16296b" alt="Windows 10 | 11">
  <img src="https://img.shields.io/badge/Python-3.8%2B-16296b" alt="Python 3.8+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-16296b" alt="MIT"></a>
</p>

<p align="center"><img src="assets/screenshot-en.png" alt="Program window: speed, latency, jitter and packet loss cards" width="820"><br><sub>The values on the screen are examples.</sub></p>

## What does it measure?

> <img src="assets/flag-tr.svg" alt="🇹🇷" height="14"> **Ne ölçer?** İki bilgisayar arasındaki hattın hızını, gecikmesini, jitter'ını ve paket kaybını.

| Metric | What it shows |
|---|---|
| **Download / Upload** (Mbps) | The real speed the link carries in each direction |
| **Latency / RTT** (ms) | Round-trip time of a packet (min / avg / max) |
| **Jitter** (ms) | How much the latency varies |
| **Packet loss** (%) | Share of probes lost on the way |

- **Finds the other computer by itself**, no IP address needed.
- **Live monitor** shows the link second by second while you turn the antenna.
- **Uses no internet, DNS or Speedtest server**; it works only on the local network.
- **Needs no extra packages**: Python standard library only. The portable package already includes Python.
- **Turkish and English**: the language follows Windows and can be changed in the program.

<p align="center"><img src="assets/topology-en.png" alt="Desktop PC, Ethernet, bridge 1, 5 GHz wireless link, bridge 2, Ethernet, laptop" width="100%"></p>

It was written for and tried on a Tenda O9 5 GHz bridge, and works on any wired or wireless link inside the same local network.

### PtP or PTP?

The names look alike, but they are different subjects. This program measures **link performance**; it does not sync clocks.

<p align="center"><img src="assets/ptp-en.png" alt="PtP is a point-to-point link and this program measures it. PTP is a clock sync protocol and is not what this program does." width="100%"></p>

> **Security:** Server mode has no authentication and no encryption; anyone who can reach the port can start a test. Run it only on a local network you trust, do not open the port to the internet, and close it when you are done.

> **Use the same version on both computers.** A v1.1 client connected to a v1.2 or newer server shows 100% loss in the latency test.

---

## Download and use (no installation)

> <img src="assets/flag-tr.svg" alt="🇹🇷" height="14"> **İndir ve kullan:** ZIP'i bir klasöre çıkarın, `BASLAT-START.bat` dosyasına çift tıklayın. Kurulum gerekmez, program Windows Türkçe ise Türkçe açılır.

**[Download the latest release](https://github.com/Arslan-TR/ptp-link-tester/releases/latest)**, extract the ZIP file to a folder and double-click **`BASLAT-START.bat`**.

| File | Best for |
|---|---|
| `PtP-Link-Tester-…-offline-win64.zip` (~14 MB) | **Recommended.** Python is included; no internet or installation needed. 64-bit Windows 10/11 |
| `PtP-Link-Tester-….zip` (~1 MB) | Computers that already have Python. If it is missing, the script offers to download it |

`BASLAT-START.bat` checks the program files, Python 3.8+ and tkinter, port 52010 and the firewall permission. If there is no suitable Python, it asks you, downloads the official package from python.org (~35 MB), verifies its SHA-256 and extracts it only into the `runtime` folder here. It installs nothing on the system and needs no administrator rights. To remove everything, delete the folder (if you gave the firewall permission in the window, press **Remove Permission** first).

- Check only: `BASLAT-START.bat --check`
- Command line tool: `BASLAT-START.bat --mode client`
- Windows may show "Windows protected your PC" because the files are not signed. If you downloaded them from this page, choose **More info → Run anyway**. You can compare the file with `SHA256SUMS.txt` on the release page.

### Test in three steps

> <img src="assets/flag-tr.svg" alt="🇹🇷" height="14"> **Üç adımda test:** iki bilgisayarda da programı açın, birinde **Sunucu**, diğerinde **Hız Testi** seçin.

1. Extract the package on **both computers**, double-click `BASLAT-START.bat` and press **Allow in Firewall** once.
2. On one of them choose **Server (other end)** and press **Start Server**.
3. On the other, with **Speed Test** chosen, press **Start Test**.

Short guide for the second computer: [SECOND_PC.md](SECOND_PC.md) · <img src="assets/flag-tr.svg" alt="🇹🇷" height="14"> [IKINCI_BILGISAYAR.md](IKINCI_BILGISAYAR.md)

### What does the scene at the top show?

The beam between the two dishes is not decoration, it shows the measurement:

| Picture | Meaning |
|---|---|
| Dashed line | No connection, or the test has not started |
| Waves leaving the dish | Searching for the other end, or the server is sending its signal |
| Flowing beam | A speed test is running; it flows in the direction of the data |
| Vertical bars | Each bar is one latency probe (one second in the live monitor); a longer bar means higher latency |
| Thick red bar | Lost probe |

While latency is being measured the scene stays still on purpose, so that drawing does not affect the result.

---

## 1. Overview

Files: `ptp_link_test.py` is the measuring engine and command line tool, `ptp_gui.pyw` is the desktop window.

| Part | Protocol | What it measures |
|---|---|---|
| **TCP data stream** (port 52010) | 4 parallel TCP connections by default, 4 MB socket buffer, 256 KB blocks | Upload (client→server) and download (server→client) in Mbps |
| **UDP echo** (same port 52010) | Numbered, timestamped 64-byte probes | RTT, jitter, packet loss |
| **Control** | The first line of each TCP connection is a JSON header (`hello` / `upload` / `download`) | Server version, TCP connect time |

How it measures:
- **Throughput:** The first second (`--omit`) is *warm-up* because of TCP slow start and is not counted. Speed is the byte difference in the window after warm-up. Per-second values are printed live, with min/max in the report. On loopback the tool measured about 95 Gbps, so Python is not the bottleneck on a 450–600+ Mbps link.
- **Jitter:** Mean absolute difference between consecutive successful RTTs (RFC 3550 style). Standard deviation is reported too.
- **Packet loss:** Share of probes that do not return within the timeout (`--timeout`, 1 s by default).
- **Reachability:** System `ping` (information only; the test goes on if ICMP is blocked) plus a TCP `hello` handshake (required).

### 1.1 Automatic discovery

You do not need to enter an IP address. While the server is running, the client:

1. **Sends a signal:** a `PTPQ` question from *all* network adapters (IPv4 broadcast `255.255.255.255` + subnet broadcast, IPv6 link-local multicast `ff02::7074:7031`). The server also sends a `PTPB` beacon every second (port + 1 = 52011).
2. **Collects replies:** the server answers with its own random `id`. For each reply the tool records the adapter (name, wired / wireless / virtual, link speed).
3. **Picks the best path:** wired Ethernet → unknown → Wi-Fi → virtual (WSL/Hyper-V/Tailscale) → this computer; on the same adapter IPv4 first, then IPv6 link-local.
4. **Verifies it:** sends a TCP `hello` to that address; if the returned `id` differs from the one in the signal, the address is not used.

**Works even with no IP setup:** if the two computers are in different subnets (e.g. one is `192.168.1.x`, the other `169.254.x.x`), IPv6 link-local addresses (`fe80::…%N`) still connect two Windows computers on the same cable or bridge.

**Keeps looking for a connection:**
- In the speed test, the server identity is verified again before each step (latency, upload, download); if there is no answer, the network is scanned again.
- In live mode, the connection is searched again after 3 seconds without a reply. A background discovery runs every 5 seconds and switches to a better path if one appears (e.g. wired instead of Wi-Fi).

**Warnings:** if the chosen path is Wi-Fi, a virtual adapter or Ethernet below 1 Gbps (e.g. a cable stuck at 100 Mbps), the report and the "Connection path" line show a warning.

### 1.2 Language

- **Automatic:** Turkish if Windows is in Turkish, otherwise English.
- **Window:** choose *Otomatik / Auto*, *Türkçe* or *English* at the top right. The choice is remembered. It cannot be changed while a test or the server is running.
- **Command line:** `--lang tr`, `--lang en` or `--lang auto`.

---

## 2. Preparation (once)

### 2.1 IP addresses
Not required thanks to automatic discovery, but static IPs are the fastest and most trouble-free way. Without internet/DHCP, give both computers a **static IP in the same subnet**. Example (the Tenda O9 management IP is usually `192.168.2.1`, so the same subnet is used; pick addresses that do not clash with your device):

| Computer | IP | Mask | Gateway |
|---|---|---|---|
| Desktop PC | `192.168.2.10` | `255.255.255.0` | empty |
| Laptop | `192.168.2.20` | `255.255.255.0` | empty |

> If a router gives out addresses by DHCP, static IPs are not needed.
> `169.254.x.x` on the server screen means the adapter got no IP address.

### 2.2 Wi-Fi on the laptop
**Turn the laptop's Wi-Fi off** during the test (or make sure it is in another subnet). Otherwise traffic may use Wi-Fi instead of the PtP link. The **"Path"** line in the client output shows which adapter is used; it should be your Ethernet adapter.

### 2.3 Windows Firewall (on both computers)
**Easiest way:** press **Allow in Firewall** in the window and accept the administrator prompt. It allows TCP 52010, UDP 52010 and UDP 52011 (beacon) only from the **local network**. When you are done, **Remove Permission** deletes these rules.

Windows may show a permission window when the server first opens. Allow **both "Private" and "Public" networks**: networks without internet usually get the *Public* profile, so allowing only "Private" blocks the connection.

<details>
<summary><b>Add or delete the rules by hand</b> (PowerShell as administrator)</summary>

To add them:

```powershell
netsh advfirewall firewall add rule name="PtP Link Tester TCP" dir=in action=allow protocol=TCP localport=52010 remoteip=localsubnet,169.254.0.0/16,fe80::/10
```

```powershell
netsh advfirewall firewall add rule name="PtP Link Tester UDP" dir=in action=allow protocol=UDP localport=52010 remoteip=localsubnet,169.254.0.0/16,fe80::/10
```

So that the client can also hear the server beacon (optional):

```powershell
netsh advfirewall firewall add rule name="PtP Link Tester Isaret" dir=in action=allow protocol=UDP localport=52011 remoteip=localsubnet,169.254.0.0/16,fe80::/10
```

To delete the rules you added by hand:

```powershell
netsh advfirewall firewall delete rule name="PtP Link Tester TCP"
```

```powershell
netsh advfirewall firewall delete rule name="PtP Link Tester UDP"
```

```powershell
netsh advfirewall firewall delete rule name="PtP Link Tester Isaret"
```

</details>

The client needs no rule for outgoing connections. The tool runs without administrator rights.

---

## 3A. Using the window (easiest)

If you extracted the ZIP package, `BASLAT-START.bat` is enough. To run from source, copy the whole folder to **both computers** and **double-click `ptp_gui.pyw`**. No console window opens. From the command line:

```powershell
python ptp_gui.pyw
```

1. Press **Allow in Firewall** once **on both computers**.
2. **Server computer:** choose "Server (other end)" and press **Start Server**. It starts broadcasting its identity signal and lists the connected adapters and their speeds.
3. **Other computer:** with "Speed Test" chosen and **"Find the server automatically"** ticked, press **Start Test**. The address found is written to Target IP, and the "Connection path" line shows the adapter used. **Search** lists all servers and paths without starting a test. If you untick the box, the IP you typed is tried first and the network is scanned if it cannot be reached.
4. Latency, upload and download run one after another. The cards are coloured (green = good, orange = borderline, red = problem) and an assessment appears below them. **Save JSON** saves the result.
5. **Alignment / TX power:** choose "Live Monitor" and press **Start Monitor**. RTT, jitter and loss update every second with an EXCELLENT / GOOD / FAIR / POOR label. In the graph, RTT is the blue line and lost probes are red lines; the beam at the top shows the same data.

The last values and the language are kept in `ptp_gui_settings.json`. The window uses only the Python standard library (tkinter).

## 3B. Using the command line

<details>
<summary><b>Show the steps and options</b></summary>

Copy `ptp_link_test.py` to **both computers** and open PowerShell in its folder.

### Step 1: Desktop PC (server)

```powershell
python ptp_link_test.py --mode server
```

It lists the connected adapters and starts broadcasting its signal. Keep the window open.

### Step 2: Laptop (full test + summary)

Without an IP (automatic discovery):

```powershell
python ptp_link_test.py --mode client
```

To only list the servers and paths that are visible:

```powershell
python ptp_link_test.py --mode discover
```

With `--target`, that address is tried first and the network is scanned if it cannot be reached:

```powershell
python ptp_link_test.py --mode client --target 192.168.2.10
```

Order: reachability → 50 latency/jitter/loss probes → 10 s upload → 10 s download → **summary + assessment**.

To save the result as JSON:

```powershell
python ptp_link_test.py --mode client --save-json result.json
```

### Step 3: Live alignment / TX power

```powershell
python ptp_link_test.py --mode live
```

Prints one line per second: `RTT avg (min/max) | Jitter | Loss | Total loss | Status (EXCELLENT/GOOD/FAIR/POOR/NO REPLY)`. Watch it while turning the antenna or changing TX power. `CTRL + C` exits and prints a summary (`--save-json` also saves the per-second data).

### Test and live mode in one command

```powershell
python ptp_link_test.py --mode client --live-after
```

> The roles can be swapped: run the server on the laptop and the client on the PC. "Upload" is always client→server.

### Useful options

| Option | Default | Meaning |
|---|---|---|
| `--lang` | `auto` | `tr`, `en` or `auto` (Windows language) |
| `--port` | 52010 | TCP+UDP port (the same on both sides) |
| `--duration` | 10 | Measuring time of each speed test (s, at most 599) |
| `--omit` | 1 | Warm-up time that is not counted (s) |
| `--streams` | 4 | Parallel TCP streams (at most 32). Try 8 if the link is not filled, 1 for single-stream behaviour |
| `--count` / `--interval` | 50 / 0.1 | Number of latency probes / time between them (s) |
| `--timeout` | 1.0 | Probe timeout (s) |
| `--tests` | `latency,upload,download` | Speed only, for example: `--tests upload,download` |
| `--live-probes` | 5 | Probes per second in live mode |
| `--no-ping` | – | Skip the system ping step |
| `--save-json FILE` | – | Save the results with date and time to JSON |

Long endurance test (60 s, 8 streams):

```powershell
python ptp_link_test.py --mode client --duration 60 --streams 8 --save-json long_test.json
```

</details>

---

## 4. Reading the results (rough guide for 150 m, 11ac, 23 dBi PtP)

| Metric | Good | Acceptable | Problem |
|---|---|---|---|
| Throughput (80 MHz, 2x2) | 450–600+ Mbps | 300–450 Mbps | < 300 Mbps, or stuck at ~94 Mbps |
| Average RTT | 1–3 ms | 3–6 ms | > 6 ms, or frequent spikes |
| Jitter | < 1 ms | 1–2 ms | > 2 ms |
| Packet loss | 0% | < 0.5% | > 1% |

---

## 5. Checklist for low speed / high jitter

> <img src="assets/flag-tr.svg" alt="🇹🇷" height="14"> **Hız düşük mü?** Kontrol listesinin Türkçesi [Türkçe README'de](README.tr.md#5-düşük-hız--yüksek-jitter-hızlı-kontrol-listesi).

**Cable and Ethernet**
- [ ] If the result is **stuck at ~90–95 Mbps**, one Ethernet link has dropped to 100 Mbps. *Network Connections → adapter → Status → Speed* must show **1.0 Gbps**. Check the cable (Cat5e/Cat6, all 8 wires), the RJ45 plugs, the LAN port of the PoE adapter and of the bridge. Try a short, known-good cable, one link at a time.
- [ ] Look for moisture, oxidised connectors or crushed spots on outdoor cable.
- [ ] Make sure the **PoE** and **LAN** ports of the PoE adapter are not swapped.

**Wireless (Tenda O9 web page)**
- [ ] **Signal level:** aim for about **-50 to -65 dBm**. At 150 m with 23 dBi antennas, a signal **stronger than -40 dBm** saturates the receiver, which lowers speed and raises jitter. **Lower the TX power.**
- [ ] **SNR / noise:** if the noise floor is high (e.g. -75 dBm instead of -85 dBm), **change the channel** (try 149/153/157/161/165) and look for a free one with the site survey.
- [ ] Is the **channel width 80 MHz**? Do not expect 450+ Mbps at 20/40 MHz. With much interference 40 MHz can be *more stable*; decide by the jitter.
- [ ] **Alignment:** in live mode, fine-tune horizontally, then vertically, until loss is 0% and RTT is lowest and steady.
- [ ] **Fresnel zone:** no trees, roofs or building edges on the path. At 150 m and 5.8 GHz the radius is about 1.4 m at the midpoint; raise the antennas if needed.
- [ ] **Firmware is current** on both ends and the modes are right (AP ↔ Client/Station).
- [ ] **Upload/download differ:** compare TX power and signal at both ends. One side may be saturated and the other weak.

**Computers**
- [ ] The laptop is **plugged in** with the "High performance" power plan. Turn off *Energy Efficient Ethernet (EEE)* / *Green Ethernet* on the Ethernet adapter.
- [ ] The laptop's **Wi-Fi is off** (the "Path" line shows Ethernet).
- [ ] VPNs, antivirus network filters and heavy background downloads are off during the test.
- [ ] First connect the two computers **directly with one cable** and test. This shows the limit of the computers themselves (about 940 Mbps expected), so you can tell whether the bridge or a computer is the problem.
- [ ] If the speed is below the limit, try `--streams 8`. If one stream (`--streams 1`) is slow and many are fast, the cause is latency/window size, not link capacity.

**If it does not connect**
- [ ] If the server says "could not open port" (WinError 10013), Windows may have reserved the port for Hyper-V / WSL / Docker. Check with `netsh int ipv4 show excludedportrange protocol=udp` and choose another port, **the same one on both computers**.
- [ ] Is the server running, is the IP right, are both computers in the same subnet?
- [ ] Is the firewall permission on the server computer also given for the **Public** profile? (See 2.3)
- [ ] If the latency test shows 100% loss but the speed test works, either UDP 52010 is blocked or the two computers run different versions.
- [ ] If system ping gets 0 replies but TCP `hello` works, ICMP is blocked. This does not affect the test.

---

## License

[MIT](LICENSE)

---

<p align="center"><img src="assets/flag-tr.svg" alt="🇹🇷" height="14"> Türkiye'den sevgiler · <a href="README.tr.md">Türkçe README</a></p>
