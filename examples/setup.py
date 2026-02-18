"""
TP-Link Archer AX53 — Quick Setup Script
Configures: DNS (Cloudflare), WPA3 mixed mode, reads WireGuard status.

Usage:
    pip install tplinkrouterc6u
    python setup.py --host 192.168.0.1 --password YOUR_ADMIN_PASSWORD
"""

import argparse
import json
import sys
from tplinkrouterc6u import TplinkRouterProvider


def setup_dns(router, primary="1.1.1.1", secondary="1.0.0.1"):
    """Set static DNS servers (default: Cloudflare)."""
    print(f"\n📡 Setting DNS to {primary} / {secondary}...")
    
    # Read current DNS
    r = router.request("admin/network?form=wan_ipv4_pppoe", "operation=read")
    print(f"   Current: mode={r.get('dns_mode')}, "
          f"primary={r.get('static_pridns', 'N/A')}, "
          f"secondary={r.get('static_snddns', 'N/A')}")
    
    # Set static DNS
    router.request("admin/network?form=wan_ipv4_pppoe",
        f"operation=write&dns_mode=static&static_pridns={primary}&static_snddns={secondary}")
    
    # Verify
    r = router.request("admin/network?form=wan_ipv4_pppoe", "operation=read")
    print(f"   Updated: mode={r.get('dns_mode')}, "
          f"primary={r.get('static_pridns')}, "
          f"secondary={r.get('static_snddns')}")
    print("   ✅ DNS configured")


def setup_wpa3(router):
    """Enable WPA2/WPA3 mixed mode on both bands."""
    print("\n🔒 Enabling WPA2/WPA3 mixed mode...")
    
    for band, form in [("5 GHz", "wireless_5g"), ("2.4 GHz", "wireless_2g")]:
        r = router.request(f"admin/wireless?form={form}", "operation=read")
        current = r.get('encryption')
        
        if current == 'psk_sae':
            print(f"   {band}: Already WPA2/WPA3 ✅")
        else:
            print(f"   {band}: {current} → psk_sae...")
            router.request(f"admin/wireless?form={form}",
                "operation=write&encryption=psk_sae&psk_version=rsn&psk_cipher=aes")
            
            r = router.request(f"admin/wireless?form={form}", "operation=read")
            print(f"   {band}: {r.get('encryption')} ✅")


def show_wifi_info(router):
    """Display current WiFi configuration."""
    print("\n📶 WiFi Configuration:")
    
    for band, form in [("5 GHz", "wireless_5g"), ("2.4 GHz", "wireless_2g")]:
        r = router.request(f"admin/wireless?form={form}", "operation=read")
        print(f"\n   [{band}]")
        print(f"   SSID:       {r.get('ssid')}")
        print(f"   Encryption: {r.get('encryption')}")
        print(f"   Channel:    {r.get('channel')} (current: {r.get('current_channel')})")
        print(f"   Width:      {r.get('htmode')} MHz")
        print(f"   TX Power:   {r.get('txpower')}")
        print(f"   Hidden:     {r.get('hidden')}")


def show_wireguard(router):
    """Display WireGuard VPN server status."""
    print("\n🔐 WireGuard VPN Server:")
    
    try:
        r = router.request("admin/wireguard?form=config", "operation=read")
        enabled = r.get('enable', False)
        print(f"   Status:     {'✅ Enabled' if enabled else '❌ Disabled'}")
        print(f"   Address:    {r.get('address')}")
        print(f"   Port:       {r.get('listen_port')}")
        print(f"   Public Key: {r.get('public_key')}")
        print(f"   Access:     {r.get('access')}")
    except Exception:
        print("   ⚠️  WireGuard not available (may need firmware update)")


def show_wan_info(router):
    """Display WAN connection status."""
    print("\n🌐 WAN Status:")
    
    r = router.request("admin/network?form=wan_ipv4_pppoe", "operation=read")
    print(f"   Public IP:  {r.get('wan_ipv4_ipaddr')}")
    print(f"   Gateway:    {r.get('wan_ipv4_gateway')}")
    print(f"   DNS Mode:   {r.get('dns_mode')}")
    if r.get('dns_mode') == 'static':
        print(f"   Primary:    {r.get('static_pridns')}")
        print(f"   Secondary:  {r.get('static_snddns')}")


