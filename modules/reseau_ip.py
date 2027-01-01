#!/usr/bin/env python3
"""Détecte une adresse IP ou une passerelle manquante. Propose seulement."""
import json
import subprocess

CARTE = "ens33"


def ip_json(*args):
    r = subprocess.run(["ip", "-j", *args], capture_output=True,
                       text=True, timeout=10)
    return json.loads(r.stdout or "[]")


def alerte(type_, cause, preuve):
    return {
        "type": type_,
        "gravite": "CRITIQUE",
        "cause": cause,
        "preuve": preuve,
        "commandes": [f"sudo networkctl reconfigure {CARTE}"],
        "verification": f"ip -4 route show default dev {CARTE}",
    }


def diagnostiquer():
    adresses = [a["local"]
                for carte in ip_json("-4", "addr", "show", "dev", CARTE)
                for a in carte.get("addr_info", [])
                if a.get("local")]
    if not [a for a in adresses if not a.startswith("169.254.")]:
        return [alerte("adresse_ip_manquante",
                       "La carte n'a pas d'adresse IP valide",
                       f"Aucune adresse IPv4 utilisable sur {CARTE}")]

    if not ip_json("-4", "route", "show", "default", "dev", CARTE):
        return [alerte("passerelle_manquante",
                       "La route par défaut a disparu",
                       f"Aucune passerelle par défaut sur {CARTE}")]
    return []


if __name__ == "__main__":
    print(json.dumps(diagnostiquer(), ensure_ascii=False, indent=2))
