"""L'Opérateur : propose UNE action autorisée pour un incident. N'exécute jamais rien.

Pas d'IA ici. L'action vient d'une liste blanche, les paramètres sont vérifiés.
Test : python modules/operateur.py tests/scenario2_force_brute_ssh_rdp.log
"""
import ipaddress
import os

ACTIONS_AUTORISEES = {"block_ip", "restart_nginx"}  # la seule liste blanche du projet

# Adresses qu'on ne bloque jamais : la machine elle-même et le réseau Tailscale (celui qui nous pilote)
RESEAUX_PROTEGES = [ipaddress.ip_network("127.0.0.0/8"), ipaddress.ip_network("100.64.0.0/10")]


def _reseaux_proteges():
    """Ajoute les adresses de .env : IPS_PROTEGEES=192.168.1.10,203.0.113.5"""
    extra = [x.strip() for x in os.getenv("IPS_PROTEGEES", "").split(",") if x.strip()]
    reseaux = list(RESEAUX_PROTEGES)
    for x in extra:
        try:
            reseaux.append(ipaddress.ip_network(x, strict=False))
        except ValueError:
            pass
    return reseaux


def _ip_bloquable(texte):
    """Renvoie (ip, None) si on peut bloquer, sinon (None, raison)."""
    try:
        ip = ipaddress.ip_address(texte)
    except ValueError:
        return None, "adresse IP invalide"
    if any(ip in r for r in _reseaux_proteges()):
        return None, "adresse protégée (locale ou réseau d'administration)"
    return str(ip), None


def _commande_affichee(action, parametres):
    """Texte affiché à l'administrateur. L'Exécuteur construira la vraie commande lui-même."""
    if action == "block_ip":
        return f"sudo ufw deny from {parametres['ip']}"
    if action == "restart_nginx":
        return "sudo systemctl restart nginx"
    return ""


def proposer_action(incident):
    """Renvoie une copie de l'incident avec action, parametres, commande_proposee, statut."""
    resultat = dict(incident)
    action, parametres, raison = None, {}, ""
    gravite = incident.get("gravite")

    if incident.get("type") == "ssh_bruteforce":
        if gravite in ("CRITIQUE", "MOYEN"):
            ip, raison = _ip_bloquable(incident.get("source_ip", ""))
            if ip:
                action, parametres = "block_ip", {"ip": ip}
        else:
            raison = "gravité faible : aucune action"
    elif incident.get("type") == "nginx_arrete":
        action = "restart_nginx"
    else:
        raison = "type d'incident inconnu"

    if action not in ACTIONS_AUTORISEES:  # sécurité : on ne propose rien d'autre
        action, parametres = None, {}

    resultat.update(
        action=action,
        parametres=parametres,
        commande_proposee=_commande_affichee(action, parametres),
        statut="EN_ATTENTE_VALIDATION" if action else "AUCUNE_ACTION",
        raison_aucune_action=raison if not action else "",
    )
    return resultat


if __name__ == "__main__":
    import sys
    from pathlib import Path

    from dotenv import load_dotenv
    from analyste import analyser_incident
    from sentinelle import analyser

    load_dotenv()
    if len(sys.argv) != 2:
        sys.exit("Usage : python modules/operateur.py fichier.log")
    lignes = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace").splitlines()
    for inc in analyser(lignes):
        r = proposer_action(analyser_incident(inc))
        print(f"{r['id']}  {r['source_ip']:<16} {r['gravite']:<9} action : {r['action']}  "
              f"statut : {r['statut']}  {r['commande_proposee'] or r['raison_aucune_action']}")