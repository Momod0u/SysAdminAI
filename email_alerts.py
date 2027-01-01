"""Envoi automatique des alertes P1 via Gmail API OAuth2."""
import base64
import json
import os
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

RACINE = Path(__file__).resolve().parent
load_dotenv(RACINE / ".env")

DESTINATAIRES_DEFAUT = (
    "ababacarfall379@gmail.com,"
    "fatoufallsarr007@gmail.com,"
    "df412807@gmail.com"
)
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]
ETAT_ENVOI = RACINE / ".email_alerts_sent.json"


def _cle_alerte(alerte):
    incident = alerte.get("incident") or {}
    return "|".join((str(alerte.get("id", "")),
                     str(alerte.get("title", "")),
                     str(incident.get("fin", ""))))


def _charger_envoyees():
    try:
        return set(json.loads(ETAT_ENVOI.read_text(encoding="utf-8")))
    except FileNotFoundError:
        return set()
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Fichier de déduplication email invalide : {error}") from error


def _sauvegarder_envoyees(envoyees):
    temporaire = ETAT_ENVOI.with_suffix(".tmp")
    temporaire.write_text(json.dumps(sorted(envoyees), ensure_ascii=False),
                          encoding="utf-8")
    temporaire.replace(ETAT_ENVOI)


def _gmail_service():
    credentials_path = Path(os.getenv("GOOGLE_OAUTH_CREDENTIALS", RACINE / "credentials.json"))
    token_path = Path(os.getenv("GOOGLE_OAUTH_TOKEN", RACINE / "gmail_token.json"))
    if not credentials_path.is_absolute():
        credentials_path = RACINE / credentials_path
    if not token_path.is_absolute():
        token_path = RACINE / token_path

    credentials = None
    if token_path.is_file():
        credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if credentials and credentials.valid:
        return build("gmail", "v1", credentials=credentials)
    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        token_path.write_text(credentials.to_json(), encoding="utf-8")
        return build("gmail", "v1", credentials=credentials)
    if not credentials_path.is_file():
        raise RuntimeError(
            "Fichier OAuth Google introuvable. Configure GOOGLE_OAUTH_CREDENTIALS "
            "avec le JSON OAuth Google."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), SCOPES)
    credentials = flow.run_local_server(port=0)
    token_path.write_text(credentials.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=credentials)


def notify_p1(alertes):
    """Envoie une fois chaque alerte P1 via Gmail API OAuth2."""
    destinataires = [
        adresse.strip()
        for adresse in os.getenv("ALERT_RECIPIENTS", DESTINATAIRES_DEFAUT).split(",")
        if adresse.strip()
    ]
    if not destinataires:
        raise RuntimeError("ALERT_RECIPIENTS ne contient aucune adresse.")

    front_url = os.getenv("FRONT_URL", "http://localhost:8501/")
    envoyees = _charger_envoyees()
    erreurs = []
    envoyees_maintenant = []

    service = _gmail_service()
    expediteur = service.users().getProfile(userId="me").execute()["emailAddress"]
    for alerte in alertes:
        if alerte.get("priority") != "P1":
            continue
        cle = _cle_alerte(alerte)
        if cle in envoyees:
            continue

        message = EmailMessage()
        message["From"] = expediteur
        message["To"] = ", ".join(destinataires)
        message["Subject"] = f"[P1] SysAdmin AI - {alerte.get('title', 'Alerte critique')}"
        message.set_content(
            "Une alerte P1 critique a été détectée.\n\n"
            f"Titre : {alerte.get('title', 'Alerte critique')}\n"
            f"Serveur : {alerte.get('server', '—')}\n"
            f"Description : {alerte.get('description', '—')}\n"
            f"Détails : {alerte.get('details', '—')}\n"
            f"Action recommandée : {alerte.get('action', '—')}\n\n"
            f"Ouvrir le front SysAdmin AI : {front_url}\n"
        )
        try:
            raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
            service.users().messages().send(
                userId="me", body={"raw": raw}
            ).execute()
        except Exception as error:
            erreurs.append(f"{alerte.get('id', '?')} : {type(error).__name__}")
            continue
        envoyees.add(cle)
        envoyees_maintenant.append(cle)

    if envoyees_maintenant:
        _sauvegarder_envoyees(envoyees)
    if erreurs:
        raise RuntimeError("Échec d'envoi email pour " + ", ".join(erreurs))
    return envoyees_maintenant
