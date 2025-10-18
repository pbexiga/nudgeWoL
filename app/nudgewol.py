#!/usr/bin/env python3
"""
Simple Wake-on-LAN script
Usage:
    python wol.py --list                    # List all configured devices
    python wol.py --wake "Device Name"      # Wake device by name
    python wol.py --mac AA:BB:CC:DD:EE:FF   # Wake device by MAC
    python wol.py --status "Device Name"    # Check if device is online
    python wol.py --status-ip 192.168.1.100 # Check IP status

Add --json flag for machine-readable output
"""

import json
import socket
import struct
import subprocess
import platform
import argparse
import sys
import os

def load_devices():
    """Load devices from JSON config file"""
    try:
        with open('devices.json', 'r') as f:
            config = json.load(f)
            return config.get('devices', []), config.get('broadcast_address', '255.255.255.255')
    except FileNotFoundError:
        return [], '255.255.255.255'
    except json.JSONDecodeError as e:
        raise Exception(f"Invalid JSON in devices.json: {e}")

def send_magic_packet(mac_address, broadcast_addr='255.255.255.255'):
    """Send Wake-on-LAN magic packet"""
    try:
        # Clean MAC address
        mac = mac_address.replace(':', '').replace('-', '').replace('.', '').upper()

        if len(mac) != 12:
            raise ValueError("Invalid MAC address format")

        # Create magic packet
        mac_bytes = bytes.fromhex(mac)
        magic_packet = b'\xFF' * 6 + mac_bytes * 16

        # Send broadcast packet
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(magic_packet, (broadcast_addr, 9))
        sock.close()

        return True, f"Magic packet sent to {broadcast_addr}"
    except Exception as e:
        return False, str(e)

def ping_host(ip_address, timeout=3):
    """Check if host is online via ping"""
    try:
        if platform.system().lower() == 'windows':
            cmd = ['ping', '-n', '1', '-w', str(timeout * 1000), ip_address]
        else:
            cmd = ['ping', '-c', '1', '-W', str(timeout), ip_address]

        result = subprocess.run(cmd, capture_output=True, timeout=timeout + 1)
        return result.returncode == 0
    except Exception:
        return False

def find_device_by_name(name):
    """Find device in config by friendly name"""
    devices, _ = load_devices()
    for device in devices:
        if device['name'].lower() == name.lower():
            return device
    return None

def list_devices(json_output=False):
    """List all configured devices"""
    devices, broadcast_addr = load_devices()

    if json_output:
        return {"success": True, "devices": devices, "broadcast_address": broadcast_addr}

    if not devices:
        print("No devices configured in devices.json")
        return

    print(f"Broadcast Address: {broadcast_addr}")
    print("Configured Devices:")
    print("-" * 50)
    for device in devices:
        print(f"Name: {device['name']}")
        print(f"Description: {device.get('description', 'N/A')}")
        print(f"MAC: {device['mac']}")
        print(f"IP: {device['ip']}")
        print("-" * 50)

def wake_device_by_name(name, json_output=False, broadcast_addr=None):
    """Wake device by friendly name"""
    device = find_device_by_name(name)
    if not device:
        if json_output:
            return {"success": False, "error": f"Device '{name}' not found"}
        print(f"Error: Device '{name}' not found in configuration")
        return False

    # Priority: CLI override > device-specific > global config > default
    if broadcast_addr is None:
        broadcast_addr = device.get('broadcast_address')
        if broadcast_addr is None:
            _, broadcast_addr = load_devices()

    success, message = send_magic_packet(device['mac'], broadcast_addr)

    if json_output:
        return {
            "success": success,
            "device": device['name'],
            "mac": device['mac'],
            "broadcast_address": broadcast_addr,
            "message": message
        }

    if success:
        print(f"✓ Sent wake packet to {device['name']} ({device['mac']}) via {broadcast_addr}")
    else:
        print(f"✗ Failed to wake {device['name']}: {message}")

    return success

