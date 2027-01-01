"""
Les OUTILS de l'agent (LECTURE SEULE : aucune réparation ici).
Pour ajouter un outil : la fonction, sa description dans DESCRIPTIONS, son nom dans FONCTIONS.
"""
from datetime import datetime, timezone
from pathlib import Path

import requests

from email_alerts import notify_p1
from incidents import lister_incidents


def heure_dakar():
    """Renvoie la date et l'heure actuelles à Dakar."""
    jours = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    t = datetime.now(timezone.utc)  # Dakar est à l'heure UTC toute l'année
    return f"{jours[t.weekday()]} {t:%d/%m/%Y}, {t:%H:%M}"


def wikipedia(sujet):
    """Cherche un résumé sur Wikipédia en français."""
    r = requests.get("https://fr.wikipedia.org/api/rest_v1/page/summary/" + sujet.replace(" ", "_"),
                     headers={"User-Agent": "hackathon-isi-agent/1.0"}, timeout=10)
    if r.status_code != 200:
        return f"Pas de page Wikipédia pour « {sujet} »."
    return r.json().get("extract", "Résumé vide.")


def chercher_dans_documents(mots):
    """Cherche des mots dans les fichiers .txt et .md du dossier documents/."""
    mots_cles = [m.lower() for m in mots.split() if len(m) > 2]
    trouves = []
    for f in Path(__file__).parent.joinpath("documents").glob("*.*"):
        if f.suffix not in (".txt", ".md"):
            continue
        for paragraphe in f.read_text(encoding="utf-8").split("\n\n"):
            score = sum(paragraphe.lower().count(m) for m in mots_cles)
            if score:
                trouves.append((score, f.name, paragraphe.strip()))
    trouves.sort(reverse=True)
    return "\n---\n".join(f"[{nom}] {texte}" for _, nom, texte in trouves[:3]) or "Rien trouvé dans les documents."


def envoyer_alerte_p1(alerte_json):
    """Outil agent : envoie une alerte P1 aux administrateurs."""
    import json

    alerte = json.loads(alerte_json)
    if not isinstance(alerte, dict):
        raise ValueError("alerte_json doit contenir un objet JSON.")
    if alerte.get("priority") != "P1":
        return "Aucun email envoyé : l'alerte n'est pas P1."
    envoyees = notify_p1([alerte])
    return "Email P1 envoyé." if envoyees else "Email P1 déjà envoyé."


# Ce que le modèle « voit » de chaque outil
DESCRIPTIONS = [
    {"type": "function", "function": {"name": "lister_incidents",
                                      "description": "Liste les incidents du serveur (attaques SSH, Nginx arrêté), leur gravité et l'action proposée.",
                                      "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "heure_dakar", "description": "Donne la date et l'heure actuelles à Dakar.",
                                      "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "wikipedia", "description": "Résumé Wikipédia (français) d'un sujet, d'une personne ou d'un lieu.",
                                      "parameters": {"type": "object", "properties": {"sujet": {"type": "string", "description": "Le sujet, ex. : Dakar"}},
                                                     "required": ["sujet"]}}},
    {"type": "function", "function": {"name": "chercher_dans_documents", "description": "Cherche dans les documents (règlement, FAQ, procédures).",
                                      "parameters": {"type": "object", "properties": {"mots": {"type": "string", "description": "Les mots à chercher"}},
                                                     "required": ["mots"]}}},
    {"type": "function", "function": {"name": "envoyer_alerte_p1",
                                      "description": "Envoie une alerte P1 par email aux trois administrateurs.",
                                      "parameters": {"type": "object",
                                                     "properties": {"alerte_json": {"type": "string",
                                                                                    "description": "Alerte P1 complète sous forme JSON."}},
                                                     "required": ["alerte_json"]}}},
]
FONCTIONS = {"lister_incidents": lister_incidents, "heure_dakar": heure_dakar,
             "wikipedia": wikipedia, "chercher_dans_documents": chercher_dans_documents,
             "envoyer_alerte_p1": envoyer_alerte_p1}
