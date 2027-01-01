"""Diagnostic réseau (LECTURE SEULE).

La source est choisie par nous (.env : SOURCE_RESEAU), jamais par le modèle :
    reel (défaut) | normal | dns | layer3 | performance

Écrire le rapport du tableau de bord : python -m reseau.diagnostic [--boucle]
"""
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

DOSSIER = Path(__file__).parent
EXEMPLES = {"normal": "network_status.json", "dns": "dns_failure.json",
            "layer3": "layer3_failure.json", "performance": "performance_failure.json"}
RAPPORT = DOSSIER.parent / "sysadmin_front" / "report.json"


def lire_mesures():
    """Renvoie (source, mesures)."""
    source = os.getenv("SOURCE_RESEAU", "reel").strip().lower()
    if source == "reel":
        from reseau.network_collector import collect
        return source, collect()
    if source not in EXEMPLES:
        raise ValueError(f"SOURCE_RESEAU inconnue : {source}")
    return source, json.loads((DOSSIER / EXEMPLES[source]).read_text(encoding="utf-8"))


def diagnostic_reseau():
    """Outil de l'agent : résumé court des mesures réseau."""
    source, m = lire_mesures()
    couche3 = m.get("layer3")
    if couche3:
        couche3 = dict(couche3)
        actives = couche3.get("active_interfaces", [])
        couche3["interfaces"] = {n: i for n, i in couche3.get("interfaces", {}).items()
                                 if n in actives or not actives}
        couche3["wan_test"] = {k: v for k, v in couche3.get("wan_test", {}).items() if k != "output"}
    resultat = {
        "source": "mesure réelle de cette machine" if source == "reel"
                  else f"SIMULATION (fichier d'exemple {EXEMPLES[source]}), pas une mesure réelle",
        "diagnosis": m.get("diagnosis"),
        "layer3": couche3, "dns": m.get("dns"), "performance": m.get("performance"),
    }
    return json.dumps({k: v for k, v in resultat.items() if v is not None}, ensure_ascii=False)


def vers_rapport(m):
    """Convertit les mesures au format attendu par sysadmin_front/report.py."""
    c, d, p = m.get("layer3", {}), m.get("dns", {}), m.get("performance", {})
    interface, infos = next(((n, i) for n, i in c.get("interfaces", {}).items()
                             if not n.startswith("lo") and i.get("ipv4")),
                            next(iter(c.get("interfaces", {}).items()), (None, {})))
    wan = c.get("wan_test", {})
    perte = re.search(r"([\d.]+)% packet loss", wan.get("output", ""))
    latence = re.search(r"= [\d.]+/([\d.]+)/", wan.get("output", ""))
    texte = " ".join(m.get("diagnosis", []))

    # Ordre bottom-up : IP et routage, puis DNS, puis performances
    if c and (not c.get("active_interfaces") or not c.get("default_gateway") or not wan.get("success")):
        module, gravite = "LAYER3", "CRITICAL"
    elif d and not d.get("success"):
        module, gravite = "DNS", "CRITICAL"
    elif "Erreurs réseau" in texte or "Pertes de paquets" in texte:
        module, gravite = "PERFORMANCE", "DEGRADED"
    else:
        module, gravite = "NONE", "OK"

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": m.get("host", {}).get("hostname", "exemple"),
        "layer3": {"interface": interface,
                   "link_up": infos.get("state") == "UP" if infos else None,
                   "ipv4": ", ".join(infos.get("ipv4", [])) or None,
                   "default_gateway": c.get("default_gateway"),
                   "wan_ip_reachable": wan.get("success")},
        "dns": {"resolution_ok": d.get("success"), "latency_ms": d.get("response_time_ms"),
                "failed_domain": d.get("domain") if d.get("success") is False else None},
        "performance": {"wan_packet_loss_pct": float(perte[1]) if perte else None,
                        "wan_latency_ms": float(latence[1]) if latence else None,
                        "rx_dropped_delta": None, "tx_dropped_delta": None},
        "diagnosis": {"module": module, "severity": gravite,
                      "root_cause": None if module == "NONE" else texte,
                      "auto_fix_eligible": False, "groq_available": False},
    }


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv(DOSSIER.parent / ".env")
    while True:
        source, mesures = lire_mesures()
        rapport = vers_rapport(mesures)
        if source != "reel":
            rapport["host"] = f"SIMULATION ({source})"
        tmp = RAPPORT.with_suffix(".tmp")
        tmp.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, RAPPORT)
        print(source, rapport["diagnosis"]["module"], rapport["diagnosis"]["severity"])
        if "--boucle" not in sys.argv:
            break
        time.sleep(30)
