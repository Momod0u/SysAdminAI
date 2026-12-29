#!/usr/bin/env python3
"""Surveille la VM en continu avec les modules de l'équipe.

Ce programme détecte et propose. Il n'exécute AUCUNE action.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE / "modules"))

from analyste import analyser_incident, calculer_gravite
from operateur import proposer_action
from sentinelle import analyser

INTERVALLE = 10  # secondes entre deux vérifications
ALERTES = Path(os.getenv("STATE_DIRECTORY", ".")) / "alertes.jsonl"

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


def main():
    print("SysAdmin AI : surveillance démarrée", flush=True)
    deja_vus = set()
    while True:
        try:
            deja_vus = verifier(deja_vus)
        except Exception as e:  # on continue à surveiller même après une erreur
            print("Erreur :", type(e).__name__, e, flush=True)
        time.sleep(INTERVALLE)


if __name__ == "__main__":
    main()
