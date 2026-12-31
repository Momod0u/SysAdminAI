"""Alertes partagées entre l'application web et le bot Telegram (alerts.json)."""
import json
import os
from pathlib import Path

FILE = Path(__file__).with_name("alerts.json")
URGENT = ("P1", "P2")


def load():
    return json.loads(FILE.read_text(encoding="utf-8"))


def save(alerts):
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(alerts, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, FILE)
