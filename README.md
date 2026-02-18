# TP-Link Archer AX53 — Complete Setup & API Guide

> A practical, opinionated guide for setting up the TP-Link Archer AX53 (WiFi 6) router with PPPoE FTTH, WireGuard VPN, Dynamic DNS, and Python API automation. Covers everything the official manual doesn't.

## Table of Contents

- [Hardware Overview](#hardware-overview)
- [Initial Setup (PPPoE / FTTH)](#initial-setup-pppoe--ftth)
- [WiFi Configuration](#wifi-configuration)
- [WireGuard VPN Server](#wireguard-vpn-server)
- [Dynamic DNS (DDNS)](#dynamic-dns-ddns)
- [Python API Reference](#python-api-reference)
- [Guest Network & Bandwidth Control](#guest-network--bandwidth-control)
- [OpenWrt Compatibility](#openwrt-compatibility)
- [Troubleshooting](#troubleshooting)
- [Performance Benchmarks](#performance-benchmarks)

---

## Hardware Overview

| Spec | Value |
|------|-------|
| **Chipset** | Qualcomm IPQ5018 |
| **WiFi** | 802.11ax (WiFi 6), Dual Band |
| **2.4 GHz** | Up to 574 Mbps |
| **5 GHz** | Up to 2402 Mbps (HE160) |
| **Ports** | 1× Gigabit WAN, 4× Gigabit LAN |
| **RAM** | 256 MB |
| **Flash** | 16 MB |
| **VPN** | WireGuard, OpenVPN, PPTP (built-in) |
| **Encryption** | WPA3/WPA2 mixed mode supported |

### Versions

- **V1**: Qualcomm IPQ5018 — the common version
- **V2**: Different chipset, 256 MB RAM

> ⚠️ Check the label on the bottom of your router for the hardware version.

---

## Initial Setup (PPPoE / FTTH)

If your ISP uses PPPoE (common with FTTH/fiber in Germany, e.g., Vodafone, Deutsche Telekom):

1. Connect the fiber ONT/modem to the **WAN** port (blue)
2. Connect your PC to any **LAN** port (yellow)
3. Open `http://192.168.0.1` or `http://tplinkwifi.net`
4. Set an admin password (save this somewhere secure)
5. Choose **PPPoE** as the connection type
6. Enter your ISP credentials (username and password)
7. Click **Save** → router will connect

### PPPoE Tips

- Vodafone Germany format: `vodafone-ftth.komplett/vbXXXXXXXXXX`
- Deutsche Telekom format: `XXXXXXXXXXXXXXXX@t-online.de`
- If the router doesn't connect, double-check credentials — most failures are typos
- The router handles PPPoE natively; you do NOT need a separate modem in bridge mode if you have an ONT

---

## WiFi Configuration

### Recommended Settings

| Setting | Recommended | Why |
|---------|-------------|-----|
| **Smart Connect** | Enabled | Let the router auto-steer devices to 2.4/5 GHz |
| **Encryption** | WPA2/WPA3 mixed (`psk_sae`) | WPA3 for modern devices, WPA2 backward compat for IoT |
| **OFDMA** | Enabled | WiFi 6 multi-user feature, no downside for older devices |
| **TWT** | Enabled | Target Wake Time — saves battery on phones/tablets |
| **Channel Width (5 GHz)** | 80 MHz or HE160 | Wider = faster, but may cause interference in apartments |
| **Channel Width (2.4 GHz)** | Auto / 20 MHz | 20 MHz is more reliable in dense environments |
| **Transmit Power** | High | Unless you have interference issues |

### WPA3 Notes

- **WPA2/WPA3 mixed mode** (`psk_sae`) is the best option for most homes
- Pure WPA3 will lock out many IoT devices (smart bulbs, plugs, etc.)
- Apple devices, iPhones 7+, and most Android phones from 2019+ support WPA3
- Smart home devices (Meross, TP-Link Kasa/Tapo, etc.) typically need WPA2 on 2.4 GHz

### DNS Configuration

The router defaults to using your ISP's DNS servers. You should change to a faster/more private option:

| Provider | Primary | Secondary |
|----------|---------|-----------|
| **Cloudflare** | `1.1.1.1` | `1.0.0.1` |
| **Google** | `8.8.8.8` | `8.8.4.4` |
| **Quad9** | `9.9.9.9` | `149.112.112.112` |

Change via: **Advanced → Network → Internet → Advanced Settings → DNS** → set to "Use the following DNS addresses"

Or via API (see [Python API Reference](#change-dns-servers)).

---

## WireGuard VPN Server

The AX53 has a built-in WireGuard VPN server. This lets you securely access your home network from anywhere — perfect for:

- Accessing geo-restricted streaming services while abroad
- Encrypting traffic on public WiFi
- Accessing home network devices remotely

### Prerequisites

- **No CGNAT**: Your ISP must give you a real public IP (not behind Carrier-Grade NAT). Test: compare `WAN IP` in router status with https://whatismyip.com — they must match.
- **TP-Link Cloud Account**: Required for DDNS (free)
- **WireGuard client app**: Available for [macOS/Windows](https://www.wireguard.com/install/), [iOS](https://apps.apple.com/app/wireguard/id1441195209), [Android](https://play.google.com/store/apps/details?id=com.wireguard.android)

### Step 1: Enable WireGuard Server

1. Go to **Advanced → VPN Server → WireGuard**
2. Check **Enabled**
3. Note the default settings:
   - **Tunnel IP Address**: `10.5.5.1/32` (server's VPN IP)
   - **Listen Port**: `51820` (default WireGuard port)
   - **Client Access**: "Internet and Home Network" (allows full tunnel)
4. Click **Save**

### Step 2: Create Client Accounts

Each device needs its own account (the router generates unique keypairs):

1. In the **Account List** section, click **➕ Add**
2. Enter a name (e.g., "My-iPhone", "My-MacBook")
3. Click **Save**
4. The router auto-generates:
   - A private key for the client
   - A public key registered on the server
   - A unique VPN IP address (10.5.5.2, 10.5.5.3, etc.)

### Step 3: Export Client Configs

For each account, click the **🔗 link icon** → you get two options:

- **QR Code**: Scan directly with WireGuard mobile app
- **Export**: Download a `.conf` file for desktop apps

**The exported config looks like:**
```ini
[Interface]
PrivateKey = <client-private-key>
Address = 10.5.5.2/32

[Peer]
PublicKey = <server-public-key>
AllowedIPs = 0.0.0.0/0
Endpoint = <your-public-ip>:51820
PersistentKeepalive = 25
```

### Step 4: Enhance the Config

The router's exported config is missing DNS. Add it manually:

```ini
[Interface]
PrivateKey = <client-private-key>
Address = 10.5.5.2/32
DNS = 1.1.1.1, 1.0.0.1          # ← Add this line

[Peer]
PublicKey = <server-public-key>
AllowedIPs = 0.0.0.0/0, ::/0    # ← Add ::/0 for IPv6 leak prevention
Endpoint = your-hostname.tplinkdns.com:51820  # ← Use DDNS hostname instead of IP
PersistentKeepalive = 25
```

### Step 5: Import & Test

**iPhone/Android:**
1. Open WireGuard app → **+** → **Create from QR code**
2. Scan the QR from the router UI
3. **Turn off WiFi** (use mobile data)
4. Activate the tunnel
5. Visit https://whatismyip.com — should show your home IP

**Mac/Windows:**
1. Open WireGuard app → **Import Tunnel(s) from File**
2. Select the `.conf` file
3. Connect to a different network (mobile hotspot, café, etc.)
4. Activate the tunnel
5. Visit https://whatismyip.com — should show your home IP

### ⚠️ Critical: VPN Won't Work From Home

**Never activate the VPN while connected to your home WiFi!** The traffic would loop: your device sends to the router, which tries to send back to itself. Only use VPN when on an **external** network.

### ⚠️ Critical: Each Device Gets Its Own Config

The router generates a **unique keypair per account**. You **cannot** share configs between devices. The private key in your iPhone config is different from your MacBook config. If you paste the wrong key, the handshake will fail silently — you'll see "Data sent" but zero "Data received".

---

## Dynamic DNS (DDNS)

Most home ISPs assign dynamic IPs that change periodically. DDNS maps a hostname to your current IP so VPN configs survive IP changes.

### TP-Link DDNS (Free, Easiest)

1. Create a **TP-Link Cloud Account** (in router UI → TP-Link ID)
2. Go to **Advanced → Network → Dynamic DNS**
3. Select **TP-Link** as the provider
4. Click **Register** → choose a hostname (e.g., `my-home.tplinkdns.com`)
5. Click **Save**

### Update WireGuard Config

Replace the IP in your client config's `Endpoint` with the DDNS hostname:

```ini
# Before
Endpoint = 84.56.144.113:51820

# After
Endpoint = my-home.tplinkdns.com:51820
```

### Verify DDNS

```bash
dig +short my-home.tplinkdns.com
# Should return your current public IP
```

---

## Python API Reference

The `tplinkrouterc6u` Python library provides programmatic access to the router. While the library has high-level methods, the real power is in the undocumented `request()` method that can hit any internal API endpoint.

### Setup

```bash
# Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install the library
pip install tplinkrouterc6u
```

### Basic Connection

```python
from tplinkrouterc6u import TplinkRouterProvider

router = TplinkRouterProvider.get_client('http://192.168.0.1', 'your-admin-password')

try:
    router.authorize()
    
    # Get router status
    status = router.get_status()
    print(f"WiFi 2.4G: {status.wifi_2g_enable}")
    print(f"WiFi 5G: {status.wifi_5g_enable}")
    print(f"Connected devices: {len(status.devices)}")
    
    for device in status.devices:
        print(f"  {device.hostname} - {device.ipaddr} ({device.macaddr})")

finally:
    router.logout()
```

> ⚠️ The router supports **only one active session**. Always `logout()` when done, or you'll get locked out of the web UI.

### The `request()` Method

This is the key to accessing **any** router setting. It directly calls the router's internal CGI API:

```python
# Read a setting
result = router.request("admin/<section>?form=<form_name>", "operation=read")

# Write a setting
result = router.request("admin/<section>?form=<form_name>", "operation=write&key=value&key2=value2")
```

### Discovered API Endpoints

These endpoints were reverse-engineered from the router's web interface. They are **not documented anywhere** by TP-Link or the library.

#### Read WiFi Settings

```python
# 5 GHz band
r = router.request("admin/wireless?form=wireless_5g", "operation=read")
print(r['ssid'])          # Network name
print(r['psk_key'])       # WiFi password
print(r['encryption'])    # e.g., 'psk_sae' (WPA2/WPA3)
print(r['channel'])       # 'auto' or specific channel number
print(r['htmode'])        # '80' (MHz), 'auto', '160'
print(r['txpower'])       # 'high', 'mid', 'low'
print(r['hidden'])        # 'on' or 'off'

# 2.4 GHz band
r = router.request("admin/wireless?form=wireless_2g", "operation=read")
# Same fields as above
```

#### Change WiFi Password

```python
# 5 GHz
router.request("admin/wireless?form=wireless_5g", 
    "operation=write&psk_key=YourNewPassword123")

# 2.4 GHz
router.request("admin/wireless?form=wireless_2g", 
    "operation=write&psk_key=YourNewPassword123")
```

#### Change WiFi Encryption (Enable WPA3)

```python
# WPA2/WPA3 mixed mode (recommended)
router.request("admin/wireless?form=wireless_5g", 
    "operation=write&encryption=psk_sae&psk_version=rsn&psk_cipher=aes")

router.request("admin/wireless?form=wireless_2g", 
    "operation=write&encryption=psk_sae&psk_version=rsn&psk_cipher=aes")
```

**Encryption values:**
| Value | Mode |
|-------|------|
| `psk` | WPA2 only |
| `psk_sae` | WPA2/WPA3 mixed |
| `sae` | WPA3 only |
| `none` | Open (no password) |

#### Change DNS Servers

```python
# Set static DNS (Cloudflare)
router.request("admin/network?form=wan_ipv4_pppoe", 
    "operation=write&dns_mode=static&static_pridns=1.1.1.1&static_snddns=1.0.0.1")

# Revert to ISP DNS
router.request("admin/network?form=wan_ipv4_pppoe", 
    "operation=write&dns_mode=dynamic")
```

> Note: The form name is `wan_ipv4_pppoe` for PPPoE connections. For DHCP connections, use `wan_ipv4_dhcp`.

#### Read WAN Status

```python
r = router.request("admin/network?form=wan_ipv4_pppoe", "operation=read")
print(r['wan_ipv4_ipaddr'])    # Public IP
print(r['wan_ipv4_gateway'])   # Gateway
print(r['dns_mode'])           # 'dynamic' or 'static'
print(r['static_pridns'])      # Primary DNS (if static)
```

#### Read WireGuard Server Status

```python
r = router.request("admin/wireguard?form=config", "operation=read")
print(r['enable'])             # True/False
print(r['listen_port'])        # 51820
print(r['public_key'])         # Server's public key
print(r['address'])            # 10.5.5.1/32
print(r['access'])             # 'internet' = full tunnel
```

> ⚠️ **Writing** to WireGuard endpoints returns encrypted/non-JSON responses. Manage WireGuard accounts through the web UI only.

#### Read Connected Devices

```python
status = router.get_status()
for device in status.devices:
    print(f"Name: {device.hostname}")
    print(f"  IP: {device.ipaddr}")
    print(f"  MAC: {device.macaddr}")
    print(f"  Type: {device.type}")  # 2.4G, 5G, wired
    print(f"  Signal: {device.signal}")
    print(f"  Up speed: {device.up_speed}")
    print(f"  Down speed: {device.down_speed}")
```

### Complete API Endpoint Reference

| Endpoint | Read | Write | Description |
|----------|------|-------|-------------|
| `admin/wireless?form=wireless_5g` | ✅ | ✅ | 5 GHz WiFi settings |
| `admin/wireless?form=wireless_2g` | ✅ | ✅ | 2.4 GHz WiFi settings |
| `admin/network?form=wan_ipv4_pppoe` | ✅ | ✅ | WAN PPPoE settings (IP, DNS) |
| `admin/network?form=wan_ipv4_dhcp` | ✅ | ✅ | WAN DHCP settings |
| `admin/wireguard?form=config` | ✅ | ⚠️ | WireGuard server config |
| `admin/status?form=all` | ✅ | ❌ | Full router status |
| `admin/firmware?form=upgrade` | ✅ | ❌ | Firmware info |

### Probing for More Endpoints

Use this pattern to discover additional endpoints:

```python
sections = ['wireless', 'network', 'firewall', 'nat', 'wireguard', 
            'openvpn', 'guest_network', 'iot_network', 'qos', 'system']
forms = ['config', 'setting', 'status', 'wan_ipv4', 'guest_2g', 'guest_5g']

for section in sections:
    for form in forms:
        try:
            r = router.request(f"admin/{section}?form={form}", 
                             "operation=read", ignore_errors=True)
            if r and 'errorcode' not in str(r):
                print(f"✅ admin/{section}?form={form}")
                print(f"   Keys: {list(r.keys())}")
        except:
            pass
```

---

## Guest Network & Bandwidth Control

### Setting Up a Guest Network

The guest network is **isolated** from your main network — guests get internet only, no access to your devices, shared folders, or router admin.

1. Go to **Advanced → Wireless → Guest Network**
2. Enable **2.4 GHz** and/or **5 GHz**
3. Set an SSID (e.g., "MyHome Guest")
4. Security: **WPA2/WPA3-Personal**
5. Set a password
6. Save

### Limiting Guest Bandwidth

To prevent guests from consuming all your bandwidth:

1. Go to **Advanced → NAT Forwarding → Bandwidth Control** (or **QoS**)
2. Enable bandwidth control
3. Set per-device or per-network limits
4. Recommended: Cap guest at ~50 Mbps down / 10 Mbps up

> Tip: This ensures guests can browse, stream, and video call comfortably without saturating your connection.

---

## OpenWrt Compatibility

**The AX53 is NOT supported by OpenWrt.**

| Version | Chipset | Status | Reason |
|---------|---------|--------|--------|
| **V1** | Qualcomm IPQ5018 | ❌ No support | IPQ5018 has no mainline Linux kernel support |
| **V2** | Unknown | ❌ No support | Only 256 MB RAM, considered a dead end |

If you want OpenWrt, consider routers with well-supported chipsets (MediaTek MT7621/MT7622, Qualcomm IPQ807x).

---

## Troubleshooting

### VPN "Data sent" but no "Data received"

This is the most common WireGuard issue. Causes:

1. **Wrong private key**: Each device needs its OWN config from the router. Don't copy configs between devices.
2. **Testing from home WiFi**: VPN cannot work when connected to the same network as the server. Use mobile data or a different network.
3. **CGNAT**: Your ISP may be using Carrier-Grade NAT. Compare your router's WAN IP with whatismyip.com — if they differ, call your ISP and ask for a real public IP.
4. **iCloud Private Relay**: On Apple devices, disable iCloud Private Relay before testing (Settings → iCloud → Private Relay → Off). It intercepts traffic and masks your real VPN connection.
5. **Port blocked**: Some ISPs block UDP port 51820. Try changing the listen port in the router's WireGuard settings.

### WiFi Disconnects / Slow Speed

1. Check channel congestion: In dense apartments, try setting a specific channel instead of "auto"
2. For 5 GHz, channels 36-48 (UNII-1) are usually least congested
3. Reduce channel width to 80 MHz if 160 MHz is unstable
4. Disable band steering (Smart Connect) if IoT devices can't connect

### API Returns "Session timeout" or "Already logged in"

The router only allows one active admin session:

```python
# If you get locked out, wait 1-2 minutes for the session to expire
# Or explicitly log out first
router.logout()
```

### Router Web UI Won't Load

- Make sure you're on the `192.168.0.x` subnet
- Try `http://192.168.0.1` instead of `tplinkwifi.net`
- Clear browser cache
- Try incognito/private mode

---

## Performance Benchmarks

Real-world performance on a 250/50 Mbps FTTH connection (Vodafone Germany):

| Metric | WiFi 5 (old router) | WiFi 6 (AX53) |
|--------|---------------------|----------------|
| Download | 250 Mbps | 245 Mbps |
| Upload | 58 Mbps | 54 Mbps |
| Ping | 21 ms | ~20 ms |
| Bufferbloat | 588 ms | 316 ms |
| Signal (5m) | -55 dBm | -34 dBm |

> WiFi 6 doesn't magically increase ISP speed, but signal strength and bufferbloat improve significantly. The real WiFi 6 benefits come with multiple concurrent devices (OFDMA, MU-MIMO).

---

## Contributing

Found more API endpoints? Have setup tips? PRs welcome!

## License

MIT — use this however you want.
