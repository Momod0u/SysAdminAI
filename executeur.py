"""L'Exécuteur : n'agit qu'après validation humaine.

Mode SIMULATION par défaut. Mode REEL seulement si .env contient MODE_EXECUTION=REEL.
En mode REEL, seuls restart_nginx et reparer_dns sont exécutés ; block_ip reste simulé pour l'instant.

Test :
    python executeur.py tests/scenario3_nginx_arrete.log
"""
import os
import sys
import time
from pathlib import Path

import paramiko

from historique import enregistrer
from modules.operateur import ACTIONS_AUTORISEES, COMMANDES_DNS, _ip_bloquable


def mode_reel():
    """REEL seulement si .env contient exactement MODE_EXECUTION=REEL. Sinon : SIMULATION."""
    return os.getenv("MODE_EXECUTION", "SIMULATION").strip().upper() == "REEL"


def lancer_sur_vm(commande):
    """Exécute UNE commande sur la VM. Renvoie (code_retour, sortie, erreur)."""
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            os.getenv("VM_HOTE"),
            username=os.getenv("VM_UTILISATEUR"),
            password=os.getenv("VM_MOT_DE_PASSE"),
            timeout=10,
        )
        _, sortie, erreur = client.exec_command(commande, timeout=30)
        code = sortie.channel.recv_exit_status()
        return code, sortie.read().decode().strip(), erreur.read().decode().strip()
    finally:
        client.close()


def verifier_nginx():
    """Après un redémarrage : le service est-il actif ? Renvoie (ok, détail)."""
    code, sortie, _ = lancer_sur_vm("systemctl is-active nginx")
    if code != 0 or sortie != "active":
        return False, f"service nginx : {sortie or 'inconnu'}"
    code, sortie, _ = lancer_sur_vm("curl -s -o /dev/null -w '%{http_code}' http://localhost")
    if sortie != "200":
        return False, f"service actif mais le site répond {sortie or 'rien'}"
    return True, "service actif et site répond 200"


def verifier_dns(tentatives=6, pause=3):
    """Après réparation : ubuntu.com se résout-il ? On réessaie, le réseau met quelques secondes à revenir."""
    for i in range(tentatives):
        try:
            code, sortie, _ = lancer_sur_vm("getent hosts ubuntu.com")
            if code == 0 and sortie:
                return True, "ubuntu.com se résout à nouveau"
        except Exception:
            pass  # la connexion peut être coupée un instant pendant la reconfiguration
        if i < tentatives - 1:
            time.sleep(pause)
    return False, "ubuntu.com ne se résout toujours pas"


def _reparer_dns(resultat, commande):
    """Lance les commandes fixes dans l'ordre, puis vérifie. S'arrête à la première commande refusée."""
    for i, cmd in enumerate(COMMANDES_DNS):
        try:
            code, sortie, erreur = lancer_sur_vm(cmd)
        except Exception:
            if i == 0:
                raise  # VM injoignable dès le départ
            continue  # connexion coupée pendant networkctl : on vérifie ensuite avec une nouvelle connexion
        if code != 0:
            resultat.update(statut="ECHEC", message=f"commande refusée (code {code}) : {erreur or sortie}")
            return resultat
    ok, detail = verifier_dns()
    resultat.update(statut="EXECUTE" if ok else "ECHEC", message=f"[REEL] {commande} : {detail}")
    return resultat


ACTIONS_REELLES = {"restart_nginx", "reparer_dns"}  # les seules exécutées pour de vrai en mode REEL


def construire_commande(action, parametres):
    """La commande est construite ICI, jamais reprise d'un texte reçu."""
    if action not in ACTIONS_AUTORISEES:
        raise ValueError("action non autorisée")
    if action == "restart_nginx":
        return "sudo systemctl restart nginx"
    if action == "reparer_dns":
        return " puis ".join(COMMANDES_DNS)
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
    if not mode_reel() or incident.get("action") not in ACTIONS_REELLES:
        resultat.update(statut="SIMULE", message=f"[SIMULATION] {commande}")
        return resultat
    try:
        if incident.get("action") == "reparer_dns":
            return _reparer_dns(resultat, commande)
        code, sortie, erreur = lancer_sur_vm(commande)
        if code != 0:
            resultat.update(statut="ECHEC", message=f"commande refusée (code {code}) : {erreur or sortie}")
            return resultat
        ok, detail = verifier_nginx()
    except Exception as e:
        resultat.update(statut="ECHEC", message=f"connexion VM impossible : {type(e).__name__}")
        return resultat
    resultat.update(statut="EXECUTE" if ok else "ECHEC", message=f"[REEL] {commande} : {detail}")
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