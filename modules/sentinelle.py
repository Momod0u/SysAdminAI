"""La Sentinelle : lit des logs, repère les échecs SSH et les regroupe par adresse IP.

Pas d'IA ici, seulement du Python. Test :
    python modules/sentinelle.py chemin/vers/fichier.log
"""
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

FENETRE = timedelta(minutes=10)  # un incident couvre au maximum 10 minutes
ANNEE = 2026                     # l'ancien format de log n'indique pas l'année

# Accepte les deux formats de date : "Dec 15 02:14:05" et "2026-12-15T02:14:05.123+00:00".
# Le début de ligne est imposé : un texte piégé placé ailleurs n'est pas pris en compte.
LIGNE_SSH = re.compile(
    r"^(?P<date>\w{3}\s+\d+ [\d:]{8}|\d{4}-\d\d-\d\dT[\d:]{8})\S*\s+\S+\s+"
    r"sshd(?:-session)?\[\d+\]: (?P<resultat>Failed|Accepted) (?:password|publickey) for "
    r"(?:invalid user )?(?P<compte>.*) from (?P<ip>\d{1,3}(?:\.\d{1,3}){3}) port \d+ ssh2"
)


def lire_date(texte):
    if "T" in texte:
        return datetime.fromisoformat(texte)
    return datetime.strptime(f"{ANNEE} {texte}", "%Y %b %d %H:%M:%S")


def analyser(lignes):
    """Renvoie la liste des incidents SSH trouvés dans les lignes."""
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
        print(f"{i['id']}  {i['source_ip']:<16} échecs : {i['nombre_evenements']:<4} "
              f"{i['debut'][11:]} -> {i['fin'][11:]}  réussie après : "
              f"{'oui' if i['connexion_reussie_apres'] else 'non'}")
