#!/usr/bin/env python3
"""Détecte une panne DNS. Ne corrige rien : propose seulement."""
import json
import socket
import subprocess

CARTE = "ens33"


def internet_par_ip():
    """Vrai si on joint Internet sans utiliser le DNS."""
    for ip, port in (("1.1.1.1", 443), ("8.8.8.8", 53)):
        try:
            with socket.create_connection((ip, port), timeout=3):
                return True
        except OSError:
            pass
    return False


def resout(nom):
    try:
        r = subprocess.run(["getent", "ahosts", nom],
                           capture_output=True, timeout=10)
        return r.returncode == 0
    except subprocess.TimeoutExpired:
        return False


def diagnostiquer():
    # Sans Internet, le problème n'est pas (seulement) le DNS
    if not internet_par_ip() or resout("ubuntu.com") or resout("google.com"):
        return []
    return [{
        "type": "dns_en_panne",
        "gravite": "CRITIQUE",
        "cause": "Les noms ne sont plus résolus",
        "preuve": "Internet répond par IP, pas par nom",
        "commandes": [f"sudo resolvectl revert {CARTE}",
                      f"sudo networkctl reconfigure {CARTE}"],
        "verification": "getent hosts ubuntu.com",
    }]


if __name__ == "__main__":
    print(json.dumps(diagnostiquer(), ensure_ascii=False, indent=2))
