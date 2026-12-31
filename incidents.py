"""Outil de l'agent (LECTURE SEULE) : liste les incidents trouvés dans les logs.

Le fichier lu est choisi par nous (.env : FICHIER_LOGS), jamais par le modèle.
Les lignes de log brutes ne sont pas transmises au modèle.
"""
import os
from pathlib import Path

from modules.analyste import analyser_incident
from modules.operateur import proposer_action
from modules.sentinelle import analyser

RACINE = Path(__file__).parent
ORDRE = {"CRITIQUE": 0, "MOYEN": 1, "FAIBLE": 2}


def lister_incidents():
    """Renvoie un résumé des incidents, les plus graves en premier."""
    fichier = RACINE / os.getenv("FICHIER_LOGS", "tests/scenario2_force_brute_ssh_rdp.log")
    lignes = fichier.read_text(encoding="utf-8", errors="replace").splitlines()
    resultats = [proposer_action(analyser_incident(i)) for i in analyser(lignes)]
    if not resultats:
        return "Aucun incident détecté (attaque SSH ou arrêt de Nginx)."
    resultats.sort(key=lambda r: ORDRE.get(r["gravite"], 3))
    blocs = []
    for r in resultats:
        blocs.append(f"{r['id']} | gravité {r['gravite']} | source {r['source_ip']}\n"
                     f"faits : {'; '.join(r['faits'])}\n"
                     f"hypothèse : {r['hypothese']}\n"
                     f"recommandation : {r['recommandation']}\n"
                     f"action proposée (non exécutée) : {r['commande_proposee'] or 'aucune'}")
    return "\n\n".join(blocs)
