"""L'Exécuteur (mode SIMULATION) : n'agit qu'après validation humaine. Il ne modifie rien.

Test :
    python executeur.py tests/scenario2_force_brute_ssh_rdp.log
"""
import sys
from pathlib import Path

from historique import enregistrer
from modules.operateur import ACTIONS_AUTORISEES, _ip_bloquable


def construire_commande(action, parametres):
    """La commande est construite ICI, jamais reprise d'un texte reçu."""
    if action not in ACTIONS_AUTORISEES:
        raise ValueError("action non autorisée")
    if action == "restart_nginx":
        return "sudo systemctl restart nginx"
    ip, raison = _ip_bloquable(parametres.get("ip", ""))
    if not ip:
        raise ValueError(raison)
    return f"sudo ufw deny from {ip}"


def executer(incident, decision):
    """decision : "valider" ou "refuser". Renvoie une copie de l'incident mise à jour."""
    resultat = dict(incident)
    if incident.get("statut") != "EN_ATTENTE_VALIDATION":
        resultat["message"] = "rien à exécuter (pas en attente de validation)"
        return resultat
    if decision != "valider":  # tout ce qui n'est pas une validation claire est un refus
        resultat.update(statut="REFUSE", message="refusé : aucune commande")
        return resultat
    try:
        commande = construire_commande(incident.get("action"), incident.get("parametres", {}))
    except ValueError as erreur:
        resultat.update(statut="ECHEC", message=str(erreur))
        return resultat
    resultat.update(statut="SIMULE", message=f"[SIMULATION] {commande}")
    return resultat


if __name__ == "__main__":
    from dotenv import load_dotenv

    from modules.analyste import analyser_incident
    from modules.operateur import proposer_action
    from modules.sentinelle import analyser

    load_dotenv()
    if len(sys.argv) != 2:
        sys.exit("Usage : python executeur.py fichier.log")
    lignes = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace").splitlines()
    for inc in analyser(lignes):
        r = proposer_action(analyser_incident(inc))
        if r["statut"] != "EN_ATTENTE_VALIDATION":
            continue
        print(f"\n{r['id']}  {r['gravite']}  proposition : {r['commande_proposee']}")
        choix = input("Valider ? (o/n) : ").strip().lower()
        r = executer(r, "valider" if choix == "o" else "refuser")
        enregistrer(r)
        print(f"  {r['statut']} : {r['message']}")