def wake_device_by_mac(mac, json_output=False, broadcast_addr=None):
    """Wake device by MAC address"""
    # Use provided broadcast address or get from config
    if broadcast_addr is None:
        _, broadcast_addr = load_devices()

    success, message = send_magic_packet(mac, broadcast_addr)

    if json_output:
        return {
            "success": success,
            "mac": mac,
            "broadcast_address": broadcast_addr,
            "message": message
        }

    if success:
        print(f"✓ Sent wake packet to {mac} via {broadcast_addr}")
    else:
        print(f"✗ Failed to send wake packet: {message}")

    return success

def check_device_status(name, json_output=False):
    """Check device status by name"""
    device = find_device_by_name(name)
    if not device:
        if json_output:
            return {"success": False, "error": f"Device '{name}' not found"}
        print(f"Error: Device '{name}' not found in configuration")
        return False

    online = ping_host(device['ip'])

    if json_output:
        return {
            "success": True,
            "device": device['name'],
            "ip": device['ip'],
            "online": online
        }

    status = "ONLINE" if online else "OFFLINE"
    print(f"{device['name']} ({device['ip']}): {status}")
    return online

def check_ip_status(ip, json_output=False):
    """Check status by IP address"""
    online = ping_host(ip)

    if json_output:
        return {
            "success": True,
            "ip": ip,
            "online": online
        }

    status = "ONLINE" if online else "OFFLINE"
    print(f"{ip}: {status}")
    return online

def wake_all_devices(json_output=False, broadcast_addr=None):
    """Wake all configured devices"""
    devices, config_broadcast = load_devices()

    # Use provided broadcast address or get from config
    if broadcast_addr is None:
        broadcast_addr = config_broadcast

    results = []

    for device in devices:
        success, message = send_magic_packet(device['mac'], broadcast_addr)
        results.append({
            "device": device['name'],
            "mac": device['mac'],
            "success": success,
            "message": message
        })

    if json_output:
        return {
            "success": True,
            "broadcast_address": broadcast_addr,
            "results": results
        }

    print(f"Waking all devices via {broadcast_addr}:")
    for result in results:
        status = "✓" if result['success'] else "✗"
        print(f"{status} {result['device']} ({result['mac']})")

def main():
    parser = argparse.ArgumentParser(description='Wake-on-LAN utility')
    parser.add_argument('--list', action='store_true', help='List all configured devices')
    parser.add_argument('--wake', type=str, help='Wake device by name')
    parser.add_argument('--mac', type=str, help='Wake device by MAC address')
    parser.add_argument('--status', type=str, help='Check device status by name')
    parser.add_argument('--status-ip', type=str, help='Check status by IP address')
    parser.add_argument('--wake-all', action='store_true', help='Wake all configured devices')
    parser.add_argument('--broadcast', type=str, help='Override broadcast address (e.g., 192.168.1.255)')
    parser.add_argument('--json', action='store_true', help='Output in JSON format')

    args = parser.parse_args()

    if args.list:
        result = list_devices(args.json)
        if args.json:
            print(json.dumps(result, indent=2))
    elif args.wake:
        result = wake_device_by_name(args.wake, args.json, args.broadcast)
        if args.json:
            print(json.dumps(result, indent=2))
    elif args.mac:
        result = wake_device_by_mac(args.mac, args.json, args.broadcast)
        if args.json:
            print(json.dumps(result, indent=2))
    elif args.status:
        result = check_device_status(args.status, args.json)
        if args.json:
            print(json.dumps(result, indent=2))
    elif args.status_ip:
        result = check_ip_status(args.status_ip, args.json)
        if args.json:
            print(json.dumps(result, indent=2))
    elif args.wake_all:
        result = wake_all_devices(args.json, args.broadcast)
        if args.json:
            print(json.dumps(result, indent=2))
    else:
        parser.print_help()

if __name__ == '__main__':
    main()
