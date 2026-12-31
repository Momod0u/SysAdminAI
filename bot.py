"""Bot Telegram : envoie les alertes P1 et P2. Répond aux questions avec l'agent.

Lancement :  python bot.py
"""
import json
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

import store

load_dotenv(Path(__file__).with_name(".env"))
TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
SENT_FILE = Path(__file__).with_name("sent.json")


def api(method, **data):
    response = requests.post(f"https://api.telegram.org/bot{TOKEN}/{method}",
                             json=data, timeout=40)
    data = response.json()
    if not data.get("ok"):
        # Explication fournie par Telegram (elle ne contient pas le token)
        raise RuntimeError(f"{method} : {data.get('error_code')} {data.get('description')}")
    return data["result"]


def send(text):
    api("sendMessage", chat_id=CHAT_ID, text=text[:4000])


def urgent_alerts():
    return [a for a in store.load() if a["priority"] in store.URGENT]


def describe(alert):
    icon = "🔴" if alert["priority"] == "P1" else "🟠"
    return (f"{icon} {alert['priority']} · {alert['title']}\n"
            f"Serveur : {alert['server']}\n{alert['description']}\n"
            f"Action : {alert['action']}")


def push_new_alerts():
    """Envoie chaque alerte urgente une seule fois."""
    sent = set(json.loads(SENT_FILE.read_text())) if SENT_FILE.exists() else set()
    for alert in urgent_alerts():
        key = f"{alert['id']}:{alert['priority']}"
        if key not in sent:
            send(describe(alert))
            sent.add(key)
            SENT_FILE.write_text(json.dumps(sorted(sent)))


def answer(text):
    words = text.lower()
    if words == "/start" or any(w in words for w in ("alerte", "critique", "urgent")):
        return "\n\n".join(map(describe, urgent_alerts())) or "✅ Aucune alerte urgente."
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from agent import repondre

        reponse, _ = repondre(text)
        return reponse or "Pas de réponse."
    except Exception as error:  # le bot continue même si l'agent plante
        return f"Assistant indisponible ({type(error).__name__}). Vérifiez le fichier .env."


def handle(update):
    message = update.get("message", {})
    sender = str(message.get("chat", {}).get("id", ""))
    text = message.get("text", "")
    if not text:
        return
    print("Message reçu du chat", sender)
    if sender == CHAT_ID:
        send(answer(text))
    else:
        # Aide à remplir le fichier .env ; on ne répond pas aux inconnus
        print(f"  Ignoré. Si c'est vous, mettez TELEGRAM_CHAT_ID={sender} dans .env")


def safely(action):
    """Exécute une action et affiche l'erreur sans arrêter le bot."""
    try:
        action()
    except RuntimeError as error:
        print("Erreur Telegram :", error)
        time.sleep(5)
    except (requests.RequestException, OSError, ValueError) as error:
        # On n'affiche pas le message complet : il contiendrait le token
        print("Erreur :", type(error).__name__)
        time.sleep(5)


def main():
    if not TOKEN:
        raise SystemExit("TELEGRAM_TOKEN est vide : vérifiez le fichier .env à côté de bot.py")
    try:
        name = api("getMe")["username"]
    except RuntimeError as error:
        raise SystemExit(f"Token refusé par Telegram ({error})")
    except requests.RequestException as error:
        raise SystemExit(f"Impossible de joindre Telegram ({type(error).__name__})")
    print(f"Bot @{name} démarré (Ctrl+C pour arrêter)")
    if not CHAT_ID:
        print("TELEGRAM_CHAT_ID est vide : écrivez au bot pour le découvrir.")
    offset = 0

    def read_messages():
        nonlocal offset
        for update in api("getUpdates", offset=offset, timeout=15):
            offset = update["update_id"] + 1
            handle(update)

    while True:
        safely(read_messages)  # répondre reste possible même si une alerte échoue
        if CHAT_ID:
            safely(push_new_alerts)


if __name__ == "__main__":
    main()