#!/usr/bin/env python3
"""Display NetworkManager's physical connections without changing network policy."""

import html
import ipaddress
import json
import os
import re
import subprocess


def run(*args):
    return subprocess.check_output(
        args, text=True, env={**os.environ, "LC_ALL": "C"},
        stderr=subprocess.DEVNULL, timeout=4,
    )


def unescape(value):
    return re.sub(r"\\(.)", r"\1", value)


def devices_from(output):
    devices = []
    current = None
    for line in output.splitlines():
        key, separator, value = line.partition(":")
        if not separator:
            continue
        if key == "GENERAL.DEVICE":
            current = {}
            devices.append(current)
        if current is not None:
            current[key] = unescape(value)
    return [d for d in devices if d.get("GENERAL.TYPE") in ("ethernet", "wifi")]


def state(device):
    return int(device.get("GENERAL.STATE", "0").split()[0])


def default_routes():
    routes = []
    for family in ("-4", "-6"):
        routes.extend(json.loads(run("ip", "-j", family, "route", "show", "default")))
    return routes


def choose_device(devices, routes):
    connected = [d for d in devices if state(d) == 100]
    if not connected:
        return None

    def rank(device):
        metrics = [r.get("metric", 0) for r in routes
                   if r.get("dev") == device["GENERAL.DEVICE"]]
        return (not bool(metrics), min(metrics, default=2**32),
                device["GENERAL.TYPE"] != "ethernet", device["GENERAL.DEVICE"])

    return min(connected, key=rank)


def addresses(device):
    return [value for key, value in device.items()
            if key.startswith(("IP4.ADDRESS[", "IP6.ADDRESS["))]


def wifi_details(device):
    # Use cached scan results; never trigger a Wi-Fi scan or reconnect.
    output = run("nmcli", "-t", "-f", "IN-USE,SIGNAL,SSID", "device", "wifi",
                 "list", "--rescan", "no", "ifname", device["GENERAL.DEVICE"])
    for line in output.splitlines():
        active, signal, ssid = line.split(":", 2)
        if active == "*":
            return unescape(ssid), int(signal)
    return device.get("GENERAL.CONNECTION", "Wi-Fi"), None


def render(devices, routes):
    device = choose_device(devices, routes)
    if device is None:
        connecting = [d for d in devices if 40 <= state(d) <= 90]
        if connecting:
            name = connecting[0].get("GENERAL.CONNECTION", "network")
            return {"text": "󰤨   Connecting…", "class": "connecting",
                    "tooltip": html.escape(f"Connecting to {name}")}
        return {"text": "󰤭   disconnected", "class": "disconnected",
                "tooltip": "No connected Ethernet or Wi-Fi connection"}

    name = device.get("GENERAL.CONNECTION", "")
    ifname = device["GENERAL.DEVICE"]
    ips = addresses(device)
    if device["GENERAL.TYPE"] == "wifi":
        try:
            name, signal = wifi_details(device)
        except (OSError, ValueError, subprocess.SubprocessError):
            signal = None
        icons = ["󰤯", "󰤟", "󰤢", "󰤥", "󰤨"]
        icon = icons[min(signal // 20, 4)] if signal is not None else "󰤨"
        label = name or "Wi-Fi"
        kind = "wifi"
        detail = f"Wi-Fi: {name}"
        if signal is not None:
            detail += f" ({signal}%)"
    else:
        icon, kind = "󰈀", "ethernet"
        label = "LAN"
        for address in ips:
            if ipaddress.ip_interface(address).version == 4:
                label = f"LAN {address}"
                break
        detail = f"Ethernet: {name}"

    tooltip = [detail, f"Interface: {ifname}", *ips]
    if not any(r.get("dev") == ifname for r in routes):
        tooltip.append("Connected; no default route on this interface")
    tooltip.append("Preference: Ethernet, then Wi-Fi")
    return {"text": html.escape(f"{icon}   {label}"), "class": kind,
            "tooltip": html.escape("\n".join(tooltip))}


def main():
    try:
        output = run("nmcli", "-t", "-f",
                     "GENERAL.DEVICE,GENERAL.TYPE,GENERAL.STATE,GENERAL.CONNECTION,"
                     "IP4.ADDRESS,IP6.ADDRESS", "device", "show")
        result = render(devices_from(output), default_routes())
    except (OSError, ValueError, subprocess.SubprocessError):
        # A failed status query is unknown, not proof of disconnection.
        result = {"text": "󰤨   status unavailable", "class": "unknown",
                  "tooltip": "Unable to read NetworkManager connection status"}
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
