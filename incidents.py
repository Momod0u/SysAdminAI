"""Outil de l'agent (LECTURE SEULE) : liste les incidents trouvés dans les logs.

La source lue (VM ou fichier) est choisie par nous (.env : FICHIER_LOGS), jamais par le modèle.
Les lignes de log brutes ne sont pas transmises au modèle.
"""
import pont  # même lecture que l'interface : VM ou fichier selon le .env

ORDRE = {"CRITIQUE": 0, "MOYEN": 1, "FAIBLE": 2}


def lister_incidents():
    """Renvoie un résumé des incidents, les plus graves en premier."""
    resultats = [a["incident"] for a in pont.charger_incidents()]
    if not resultats:
        return "Aucun incident détecté (attaque SSH ou arrêt de Nginx)."
    resultats.sort(key=lambda r: ORDRE.get(r["gravite"], 3))
    blocs = []
    for r in resultats:
        blocs.append(f"{r['id']} | gravité {r['gravite']} | source {r['source_ip']}\n"
                     f"faits : {'; '.join(r['faits'])}\n"
                     f"hypothèse (non prouvée) : {r['hypothese']}\n"
                     f"recommandation : {r['recommandation']}\n"
                     f"action proposée (non exécutée) : {r['commande_proposee'] or 'aucune'}")
    return "\n\n".join(blocs)
