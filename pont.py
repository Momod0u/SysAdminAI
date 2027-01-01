"""Le pont : relie l'interface de Bamba à nos modules et à l'exécuteur.

charger_incidents() : lit le log (fichier ou VM), renvoie des alertes au format de l'interface.
decider(alerte, decision) : appelle l'exécuteur, enregistre dans l'historique.
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "modules"))

from dotenv import load_dotenv

load_dotenv(RACINE / ".env")

from analyste import analyser_incident
from executeur import executer, lancer_sur_vm
from historique import enregistrer
from operateur import proposer_action
from sentinelle import analyser

PRIORITES = {"CRITIQUE": "P1", "MOYEN": "P3", "FAIBLE": "P5"}
FICHIER_DEFAUT = "tests/scenario3_nginx_arrete.log"

# Commandes fixes, en lecture seule. Heures en UTC.
JOURNAL = "journalctl --no-pager --utc -o short-iso "
COMMANDES_JOURNAL = [
    JOURNAL + "-t sshd -t sshd-session --since -15min",
    JOURNAL + "-u nginx -b -n 200",
]

# Alertes réseau écrites par surveillance.py (lecture seule, commande fixe, 50 dernières lignes).
FICHIER_ALERTES_VM = "/var/lib/sysadmin-ai/alertes.jsonl"
COMMANDE_ALERTES = f"tail -n 50 {FICHIER_ALERTES_VM}"
FRAICHEUR_MINUTES = 15  # une alerte plus ancienne n'est plus affichée comme active
TITRES_RESEAU = {
    "latence_elevee": "Latence réseau élevée",
    "pertes_paquets": "Pertes de paquets vers Internet",
    "cpu_eleve": "Processeur très sollicité",
    "ram_elevee": "Mémoire presque pleine",
    "dns_en_panne": "Résolution DNS en panne",
}

# nombre de lignes lues au dernier chargement, affiché dans l'interface
nb_lignes = 0


def _source():
    return (os.getenv("FICHIER_LOGS") or FICHIER_DEFAUT).strip()


def _lire_vm():
    lignes = []
    for commande in COMMANDES_JOURNAL:
        code, sortie, erreur = lancer_sur_vm(commande)
        # sans les droits, journalctl répond quand même mais ne montre presque rien
        if code != 0 or "not seeing messages" in erreur:
            raise RuntimeError(f"Lecture des journaux de la VM impossible : {erreur}")
        # les lignes "-- No entries --" et "-- Boot ... --" ne sont pas des logs
        lignes += [l for l in sortie.splitlines() if not l.startswith("-- ")]
    return lignes


def _minutes_depuis(fin, en_utc):
    maintenant = datetime.now(timezone.utc).replace(tzinfo=None) if en_utc else datetime.now()
    try:
        return max(1, int((maintenant - datetime.fromisoformat(fin)).total_seconds() // 60))
    except (TypeError, ValueError):
        return 1


def _vers_alerte(incident, en_utc=False):
    """Convertit un incident (nos modules) en alerte (format de l'interface)."""
    if incident["type"] in TITRES_RESEAU:
        titre = TITRES_RESEAU[incident["type"]]
    elif incident["type"] == "nginx_arrete":
        titre = "Service Web Nginx arrêté"
    else:
        titre = f"Attaque brute-force SSH depuis {incident['source_ip']}"
    return {
        "id": incident["id"],
        "title": titre,
        "priority": PRIORITES.get(incident["gravite"], "P5"),
        "server": "srv-sysadmin" if incident["type"] in ("nginx_arrete", *TITRES_RESEAU) else incident["source_ip"],
        "minutes": _minutes_depuis(incident.get("fin"), en_utc),
        "description": " ; ".join(incident.get("faits", [])),
        "details": incident.get("hypothese", ""),
        "action": incident.get("recommandation", ""),
        "command": incident.get("commande_proposee", "") if incident["statut"] == "EN_ATTENTE_VALIDATION" else "",
        "incident": incident,
    }


def _incident_reseau(a):
    """Alerte réseau lue dans alertes.jsonl -> incident (sans action : conseils seulement)."""
    return {"id": a.get("id") or f"NET-{a['type']}", "type": a["type"],
            "gravite": a.get("gravite", "MOYEN"), "source_ip": "localhost",
            "faits": a.get("faits") or [], "hypothese": a.get("hypothese", ""),
            "recommandation": a.get("recommandation", ""), "commande_proposee": "",
            "action": None, "parametres": {}, "statut": "AUCUNE_ACTION", "fin": a.get("detecte_le")}


def _lire_alertes_reseau(depuis_vm):
    """Alertes réseau récentes (la plus récente de chaque type). Ne plante jamais : [] au moindre souci."""
    try:
        if depuis_vm:
            code, sortie, _ = lancer_sur_vm(COMMANDE_ALERTES)
            if code != 0:
                return []
            lignes = sortie.splitlines()
        else:
            chemin = Path(os.getenv("FICHIER_ALERTES", ""))  # facultatif : test sans la VM
            if not chemin.is_file():
                return []
            lignes = chemin.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []
    recentes = {}
    for ligne in lignes:
        try:
            a = json.loads(ligne)
        except ValueError:
            continue
        if not isinstance(a, dict) or a.get("type") not in TITRES_RESEAU:
            continue
        if _minutes_depuis(a.get("detecte_le"), True) > FRAICHEUR_MINUTES:
            continue
        recentes[a["type"]] = a
    return [proposer_action(_incident_reseau(a)) for a in recentes.values()]  # l'Opérateur décide s'il y a une action


def charger_incidents(fichier=None):
    """Lit la VM si FICHIER_LOGS=VM, sinon un fichier, et renvoie les alertes."""
    global nb_lignes
    source = str(fichier or _source())
    depuis_vm = source.upper() == "VM"
    if depuis_vm:
        lignes = _lire_vm()
    else:
        chemin = Path(source)
        if not chemin.is_absolute():
            chemin = RACINE / chemin
        lignes = chemin.read_text(encoding="utf-8", errors="replace").splitlines()
    nb_lignes = len(lignes)
    alertes = [_vers_alerte(proposer_action(analyser_incident(i)), depuis_vm) for i in analyser(lignes)]
    alertes += [_vers_alerte(i, True) for i in _lire_alertes_reseau(depuis_vm)]
    return alertes


def decider(alerte, decision):
    """decision : "valider" ou "refuser". Renvoie (statut, message)."""
    resultat = executer(alerte["incident"], decision)
    enregistrer(resultat)
    return resultat["statut"], resultat.get("message", "")


def mode_reel():
    """Vrai si .env contient MODE_EXECUTION=REEL (pour l'affichage)."""
    return os.getenv("MODE_EXECUTION", "SIMULATION").strip().upper() == "REEL"