def show_devices(router):
    """List connected devices."""
    print("\n📱 Connected Devices:")
    
    status = router.get_status()
    for d in sorted(status.devices, key=lambda x: x.type):
        signal = f" ({d.signal}%)" if d.signal else ""
        print(f"   [{d.type:>5}] {d.hostname:<25} {d.ipaddr:<16} {d.macaddr}{signal}")
    
    print(f"\n   Total: {len(status.devices)} devices")


def change_wifi_password(router, password):
    """Change WiFi password on both bands."""
    print(f"\n🔑 Changing WiFi password...")
    
    for band, form in [("5 GHz", "wireless_5g"), ("2.4 GHz", "wireless_2g")]:
        router.request(f"admin/wireless?form={form}",
            f"operation=write&psk_key={password}")
        r = router.request(f"admin/wireless?form={form}", "operation=read")
        print(f"   {band}: {'✅' if r.get('psk_key') == password else '❌'}")
    
    print("   ⚠️  All devices will need to reconnect with the new password")


def probe_endpoints(router):
    """Discover available API endpoints."""
    print("\n🔍 Probing API endpoints...")
    
    sections = [
        'wireless', 'network', 'firewall', 'nat', 'wireguard',
        'openvpn', 'pptp', 'guest_network', 'iot_network', 'qos',
        'system', 'status', 'firmware', 'led', 'cloud',
    ]
    forms = [
        'config', 'setting', 'status', 'all',
        'wireless_2g', 'wireless_5g', 'guest_2g', 'guest_5g',
        'wan_ipv4', 'wan_ipv4_pppoe', 'wan_ipv4_dhcp',
        'account', 'peer', 'client_list',
    ]
    
    found = []
    for section in sections:
        for form in forms:
            endpoint = f"admin/{section}?form={form}"
            try:
                r = router.request(endpoint, "operation=read", ignore_errors=True)
                if r and 'errorcode' not in str(r).lower():
                    found.append((endpoint, list(r.keys())))
                    print(f"   ✅ {endpoint}")
                    print(f"      Keys: {', '.join(list(r.keys())[:8])}...")
            except Exception:
                pass
    
    print(f"\n   Found {len(found)} working endpoints")
    return found


def main():
    parser = argparse.ArgumentParser(description="TP-Link Archer AX53 Setup Script")
    parser.add_argument("--host", default="192.168.0.1", help="Router IP (default: 192.168.0.1)")
    parser.add_argument("--password", required=True, help="Router admin password")
    parser.add_argument("--dns", action="store_true", help="Configure Cloudflare DNS")
    parser.add_argument("--wpa3", action="store_true", help="Enable WPA2/WPA3 mixed mode")
    parser.add_argument("--wifi-password", help="Change WiFi password")
    parser.add_argument("--info", action="store_true", help="Show all router info")
    parser.add_argument("--probe", action="store_true", help="Discover API endpoints")
    parser.add_argument("--all", action="store_true", help="Run full setup (DNS + WPA3 + info)")
    
    args = parser.parse_args()
    
    router = TplinkRouterProvider.get_client(f'http://{args.host}', args.password)
    
    try:
        router.authorize()
        print(f"✅ Connected to router at {args.host}")
        
        if args.all or args.info:
            show_wan_info(router)
            show_wifi_info(router)
            show_wireguard(router)
            show_devices(router)
        
        if args.all or args.dns:
            setup_dns(router)
        
        if args.all or args.wpa3:
            setup_wpa3(router)
        
        if args.wifi_password:
            change_wifi_password(router, args.wifi_password)
        
        if args.probe:
            probe_endpoints(router)
        
        if not any([args.all, args.info, args.dns, args.wpa3, 
                     args.wifi_password, args.probe]):
            print("\nNo action specified. Use --help for options, or --all for full setup.")
        
        print("\n✅ Done!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        try:
            router.logout()
        except:
            pass


if __name__ == "__main__":
    main()
