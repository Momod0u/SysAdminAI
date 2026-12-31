#!/usr/bin/env python3
"""Surveille la VM en continu avec les modules de l'équipe.

Ce programme détecte et propose. Il n'exécute AUCUNE action.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE / "modules"))

from analyste import analyser_incident, calculer_gravite
from operateur import proposer_action
from sentinelle import analyser
import importlib

INTERVALLE = 10  # secondes entre deux vérifications
ALERTES = Path(os.getenv("STATE_DIRECTORY", ".")) / "alertes.jsonl"

# Modules réseau : chacun a une fonction diagnostiquer() qui renvoie une liste d'alertes.
# Ajouter ici reseau_dns, reseau_ip, reseau_services quand ils sont prêts.
MODULES_RESEAU = []
for _nom in ("reseau_perf", "reseau_dns"):
    try:
        MODULES_RESEAU.append(importlib.import_module(_nom))
    except Exception as _e:  # un module absent ou cassé ne doit pas empêcher la surveillance de démarrer
        print(f"Module {_nom} indisponible : {type(_e).__name__} {_e}", flush=True)

SOURCES = [
    # échecs et réussites SSH des 15 dernières minutes
    ["-t", "sshd", "-t", "sshd-session", "--since", "-15min"],
    # arrêts et démarrages de nginx depuis le démarrage de la VM
    ["-u", "nginx", "-b", "-n", "200"],
]


def lire_journal():
    lignes = []
    for filtre in SOURCES:
        r = subprocess.run(
            ["journalctl", "--no-pager", "-q", "-o", "short-iso", *filtre],
            capture_output=True, text=True, errors="replace", timeout=20)
        if r.returncode != 0:
            print("Lecture du journal impossible :", r.stderr.strip(), flush=True)
        lignes += r.stdout.splitlines()
    return lignes


def verifier(deja_vus):
    """Signale les nouveaux incidents. Renvoie ceux qui sont en cours."""
    en_cours = set()
    for incident in analyser(lire_journal()):
        cle = (incident["type"], incident["source_ip"],
               calculer_gravite(incident), incident["connexion_reussie_apres"])
        en_cours.add(cle)
        if cle in deja_vus:
            continue
        alerte = proposer_action(analyser_incident(incident))
        alerte["detecte_le"] = datetime.now().isoformat(timespec="seconds")
        with ALERTES.open("a", encoding="utf-8") as f:
            f.write(json.dumps(alerte, ensure_ascii=False) + "\n")
        print(f"ALERTE {alerte['gravite']} | {alerte['type']} | {alerte['source_ip']} | "
              f"proposition : {alerte['commande_proposee'] or 'aucune'}", flush=True)
    return en_cours


def _vers_alerte(a):
    """Met une alerte réseau (format du plan) au format des autres alertes de surveillance."""
    maintenant = datetime.now(timezone.utc).replace(tzinfo=None)  # UTC : indépendant du fuseau de la VM
    return {
        "id": f"NET-{a['type']}-{maintenant:%H%M%S}",
        "type": a["type"], "gravite": a["gravite"], "source_ip": "localhost",
        "hypothese": a["cause"], "faits": [a["preuve"]],
        "recommandation": a.get("conseil") or (f"Après réparation, vérification : {a['verification']}"
                                               if a.get("verification") else ""),
        "commande_proposee": " puis ".join(a.get("commandes") or []) or None,
        "commandes": a.get("commandes", []), "verification": a.get("verification"),
        "explication_source": "regles",
        "detecte_le": maintenant.isoformat(timespec="seconds"),
    }


def verifier_reseau(deja_vus):
    """Appelle les modules réseau. Ne plante jamais : un module en panne n'arrête pas les autres."""
    en_cours = set()
    for module in MODULES_RESEAU:
        try:
            for a in module.diagnostiquer():
                cle = (a["type"], a["gravite"])
                en_cours.add(cle)
                if cle in deja_vus:
                    continue
                alerte = _vers_alerte(a)
                with ALERTES.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(alerte, ensure_ascii=False) + "\n")
                print(f"ALERTE {alerte['gravite']} | {alerte['type']} | {a['preuve']} | "
                      f"proposition : {alerte['commande_proposee'] or 'aucune'}", flush=True)
        except Exception as e:
            print(f"Erreur module {getattr(module, '__name__', module)} :", type(e).__name__, e, flush=True)
    return en_cours


def main():
    print("SysAdmin AI : surveillance démarrée", flush=True)
    deja_vus = set()
    deja_reseau = set()
    while True:
        try:
            deja_vus = verifier(deja_vus)
        except Exception as e:  # on continue à surveiller même après une erreur
            print("Erreur :", type(e).__name__, e, flush=True)
        deja_reseau = verifier_reseau(deja_reseau)
        time.sleep(INTERVALLE)


if __name__ == "__main__":
    main()
