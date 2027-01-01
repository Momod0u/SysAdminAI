#!/usr/bin/env python3
import json
import socket
import platform
import subprocess
import time
from datetime import datetime, timezone

import psutil

PING_TARGET = "1.1.1.1"
DNS_TARGET = "google.com"
PING_COUNT = 4
TIMEOUT = 2
DELAI_COMMANDE = 15  # 4 pings durent plus de 2 s
MAC = platform.system() == "Darwin"


def run_command(command):
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=DELAI_COMMANDE
        )
        return result.stdout.strip(), result.returncode
    except Exception as error:
        return str(error), 1


def get_interfaces():
    interfaces = {}

    stats = psutil.net_if_stats()
    addresses = psutil.net_if_addrs()

    for name, info in stats.items():
        ipv4 = []

        for address in addresses.get(name, []):
            if address.family == socket.AF_INET:
                ipv4.append(address.address)

        interfaces[name] = {
            "state": "UP" if info.isup else "DOWN",
            "ipv4": ipv4,
            "speed_mbps": info.speed,
            "mtu": info.mtu
        }

    return interfaces


def get_default_gateway():
    if MAC:  # pas de commande "ip" sur macOS
        output, code = run_command(["route", "-n", "get", "default"])
        for line in output.splitlines():
            if code == 0 and line.strip().startswith("gateway:"):
                return line.split(":", 1)[1].strip()
        return None

    output, code = run_command(["ip", "route", "show", "default"])

    if code != 0 or not output:
        return None

    parts = output.split()

    if "via" in parts:
        return parts[parts.index("via") + 1]

    return None


def ping(target):
    output, code = run_command([
        "ping", "-c", str(PING_COUNT),
        "-W", str(TIMEOUT * 1000 if MAC else TIMEOUT), target  # macOS compte en ms
    ])

    return {
        "target": target,
        "success": code == 0,
        "output": output
    }


def test_dns():
    try:
        start = time.time()
        address = socket.gethostbyname(DNS_TARGET)
        elapsed = round((time.time() - start) * 1000, 2)

        return {
            "success": True,
            "domain": DNS_TARGET,
            "resolved_ip": address,
            "response_time_ms": elapsed
        }
    except socket.gaierror as error:
        return {
            "success": False,
            "domain": DNS_TARGET,
            "error": str(error)
        }


def get_performance():
    counters = psutil.net_io_counters()

    return {
        "bytes_sent": counters.bytes_sent,
        "bytes_received": counters.bytes_recv,
        "packets_sent": counters.packets_sent,
        "packets_received": counters.packets_recv,
        "errors_in": counters.errin,
        "errors_out": counters.errout,
        "drops_in": counters.dropin,
        "drops_out": counters.dropout
    }


def collect():
    interfaces = get_interfaces()
    gateway = get_default_gateway()

    active_interfaces = [
        name for name, info in interfaces.items()
        if info["state"] == "UP" and info["ipv4"]
    ]

    wan_test = ping(PING_TARGET)
    dns_test = test_dns()

    diagnosis = []

    if not active_interfaces:
        diagnosis.append("Aucune interface réseau active avec IPv4.")

    if gateway is None:
        diagnosis.append("Passerelle par défaut absente.")

    if not wan_test["success"]:
        diagnosis.append("Connexion WAN inaccessible par adresse IP.")

    if not dns_test["success"]:
        diagnosis.append("Échec de résolution DNS.")

    performance = get_performance()
    paquets = performance["packets_sent"] + performance["packets_received"]
    # Compteurs cumulés depuis le démarrage : on signale au-delà de 0,5 %
    if paquets and (performance["errors_in"] + performance["errors_out"]) / paquets > 0.005:
        diagnosis.append("Erreurs réseau détectées.")
    if paquets and (performance["drops_in"] + performance["drops_out"]) / paquets > 0.005:
        diagnosis.append("Pertes de paquets détectées.")

    if not diagnosis:
        diagnosis.append("Fonctionnement réseau normal.")

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": {
            "hostname": socket.gethostname(),
            "system": platform.system(),
            "platform": platform.platform()
        },
        "layer3": {
            "interfaces": interfaces,
            "active_interfaces": active_interfaces,
            "default_gateway": gateway,
            "wan_test": wan_test
        },
        "dns": dns_test,
        "performance": performance,
        "diagnosis": diagnosis
    }


if __name__ == "__main__":
    result = collect()

    with open("network_status.json", "w", encoding="utf-8") as file:
        json.dump(result, file, indent=4, ensure_ascii=False)

    print(json.dumps(result, indent=4, ensure_ascii=False))