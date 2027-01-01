"""Mesure le réseau du VM et écrit report.json pour l'interface.

Sur le PC : python collecter_rapport.py agent@IP_DU_VM
Ajouter --boucle pour rafraîchir toutes les 30 secondes.
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

CARTE = "ens33"
IP_TEST = "1.1.1.1"
DOMAINE = "ubuntu.com"


def lancer(*commande):
    try:
        r = subprocess.run(commande, capture_output=True, text=True, timeout=20,
                           env={**os.environ, "LC_ALL": "C"})
        return r.returncode, r.stdout
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def ip_json(*args):
    code, sortie = lancer("ip", "-j", "-4", *args)
    try:
        return json.loads(sortie) if code == 0 and sortie.strip() else []
    except ValueError:
        return []


def ping(cible, *options):
    code, sortie = lancer("ping", "-c", "4", "-W", "2", *options, cible)
    perte = re.search(r"([\d.]+)% packet loss", sortie)
    return code == 0, float(perte.group(1)) if perte else None


def mesurer():
    liens = ip_json("addr", "show", "dev", CARTE)
    adresses = [f"{a['local']}/{a['prefixlen']}" for lien in liens
                for a in lien.get("addr_info", [])
                if a.get("local") and not a["local"].startswith("169.254.")]
    routes = ip_json("route", "show", "default", "dev", CARTE)
    passerelle = routes[0].get("gateway") if routes else None

    passerelle_ok = ping(passerelle)[0] if passerelle else False
    wan_ok, perte = ping(IP_TEST)
    # certaines passerelles ignorent le ping : dans ce cas on ne juge pas la MTU
    mtu_ok = ping(passerelle, "-M", "do", "-s", "1472")[0] if passerelle_ok else None

    debut = time.time()
    try:
        socket.getaddrinfo(DOMAINE, 443)
        dns_ok = True
    except OSError:
        dns_ok = False
    latence = round((time.time() - debut) * 1000) if dns_ok else None

    try:
        serveurs = re.findall(r"^nameserver\s+(\S+)",
                              Path("/etc/resolv.conf").read_text(), re.M)
    except OSError:
        serveurs = []

    if not adresses or not passerelle or not wan_ok:
        module, gravite = "LAYER3", "CRITICAL"
        cause = ("Pas d'adresse IP" if not adresses else
                 "Pas de passerelle" if not passerelle else
                 f"{IP_TEST} ne répond pas au ping")
    elif not dns_ok:
        module, gravite, cause = "DNS", "CRITICAL", f"{DOMAINE} ne se résout pas"
    elif perte or mtu_ok is False:
        module, gravite = "PERFORMANCE", "DEGRADED"
        cause = f"Pertes WAN : {perte} %" if perte else "Problème de MTU"
    else:
        module, gravite, cause = "NONE", "OK", None

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": socket.gethostname(),
        "layer3": {
            "interface": CARTE,
            "link_up": any("UP" in lien.get("flags", []) for lien in liens),
            "has_carrier": any("LOWER_UP" in lien.get("flags", []) for lien in liens),
            "ipv4": adresses[0] if adresses else None,
            "default_gateway": passerelle,
            "gateway_reachable": passerelle_ok,
            "wan_ip_reachable": wan_ok,
        },
        "dns": {
            "systemd_resolved_active": lancer("systemctl", "is-active", "systemd-resolved")[0] == 0,
            "nameservers": serveurs,
            "resolution_ok": dns_ok,
            "latency_ms": latence,
            "failed_domain": None if dns_ok else DOMAINE,
        },
        "performance": {"wan_packet_loss_pct": perte, "mtu_check_lan_ok": mtu_ok},
        "diagnosis": {"module": module, "root_cause": cause, "severity": gravite,
                      "auto_fix_eligible": False},
    }


def collecter(vm):
    # ce fichier s'envoie lui-même au VM, rien à installer là-bas
    r = subprocess.run(["ssh", vm, "python3", "-", "--local"],
                       input=Path(__file__).read_bytes(), stdout=subprocess.PIPE, timeout=120)
    if r.returncode:
        raise SystemExit("La connexion au VM a échoué.")
    rapport = json.loads(r.stdout)
    Path("report.json").write_text(json.dumps(rapport, indent=2), encoding="utf-8")
    print("report.json écrit :", rapport["diagnosis"]["severity"])


if __name__ == "__main__":
    if "--local" in sys.argv:
        print(json.dumps(mesurer()))
    elif len(sys.argv) < 2:
        raise SystemExit("Usage : python collecter_rapport.py agent@IP_DU_VM")
    else:
        collecter(sys.argv[1])
        while "--boucle" in sys.argv:
            time.sleep(30)
            collecter(sys.argv[1])
