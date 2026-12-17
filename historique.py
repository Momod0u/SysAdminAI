"""L'historique : garde la trace de chaque décision dans une base SQLite.

Voir l'historique :
    python historique.py
"""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).parent / "historique.db"


def _connexion():
    con = sqlite3.connect(BASE)
    con.execute("CREATE TABLE IF NOT EXISTS decisions ("
                "date TEXT, incident TEXT, type TEXT, source_ip TEXT, "
                "gravite TEXT, action TEXT, statut TEXT, message TEXT)")
    return con


def enregistrer(incident):
    """Ajoute une ligne à l'historique."""
    valeurs = (datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M:%S"),
               incident.get("id"), incident.get("type"), incident.get("source_ip"),
               incident.get("gravite"), incident.get("action"),
               incident.get("statut"), incident.get("message"))
    with closing(_connexion()) as con, con:
        con.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?)", valeurs)


def lire():
    with closing(_connexion()) as con:
        return con.execute("SELECT * FROM decisions ORDER BY rowid").fetchall()


if __name__ == "__main__":
    lignes = lire()
    if not lignes:
        print("Historique vide.")
    for date, ident, _, ip, gravite, action, statut, _ in lignes:
        print(f"{date}  {ident}  {ip}  {gravite}  {action}  -> {statut}")
