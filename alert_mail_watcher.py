"""Surveillance automatique : appelle l'agent pour chaque nouvelle alerte P1."""
import json
import time
from datetime import datetime, timezone

import agent
import outils
import pont

INTERVALLE_SECONDES = 30


def alerte_json(alerte):
    return json.dumps(alerte, ensure_ascii=False)


def surveiller():
    print("Surveillance P1 démarrée.", flush=True)
    deja_vues = set()
    while True:
        try:
            alertes = pont.charger_incidents()
            for alerte in alertes:
                if alerte.get("priority") != "P1":
                    continue
                incident = alerte.get("incident") or {}
                cle = "|".join((str(alerte.get("id", "")),
                                str(alerte.get("title", "")),
                                str(incident.get("fin", ""))))
                if cle in deja_vues:
                    continue
                deja_vues.add(cle)
                prompt = (
                    "Une nouvelle alerte P1 est disponible. Appelle obligatoirement "
                    "envoyer_alerte_p1 avec la totalité de cette alerte JSON : "
                    + alerte_json(alerte)
                )
                _, outils_utilises = agent.repondre(prompt)
                if "envoyer_alerte_p1" not in outils_utilises:
                    print(
                        f"[{datetime.now(timezone.utc).isoformat()}] "
                        f"L'agent n'a pas appelé l'outil email pour {alerte.get('id')}; "
                        "appel direct de secours.",
                        flush=True,
                    )
                    outils.envoyer_alerte_p1(alerte_json(alerte))
        except Exception as error:
            print(
                f"[{datetime.now(timezone.utc).isoformat()}] "
                f"Erreur surveillance P1 : {type(error).__name__} - {error}",
                flush=True,
            )
        time.sleep(INTERVALLE_SECONDES)


if __name__ == "__main__":
    surveiller()
