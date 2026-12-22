"""Le pont : relie l'interface de Bamba à nos modules et à l'exécuteur.

charger_incidents() : lit le log, renvoie des alertes au format de l'interface.
decider(alerte, decision) : appelle l'exécuteur, enregistre dans l'historique.
"""
import os
import sys
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "modules"))

from dotenv import load_dotenv

load_dotenv(RACINE / ".env")

from analyste import analyser_incident
from executeur import executer
from historique import enregistrer
from operateur import proposer_action
from sentinelle import analyser

PRIORITES = {"CRITIQUE": "P1", "MOYEN": "P3", "FAIBLE": "P5"}
FICHIER_DEFAUT = "tests/scenario3_nginx_arrete.log"


def _minutes_depuis(fin):
    try:
        return max(1, int((datetime.now() - datetime.fromisoformat(fin)).total_seconds() // 60))
    except (TypeError, ValueError):
        return 1


def _vers_alerte(incident):
    """Convertit un incident (nos modules) en alerte (format de l'interface)."""
    if incident["type"] == "nginx_arrete":
        titre = "Service Web Nginx arrêté"
    else:
        titre = f"Attaque brute-force SSH depuis {incident['source_ip']}"
    return {
        "id": incident["id"],
        "title": titre,
        "priority": PRIORITES.get(incident["gravite"], "P5"),
        "server": incident["source_ip"] if incident["type"] != "nginx_arrete" else "srv-sysadmin",
        "minutes": _minutes_depuis(incident.get("fin")),
        "description": " ; ".join(incident.get("faits", [])),
        "details": incident.get("hypothese", ""),
        "action": incident.get("recommandation", ""),
        "command": incident.get("commande_proposee", "") if incident["statut"] == "EN_ATTENTE_VALIDATION" else "",
        "incident": incident,
    }


def charger_incidents(fichier=None):
    """Lit le log (FICHIER_LOGS du .env, sinon le scénario nginx) et renvoie les alertes."""
    chemin = Path(fichier or os.getenv("FICHIER_LOGS") or FICHIER_DEFAUT)
    if not chemin.is_absolute():
        chemin = RACINE / chemin
    lignes = chemin.read_text(encoding="utf-8", errors="replace").splitlines()
    return [_vers_alerte(proposer_action(analyser_incident(i))) for i in analyser(lignes)]


def decider(alerte, decision):
    """decision : "valider" ou "refuser". Renvoie (statut, message)."""
    resultat = executer(alerte["incident"], decision)
    enregistrer(resultat)
    return resultat["statut"], resultat.get("message", "")

def mode_reel():
    """Vrai si .env contient MODE_EXECUTION=REEL (pour l'affichage)."""
    return os.getenv("MODE_EXECUTION", "SIMULATION").strip().upper() == "REEL"