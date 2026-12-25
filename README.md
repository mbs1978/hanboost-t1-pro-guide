# Hanboost T1 Pro — Hardware, Troubleshooting & Wi-Fi STA Guide

Community reference notes, sanitized configuration files, PCB photos, and a zero-dependency serial helper script for the **Hanboost T1 Pro** (1.6W diode, 55 × 55 mm bed, GRBL 1.1h / ESP32-WROOM-32U).

> **Safety reminder:** Always wear appropriate laser safety glasses (especially if tilt protection is disabled or the enclosure doesn't sit flush on a workpiece). Never run engraving jobs unattended over Wi-Fi or remote connections.

## Contents

| Path | Description |
| --- | --- |
| [`README.md`](README.md) | Troubleshooting, hardware teardown specs, GRBL settings comparison, and Wi-Fi AP/STA guide |
| [`configs/GRBL-T1-T1PRO.nc`](configs/GRBL-T1-T1PRO.nc) | Reference GRBL parameters for Hanboost T1 / T1 Pro |
| [`configs/LightBurn-T1-T1PRO.lbt`](configs/LightBurn-T1-T1PRO.lbt) | Reference LightBurn material/cut library (`T1 MINI`) |
| [`configs/pilight-profile-template.json`](configs/pilight-profile-template.json) | Sanitized PiLight 0.32.0 machine profile template |
| [`scripts/esp3d_wifi_tool.py`](scripts/esp3d_wifi_tool.py) | Zero-dependency Python 3 (Linux/macOS) tool to inspect ESP3D info and switch AP ↔ STA mode |
| [`images/pcb-esp32-wroom-32u.jpg`](images/pcb-esp32-wroom-32u.jpg) | PCB closeup showing `ESP32-WROOM-32U`, `AMS1117-3.3`, and U.FL antenna connector (EXIF stripped) |
| [`images/pcb-tf-slot-closeup.jpg`](images/pcb-tf-slot-closeup.jpg) | PCB closeup showing TF (microSD) slot and `X` / `Y2` stepper headers (EXIF stripped) |

---

## 1. Tilt Sensor False-Triggers & Photo Job Failures

**Common symptom:** Simple text jobs work, or homing (`$H`) succeeds, but manual jogs and photo engraving jobs immediately fail with:

```text
[MSG:Tilt sensor trrigered!]
Grbl 1.1h ['$' for help]
error:9 — Locked by an alarm — unlock ($X) or home first
```

*(Note: the typo `trrigered` appears verbatim in the stock firmware.)*

**Root cause:** The onboard tilt sensor (**`LIS2DH12TR`**, ID `0x44`) trips within **10–27 ms** of any non-homing motion when the unit is not level (around **15° ± 5°**, matching `$49=15.000`) and immediately resets the GRBL controller. Homing (`$H`) still completes normally even while tilted.

### Fixes & Workarounds
1. **Place the engraver squarely on a flat, level surface** and make sure neither the USB cable nor the power cable pulls on it.
2. **Power-cycle** both power and USB for ~10 seconds if the sensor seems stuck, then test with a small laser-off jog before running a job.
3. **Photo engraving speed:** Keep image engraving speed within the controller's `$110`/`$111` max rate of **`1000 mm/min` (~16.6 mm/s)**. Setting **10–15 mm/s (600–900 mm/min)** avoids speed clamping and reduces vibration.
4. **Using the unit tilted:** Hanboost's official documentation notes tilt protection can be disabled in GRBL software for angled or vertical setups. Check official docs before changing extended `$` parameters (`$38`, `$42`, `$48`, `$49`), as mappings vary across MKS/ESP32 GRBL forks:
   - Hanboost User Guides: https://www.hanboost.com/pages/user-guide
   - Hanboost Developer Resources: https://github.com/Hanboost/T1-Developer-Resources
   - Always brace/clamp the engraver, wear laser safety glasses, and keep the lens parallel to the workpiece to preserve the **30 mm** focus distance.

---

## 2. Confirmed Hardware & Stock Firmware Specs

Verified via PCB inspection, `esptool.py flash_id`, boot logs, `[ESP800]`, and `[ESP420]`:

| Field | Value |
| --- | --- |
| **Board Version** | `THMG L1 MINI V1.3` |
| **Main Chip / Module** | `ESP32-D0WD` (rev `v1.1`) / `ESPRESSIF ESP32-WROOM-32U` (`FCC ID: 2AC7Z-ESP32WROOM32U`) |
| **Wireless Features** | 2.4 GHz Wi-Fi, Bluetooth Classic + BLE (hardware supports BT; **stock firmware enables Wi-Fi only**) |
| **CPU / Crystal / RAM** | Dual Core `240 MHz`, `40 MHz` crystal, ~`145.8 KB` free RAM (AP) / ~`139.5 KB` free (STA) |
| **Flash Size / ID** | **`8 MB`** (`0x800000` bytes), Manufacturer `20`, Device `4017` |
| **SPIFFS / Update Space** | `7.00 MB` update area, `820.16 KB` SPIFFS available (where optional `index.html.gz` lives) |
| **Firmware / SDK** | `V1.0.6(8M.H35.20261006)` — GRBL `1.1h (20261006)`, target `grbl-embedded`, ESP-IDF `v3.3.5-1-g85c43024c` |
| **USB-to-Serial Bridge** | WCH CH340 (`VID: 0x1A86`, `PID: 0x7523`, `12.000 MHz` crystal); DTR/RTS auto-bootloader works |
| **Voltage Regulator** | `AMS1117-3.3` |
| **Laser PWM** | `GPIO(32)`, channel `2`, `1000 Hz`, 16-bit resolution |
| **Tilt Sensor IC** | `LIS2DH12TR` (`ID 0x44`) |
| **Storage / Connectors** | `TF` (microSD) slot (`primary sd:/sd`), `X` and `Y2` stepper headers, `100 µF 35 V` cap, `SMAJ 6.8CA` TVS diode |
| **Default Hostname / mDNS** | `mks_grbl` (`http://mks_grbl.local/`) |
| **Network Services** | HTTP `80`, WebSocket sync `81`, Telnet/Data `8080` (no authentication) |

### PCB Reference Photos

![ESP32-WROOM-32U PCB closeup](images/pcb-esp32-wroom-32u.jpg)

![TF card slot and stepper headers closeup](images/pcb-tf-slot-closeup.jpg)

### Hardware Notes
- **Antenna connector:** The `ESP32-WROOM-32U` is the external-antenna variant (no built-in PCB trace antenna). On inspected boards, the gold U.FL/IPEX receptacle appears empty/unpopulated. Despite this, `[ESP410]` can pick up a nearby 2.4 GHz router cleanly at high signal, though attaching a 2.4 GHz U.FL antenna can improve range and stability.
- **USB-C-to-C enumeration quirk:** Many CH340 boards with USB-C sockets omit/miswire CC pull-down resistors. If the engraver does not enumerate on a direct USB-C-to-C cable, use a **USB-A-to-C data cable** or connect through a **USB-A hub/dock**.
- **Serial port names:**
  - Linux: `/dev/ttyUSB0` (ensure your user is in the `uucp` or `dialout` group)
  - macOS: `/dev/cu.wchusbserial*`
  - Baud rate: `115200`

### Read-Only Check & Full 8 MB Stock Backup (`esptool.py`)

Always back up the full **8 MB** (`0x800000`) stock flash before ever experimenting with custom firmware (such as FluidNC or Grbl_ESP32):

```bash
# Read-only chip/flash check
esptool.py --port /dev/ttyUSB0 --baud 115200 flash_id

# Full 8 MB stock firmware backup
esptool.py --port /dev/ttyUSB0 --baud 921600 \
  read_flash 0x0 0x800000 hanboost_t1_pro_8MB_backup.bin
```

*(Replace `/dev/ttyUSB0` with `/dev/cu.wchusbserialXXXX` on macOS or `COMx` on Windows.)*

---

## 3. Wireless Connectivity: Wi-Fi AP vs. STA Mode (and Bluetooth)

### Stock Behavior
- On boot, the stock firmware starts a local **2.4 GHz Wi-Fi Access Point**:
  ```text
  [MSG:Local access point hanboost_<CHIP_ID> started, 192.168.4.1]
  [MSG:HTTP Started]
  [MSG:TELNET Started 8080]
  ```
- **Bluetooth:** No Bluetooth/BLE service is started in stock firmware (`THXYLaser` connects over Wi-Fi, not Bluetooth). While the `ESP32-WROOM-32U` supports Bluetooth Classic SPP and BLE in hardware, custom firmware (e.g., FluidNC Bluetooth build) requires full pin mapping, gives you *either* Wi-Fi *or* Bluetooth (single radio), and won't work with `THXYLaser`.
- **Built-in Web UI:** Opening `http://192.168.4.1` may show `"File index.html.gz is missing, please upload it"`. That is normal ESP3D behavior — Hanboost did not flash the optional web UI file into the `820.16 KB` SPIFFS partition. You do **not** need `index.html.gz` to switch to STA mode.
- **Internet passthrough:** The stock firmware cannot relay internet through its AP. To keep internet on your phone while connected to the engraver, switch the engraver from **AP mode** to **STA (Station) mode** so it joins your home **2.4 GHz** router.

### Switching to Home 2.4 GHz Wi-Fi (STA Mode)

Connect over USB (`115200` baud) using any serial terminal (LightBurn Console, LaserGRBL, PiLight Console, `picocom`, `screen`) or [`scripts/esp3d_wifi_tool.py`](scripts/esp3d_wifi_tool.py).

#### 1. Read-Only Inspection
```text
[ESP800]   # Firmware version, target, hostname, services
[ESP111]   # Current IP address
[ESP400]   # All network/ESP3D parameters
[ESP410]   # Scan nearby 2.4 GHz Wi-Fi networks
[ESP420]   # Full system & Wi-Fi status (board, firmware, SDK, MACs, signal)
```

#### 2. Configure SSID, Password & Switch to STA Mode
```text
[ESP401]P=Sta/SSID T=S V=<YOUR_2.4GHZ_SSID>
[ESP401]P=Sta/Password T=S V=<YOUR_WIFI_PASSWORD>
[ESP110]STA
[ESP115]OFF
[ESP115]ON
```

Wait a few seconds, then check the assigned IP and connection status:
```text
[ESP111]
[ESP420]
```

You should see `Current WiFi Mode: STA`, `Connected to: <YOUR_2.4GHZ_SSID>`, mDNS `http://mks_grbl.local/`, and your router-assigned DHCP IP (e.g., `192.168.x.x`).

#### 3. Revert to AP Mode (Anytime Over USB)
```text
[ESP110]AP
[ESP115]OFF
[ESP115]ON
```

> **Confirmed reboot behavior on `V1.0.6(8M.H35.20261006)`:**
> **Both** `[ESP401]P=Radio/Mode T=B V=1` **and** `[ESP110]STA` revert back to **`$Radio/Mode=AP`** (`hanboost_<CHIP_ID>` / `192.168.4.1`) after `[ESP444]RESTART` (with `$wifi=0`). To enter STA mode, run `[ESP110]STA` followed by `[ESP115]OFF` and `[ESP115]ON` without restarting (for example, via `scripts/esp3d_wifi_tool.py sta`).
>
> **WARNING — DO NOT set `$wifi=1` on `V1.0.6(8M.H35.20261006)`:**
> Setting `$wifi=1` (stored in NVS namespace `Grbl_ESP32` as `I32` key `"Wifi mode" = 1`) causes a **deterministic FreeRTOS boot-loop crash** right after `Grbl 1.1h ['$' for help]`:
> ```text
> freertos/queue.c:1442 (xQueueGenericReceive)- assert failed!
> abort() was called at PC 0x4008b2e9 on core 1
> Rebooting...
> ```
> Because it aborts before the serial task starts reading UART input, serial commands cannot recover it. **Recovery (no data loss):** use `esptool` to read the `nvs` partition (`0x009000`, `20 KB`), find the `"Wifi mode"` entry in the `Grbl_ESP32` namespace, clear its 2-bit bitmap state (`10 -> 00`, `ERASED`) in that 4 KB page's bitmap (`page[32:64]`), and flash that single 4 KB page back (`esptool write-flash`). This preserves all Wi-Fi credentials, GRBL settings, and calibration data.
>
> **Confirmed 8 MB flash partition layout** (`0x8000`, `0x1000`):
> - `nvs`: `0x009000` (`0x005000`, 20 KB)
> - `otadata`: `0x00e000` (`0x002000`, 8 KB)
> - `app0`: `0x010000` (`0x700000`, 7168 KB)
> - `spiffs`: `0x710000` (`0x0e1000`, 900 KB)

#### Using the Helper Script (Linux / macOS, Zero Dependencies)
```bash
# Read-only status
python3 scripts/esp3d_wifi_tool.py --port /dev/ttyUSB0 info

# Scan visible 2.4 GHz networks
python3 scripts/esp3d_wifi_tool.py --port /dev/ttyUSB0 scan

# Switch to home 2.4 GHz Wi-Fi (prompts for password securely without shell history)
python3 scripts/esp3d_wifi_tool.py --port /dev/ttyUSB0 sta --ssid "<YOUR_2.4GHZ_SSID>"

# Switch back to AP mode
python3 scripts/esp3d_wifi_tool.py --port /dev/ttyUSB0 ap
```

### AP Mode Troubleshooting (Android / Phone App)
- **Connected to `hanboost_<CHIP_ID>` Wi-Fi, but the app can't find `192.168.4.1` (confirmed fix):** Because the engraver's AP has no internet, Android often keeps routing app traffic over **mobile data** even while Wi-Fi shows connected. Toggle **Airplane Mode ON → Wi-Fi ON** (or disable *"Switch to mobile data"* / tap *"Stay connected without internet"*), force-close the app, and connect to **`192.168.4.1`**. *(Quick sanity check: open `http://192.168.4.1` in a browser — seeing `"File index.html.gz is missing"` confirms the Wi-Fi link works.)*
- **AP security mismatch (`None` vs. `WPA2`):** On stock firmware, `[ESP420]` has been observed reporting `Authentication: None` on one AP boot and `Authentication: WPA2` on another after power-cycling. If your phone refuses to join, **Forget** the network and re-join.
- **Home router `192.168.4.1` overlap:** Some home mesh routers (e.g., eero) also default to gateway `192.168.4.1`, colliding with the engraver's default AP IP. Avoid switching rapidly between the two without refreshing the app, or test changing `AP/IP` over USB (`[ESP401]P=AP/IP T=A V=192.168.10.1`).
- **`ALARM:1` soft-reset loop (`Pn:Y`) during STA setup:** If the laser head is resting on a limit switch (check with `?` — e.g., `Pn:Y`), GRBL may trigger `ALARM:1` and repeatedly soft-reset right after Wi-Fi/mDNS starts. Slide the head slightly off the switch before running STA setup.

### Connecting From Phone, Desktop & Tailscale
- **Router tip:** Add a **DHCP reservation** in your router for the T1 Pro's **STA MAC address** (printed by `[ESP420]`) — DHCP leases can change across sessions.
- **Phone app (confirmed working via IP):** Stay on your home Wi-Fi (5 GHz on the phone is fine if bridged to the same LAN/subnet; avoid guest isolation) and connect using the **direct DHCP IP address** (e.g., `192.168.x.x`). In testing with `THXYLaser`, **direct IP works great**, while the mDNS hostname (`mks_grbl.local`) did **not** respond. If your app version ever lacks a manual IP field, try `MKSLaser` (since the firmware reports `hostname: mks_grbl` with HTTP `80`, WebSocket `81`, Telnet `8080`) or revert to AP mode.
- **Desktop (TCP/Telnet):** LightBurn and similar senders can connect via GRBL **Ethernet/TCP** to `<DEVICE_IP>:8080`.
- **Tailscale:** Cannot run directly on the ESP32 (`~520 KB` SRAM, FreeRTOS firmware). To reach the engraver over a tailnet, advertise your home LAN subnet from a **Tailscale subnet router** (or connect remotely to a host wired over USB). Never run engraving jobs unattended.

---

## 4. GRBL Settings Comparison (Live Unit vs. `GRBL-T1-T1PRO.nc`)

Values observed to differ between a live T1 Pro (`$$`) and [`configs/GRBL-T1-T1PRO.nc`](configs/GRBL-T1-T1PRO.nc):

| Parameter | Live Machine (`$$`) | `GRBL-T1-T1PRO.nc` | Notes |
| --- | --- | --- | --- |
| `$10` | `0` | `1` | Status report format |
| `$25` | `500.000` | `1000.000` | Homing seek rate (mm/min) |
| `$120` | `200.000` | `100.000` | X max acceleration (mm/s²) |
| `$language` | `1` | *(not listed)* | Firmware extended setting |
| `$probe` | `1` | *(not listed)* | Firmware extended setting |
| `$flame` | `0` | *(not listed)* | Firmware extended setting |
| `$wifi` | `0` | *(not listed)* | Firmware extended setting |

Key matching settings: `$30=1000.000`, `$31=0.000`, `$32=1`, `$37=10`, `$38=1`, `$39=1000`, `$42=1`, `$48=0`, `$49=15.000`, `$100=106.660`, `$101=106.660`, `$102=80.000`, `$110=1000.000`, `$111=1000.000`, `$112=6000.000`, `$121=100.000`, `$122=500.000`, `$130=55.000`, `$131=55.000`, `$132=50.000`.

---

## Disclaimer

This is an unofficial community documentation repository and is not affiliated with Hanboost. Modifying GRBL parameters, disabling safety interlocks (like tilt protection), or flashing custom firmware is done at your own risk — always back up stock flash first and follow laser safety practices.
