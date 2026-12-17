"""La Sentinelle : lit des logs, repère les échecs SSH (regroupés par IP) et l'arrêt de Nginx.

Pas d'IA ici, seulement du Python. Test :
    python modules/sentinelle.py chemin/vers/fichier.log
"""
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

FENETRE = timedelta(minutes=10)  # un incident SSH couvre au maximum 10 minutes
LIEN_OOM = timedelta(seconds=60)  # une ligne OOM est liée à l'arrêt si elle date de moins d'une minute
ANNEE = 2026                     # l'ancien format de log n'indique pas l'année

# Accepte les deux formats de date : "Dec 15 02:14:05" et "2026-12-15T02:14:05.123+00:00".
# Le début de ligne est imposé : un texte piégé placé ailleurs n'est pas pris en compte.
DEBUT = r"^(?P<date>\w{3}\s+\d+ [\d:]{8}|\d{4}-\d\d-\d\dT[\d:]{8})\S*\s+\S+\s+"

LIGNE_SSH = re.compile(
    r"^(?P<date>\w{3}\s+\d+ [\d:]{8}|\d{4}-\d\d-\d\dT[\d:]{8})\S*\s+\S+\s+"
    r"sshd(?:-session)?\[\d+\]: (?P<resultat>Failed|Accepted) (?:password|publickey) for "
    r"(?:invalid user )?(?P<compte>.*) from (?P<ip>\d{1,3}(?:\.\d{1,3}){3}) port \d+ ssh2"
)

# Nginx : arrêt, redémarrage, mort par manque de mémoire, contrôles du site en échec
NGINX_ARRET = re.compile(
    DEBUT + r"systemd\[\d+\]: (?:nginx\.service: (?:Main process exited|Failed with result|Deactivated successfully)"
            r"|Stopped .*(?:nginx|[Hh]igh performance web server))")
NGINX_DEMARRE = re.compile(DEBUT + r"systemd\[\d+\]: Started .*(?:nginx|[Hh]igh performance web server)")
NGINX_OOM = re.compile(DEBUT + r"kernel: Out of memory: Killed process \d+ \(nginx\)")
SURVEILLANCE = re.compile(DEBUT + r"monitor-agent\[\d+\]: CHECK http://\S+ FAILED")


def lire_date(texte):
    if "T" in texte:
        return datetime.fromisoformat(texte)
    return datetime.strptime(f"{ANNEE} {texte}", "%Y %b %d %H:%M:%S")


def _incidents_nginx(lignes, premier_numero):
    """Renvoie [incident] si Nginx est arrêté à la fin du log, sinon []."""
    listes = {"arret": [], "demarre": [], "oom": [], "controle": []}
    motifs = (("arret", NGINX_ARRET), ("demarre", NGINX_DEMARRE),
              ("oom", NGINX_OOM), ("controle", SURVEILLANCE))
    for ligne in lignes:
        texte = ligne.strip()
        for nom, motif in motifs:
            m = motif.match(texte)
            if m:
                listes[nom].append((lire_date(m["date"]), texte))
                break
    for nom in listes:
        listes[nom].sort()

    dernier_demarrage = listes["demarre"][-1][0] if listes["demarre"] else None
    arrets = [a for a in listes["arret"] if dernier_demarrage is None or a[0] > dernier_demarrage]
    if not arrets:  # jamais arrêté, ou déjà redémarré : rien à signaler
        return []

    debut = arrets[0][0]
    oom = [o for o in listes["oom"] if abs(debut - o[0]) <= LIEN_OOM]
    controles = [c for c in listes["controle"] if c[0] >= debut]
    fin = controles[-1][0] if controles else arrets[-1][0]
    preuves = sorted(oom + arrets + controles[:3])
    return [{"id": f"ALT-{premier_numero:03d}", "type": "nginx_arrete", "source_ip": "localhost",
             "nombre_evenements": len(controles), "debut": debut, "fin": fin,
             "comptes": [], "connexion_reussie_apres": False,
             "cause_memoire": bool(oom), "echecs_surveillance": len(controles),
             "preuves": [p[1] for p in preuves]}]


def analyser(lignes):
    """Renvoie la liste des incidents (SSH, puis Nginx) trouvés dans les lignes."""
    lignes = list(lignes)
    evenements = []
    for ligne in lignes:
        m = LIGNE_SSH.match(ligne.strip())
        if m:
            evenements.append((lire_date(m["date"]), m["ip"], m["resultat"], m["compte"], ligne.strip()))
    evenements.sort(key=lambda e: e[0])  # les logs peuvent être mélangés

    incidents, ouverts = [], {}
    for date, ip, resultat, compte, ligne in evenements:
        incident = ouverts.get(ip)
        if incident and date - incident["debut"] > FENETRE:
            incident = None
            del ouverts[ip]
        if resultat == "Accepted":
            if incident:  # connexion réussie après des échecs : à signaler
                incident["connexion_reussie_apres"] = True
                incident["preuves"].append(ligne)
            continue
        if not incident:
            incident = {"id": f"ALT-{len(incidents) + 1:03d}", "type": "ssh_bruteforce",
                        "source_ip": ip, "nombre_evenements": 0, "debut": date, "fin": date,
                        "comptes": set(), "connexion_reussie_apres": False, "preuves": []}
            incidents.append(incident)
            ouverts[ip] = incident
        incident["nombre_evenements"] += 1
        incident["fin"] = date
        incident["comptes"].add(compte)
        incident["preuves"].append(ligne)  # on garde les lignes originales

    incidents += _incidents_nginx(lignes, len(incidents) + 1)

    for incident in incidents:
        incident["debut"] = incident["debut"].isoformat()
        incident["fin"] = incident["fin"].isoformat()
        incident["comptes"] = sorted(incident["comptes"])
    return incidents


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage : python modules/sentinelle.py fichier.log")
    texte = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
    for i in analyser(texte.splitlines()):
        if i["type"] == "nginx_arrete":
            print(f"{i['id']}  Nginx arrêté      {i['debut'][11:]} -> {i['fin'][11:]}  "
                  f"contrôles en échec : {i['echecs_surveillance']}  "
                  f"cause mémoire : {'oui' if i['cause_memoire'] else 'non'}")
        else:
            print(f"{i['id']}  {i['source_ip']:<16} échecs : {i['nombre_evenements']:<4} "
                  f"{i['debut'][11:]} -> {i['fin'][11:]}  réussie après : "
                  f"{'oui' if i['connexion_reussie_apres'] else 'non'}")