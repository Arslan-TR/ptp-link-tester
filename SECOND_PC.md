# Guide for the second computer (the side that runs the test)

[Türkçe](IKINCI_BILGISAYAR.md) | **English**

This folder was copied to the computer at the other end of the PtP link. This computer **starts the test**. The other computer runs in **Server** mode.

---

## 1. What you need

- **Easiest:** use the `offline-win64` package. Python is included; just double-click `BASLAT-START.bat` and skip the Python steps here.
- If you copied only the program files: **Python 3.8 or newer.** To check, in PowerShell:

  ```powershell
  python --version
  ```

  If it is missing, install it from python.org while you have internet, and tick **"Add python.exe to PATH"** in the installer. No other package is needed.
- These two files in the same folder: `ptp_link_test.py` and `ptp_gui.pyw`. Use the same version on both computers.

## 2. Prepare the connection

1. Plug the cable into the **LAN port of the PoE adapter**. **Never plug a computer into the PoE port.**
2. **Turn Wi-Fi off.** If it stays on, the test may use Wi-Fi instead of the PtP link. The program warns you in that case.
3. **Check the Ethernet speed.** **Settings → Network & internet → Ethernet** must show **1 Gbps**. If it shows 100 Mbps, the result cannot exceed ~94 Mbps. Check the cable, the port or the PoE adapter.
4. **No IP setup is required.** The program finds the other computer by itself. For a static IP, see "Static IP" below.

## 3. Open the program

1. Double-click **`BASLAT-START.bat`** (it checks the environment and sets up what is missing). If Python is installed you can also open **`ptp_gui.pyw`** directly.
2. If Windows asks "How do you want to open this file?", choose **Python** and **Always**.

The language follows Windows (Turkish or English). You can change it at the top right.

## 4. Firewall permission (once)

Press **Allow in Firewall** and answer **Yes** to the administrator prompt.

If Windows also shows a "Windows Security Alert", tick both **Private** and **Public** networks and choose **Allow access**.

## 5. Start the test

1. Make sure the other computer has been started in **Server** mode.
2. On this computer choose **Speed Test**. The program may open with "Server" chosen; change it, because the test cannot start if both sides are servers.
3. Keep **"Find the server automatically (signal over IP)"** ticked.
4. Press **Start Test**.

The program then:

- Finds the other computer and writes its address to **Target IP**.
- Shows the adapter used in the **Connection path** line. You should see **Ethernet · wired · 1 Gbps**. Read the orange warning if there is one.
- Runs the latency, upload and download tests. This takes about 30 seconds.
- Shows an assessment. **Save JSON** saves the result to a file.

**Search** lists the servers and paths found, without starting a test.

## 6. Antenna alignment (live monitor)

1. Choose **Live Monitor** and press **Start Monitor**.
2. Latency, jitter and loss update every second, with an EXCELLENT / GOOD / FAIR / POOR label.
3. Turn the antenna slowly. Alignment is good when loss is **0%** and latency is at its lowest.

If the connection drops, the program searches again after 3 seconds and continues by itself.

## 7. If something goes wrong

| What you see | What to do |
|---|---|
| "Searching for the server… attempt N" keeps counting | The program keeps searching and starts the test when it finds the server. Press **Stop** to give up. If it takes long: is Server mode running on the other computer? Are the cable, PoE adapter and bridge connected ("no cable" means there is no physical link at this end)? Was the firewall permission given on both computers? |
| "Server signal received, but no address accepted a TCP connection" | Press **Allow in Firewall** on the **other (server) computer**. |
| The path line says **WIRELESS** | Turn Wi-Fi off and test again. |
| Speed is stuck at ~94 Mbps | One Ethernet end runs at 100 Mbps. Change the cable (8-wire Cat5e/Cat6) or the PoE adapter. |
| High loss, low speed | If the antennas are side by side on a table, lower the TX power. At 150 m, align them with Live Monitor. |
| Latency test shows 100% loss but the speed test works | Copy the same version of the program to both computers. |

If there is a problem, take a screenshot of the log (the dark area at the bottom).

## Static IP (optional)

Not needed for automatic discovery. To set one anyway, run this in PowerShell as administrator. If your adapter has another name, find it with `Get-NetAdapter`.

```powershell
netsh interface ipv4 set address name="Ethernet" static 192.168.2.20 255.255.255.0
```

To go back to an automatic IP after the test:

```powershell
netsh interface ipv4 set address name="Ethernet" dhcp
```

## Command line (optional)

Open PowerShell in the folder. Full test:

```powershell
python ptp_link_test.py --mode client
```

Live monitor:

```powershell
python ptp_link_test.py --mode live
```

List the servers found:

```powershell
python ptp_link_test.py --mode discover
```
