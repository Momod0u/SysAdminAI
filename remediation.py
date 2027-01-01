"""Réparations réseau : sauvegarde, action, nouveau test, retour arrière si échec.

Simulation par défaut. Mode réel seulement si MODE_EXECUTION=REEL.
Les commandes sont écrites ici : rien de ce qui vient du JSON n'est exécuté.

Test :
    python remediation.py tests/reseau_dns_resolved_arrete.json
    (--local pour lancer les commandes sur la machine elle-même, donc sur la VM)
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent
JOURNAL = RACINE / "remediations.jsonl"

# Une entrée par panne autorisée
ACTIONS = {
    "RESOLVED_DOWN": {
        "module": "DNS",
        "sauvegarde": ["systemctl is-active systemd-resolved", "cat /etc/resolv.conf"],
        "action": "sudo -n /usr/bin/systemctl restart systemd-resolved",
        "tests": ["systemctl is-active systemd-resolved", "resolvectl query google.com"],
        # un redémarrage ne modifie aucun fichier, il n'y a donc rien à annuler
        "retour_arriere": None,
    },
}


def mode_reel():
    return os.getenv("MODE_EXECUTION", "SIMULATION").strip().upper() == "REEL"


def lancer_local(commande):
    """Lance une commande sur la machine. Renvoie (code, sortie, erreur)."""
    r = subprocess.run(commande.split(), capture_output=True, text=True, timeout=20)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def refus(etat):
    """Renvoie la raison pour laquelle on ne doit rien faire, ou None."""
    diagnostic = etat.get("diagnosis", {})
    action = ACTIONS.get(diagnostic.get("root_cause"))
    if not action or diagnostic.get("module") != action["module"]:
        return "aucune réparation prévue pour cette cause"
    if diagnostic.get("auto_fix_eligible") is not True:
        return "réparation automatique non autorisée par le diagnostic"
    # on vérifie les couches du bas avant de toucher au DNS
    couche3 = etat.get("layer3", {})
    for champ in ("link_up", "has_carrier", "gateway_reachable", "wan_ip_reachable"):
        if couche3.get(champ) is not True:
            return f"problème plus bas dans le réseau ({champ}) : on ne touche pas au DNS"
    return None


def tester(commandes, lancer, essais=3, attente=2):
    """Vrai si tous les tests passent. On réessaie, le service met un moment à repartir."""
    for essai in range(essais):
        resultats = [lancer(c) for c in commandes]
        if all(code == 0 for code, _, _ in resultats):
            return True
        if essai < essais - 1:
            time.sleep(attente)
    return False


def reparer(etat, lancer=lancer_local, attente=2):
    """Applique la réparation prévue. Renvoie un dictionnaire (statut, message...)."""
    cause = etat.get("diagnosis", {}).get("root_cause")
    resultat = {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "cause": cause}
    raison = refus(etat)
    if raison:
        return _noter(resultat, "REFUSE", raison)
    action = ACTIONS[cause]
    if not mode_reel():
        return _noter(resultat, "SIMULE", f"[SIMULATION] {action['action']}")
    try:
        resultat["sauvegarde"] = {c: lancer(c)[1] for c in action["sauvegarde"]}
        code, sortie, erreur = lancer(action["action"])
        if code == 0 and tester(action["tests"], lancer, attente=attente):
            return _noter(resultat, "EXECUTE", "réparé et vérifié")
        message = "le test échoue toujours après l'action" if code == 0 else (erreur or sortie or f"code {code}")
        if action["retour_arriere"]:
            lancer(action["retour_arriere"])
            message += " (retour arrière effectué)"
    except Exception as e:
        message = f"commande impossible : {type(e).__name__}"
    return _noter(resultat, "ECHEC", message)


def _noter(resultat, statut, message):
    resultat.update(statut=statut, message=message)
    with JOURNAL.open("a", encoding="utf-8") as f:
        f.write(json.dumps(resultat, ensure_ascii=False) + "\n")
    return resultat


if __name__ == "__main__":
    arguments = [a for a in sys.argv[1:] if a != "--local"]
    if len(arguments) != 1:
        sys.exit("Usage : python remediation.py etat.json [--local]")
    try:
        from dotenv import load_dotenv
        load_dotenv(RACINE / ".env")
    except ImportError:
        pass  # sur la VM, les réglages viennent de l'environnement
    if "--local" in sys.argv:
        lancer = lancer_local
    else:
        from executeur import lancer_sur_vm as lancer
    r = reparer(json.loads(Path(arguments[0]).read_text(encoding="utf-8")), lancer)
    print(f"{r['statut']} : {r['message']}")
