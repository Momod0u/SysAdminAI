"""Performances : latence et pertes vers Internet, CPU et RAM de la VM.

Ce module ne répare rien : ses alertes n'ont aucune commande, seulement un conseil.
Interface commune : diagnostiquer() renvoie [] si tout va bien, sinon des alertes
    {"type", "gravite", "cause", "preuve", "commandes", "verification"}   (format du plan)
    + "conseil" (champ ajouté : l'explication de la suite à donner).

Garde-fous :
  - ping lancé au plus une fois par minute (il dure plusieurs secondes) ;
  - CPU et RAM : alerte seulement après 2 mesures de suite au-dessus du seuil ;
  - 100 % de pertes = connexion coupée : c'est le travail de reseau_ip, pas d'une alerte de lenteur.
Test rapide sur la VM :
    python modules/reseau_perf.py
"""
import os
import re
import subprocess
import time

import psutil

CIBLE_PING = "8.8.8.8"
SEUIL_LATENCE_MS = 150
SEUIL_PERTES_PCT = 5
SEUIL_CPU_PCT = 85
SEUIL_RAM_PCT = 90
# Seuils critiques repris du guide de référence (latence WAN > 250 ms, pertes >= 10 %)
CRITIQUE_LATENCE_MS = 250
CRITIQUE_PERTES_PCT = 10
CYCLES_CONSECUTIFS = 2
INTERVALLE_PING = 60  # secondes entre deux séries de ping


def _sur(texte, limite=40):
    return re.sub(r"[^\w.-]", "", str(texte))[:limite]


def lire_ping(sortie):
    """Extrait {emis, recus, pertes_pct, latence_ms} de la sortie de ping. None si illisible."""
    m = re.search(r"(\d+) packets transmitted, (\d+) (?:packets )?received.*?(\d+(?:\.\d+)?)% packet loss", sortie)
    if not m:
        return None
    rtt = re.search(r"= [\d.]+/([\d.]+)/", sortie)
    return {"emis": int(m.group(1)), "recus": int(m.group(2)), "pertes_pct": float(m.group(3)),
            "latence_ms": float(rtt.group(1)) if rtt else None}


def mesurer_ping(cible=CIBLE_PING, nombre=10):
    """Lance ping et renvoie la mesure, ou None si elle est impossible (pas de route, pas de ping)."""
    try:
        r = subprocess.run(["ping", "-c", str(nombre), "-i", "0.3", "-W", "2", cible],
                           capture_output=True, text=True, errors="replace", timeout=40,
                           env={**os.environ, "LC_ALL": "C"})
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return lire_ping(r.stdout)


def mesurer_machine():
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory().percent
    gros = None
    try:
        procs = sorted(psutil.process_iter(["pid", "name", "memory_percent"]),
                       key=lambda p: p.info["memory_percent"] or 0, reverse=True)
        if procs:
            gros = f"{_sur(procs[0].info['name'])} (PID {procs[0].info['pid']})"
    except Exception:
        gros = None
    return {"cpu": cpu, "ram": ram, "processus_ram": gros}


def _alerte(type_, gravite, cause, preuve, conseil):
    return {"type": type_, "gravite": gravite, "cause": cause, "preuve": preuve,
            "commandes": [], "verification": None, "conseil": conseil}


class MoniteurPerf:
    def __init__(self, ping=mesurer_ping, machine=mesurer_machine, horloge=time.monotonic,
                 cycles_requis=CYCLES_CONSECUTIFS):
        self._ping, self._machine, self._horloge = ping, machine, horloge
        self._cycles_requis = cycles_requis
        self._mesure_ping, self._heure_ping = None, None
        self._compteurs = {"cpu": 0, "ram": 0}

    def diagnostiquer(self):
        return self._alertes_ping() + self._alertes_machine()

    def _alertes_ping(self):
        maintenant = self._horloge()
        if self._heure_ping is None or maintenant - self._heure_ping >= INTERVALLE_PING:
            try:
                self._mesure_ping = self._ping()
            except Exception:
                self._mesure_ping = None
            self._heure_ping = maintenant
        m = self._mesure_ping
        if not m or m["pertes_pct"] >= 100:
            return []
        alertes = []
        if m["pertes_pct"] >= SEUIL_PERTES_PCT:
            grave = "CRITIQUE" if m["pertes_pct"] >= CRITIQUE_PERTES_PCT else "MOYEN"
            alertes.append(_alerte(
                "pertes_paquets", grave, "Des paquets sont perdus vers Internet",
                f"{m['pertes_pct']:g} % de pertes vers {CIBLE_PING} (seuil {SEUIL_PERTES_PCT} %)",
                "Tester aussi la passerelle pour situer le problème (réseau local ou Internet), "
                "et vérifier qu'aucun transfert n'occupe la connexion."))
        if m["latence_ms"] is not None and m["latence_ms"] >= SEUIL_LATENCE_MS:
            grave = "CRITIQUE" if m["latence_ms"] >= CRITIQUE_LATENCE_MS else "MOYEN"
            alertes.append(_alerte(
                "latence_elevee", grave, "La latence vers Internet est élevée",
                f"Latence moyenne {m['latence_ms']:g} ms vers {CIBLE_PING} (seuil {SEUIL_LATENCE_MS} ms)",
                "Tester la latence vers la passerelle pour situer le tronçon lent, "
                "et chercher un transfert ou une limitation de débit en cours."))
        return alertes

    def _alertes_machine(self):
        try:
            m = self._machine()
        except Exception:
            return []
        alertes = []
        for nom, seuil in (("cpu", SEUIL_CPU_PCT), ("ram", SEUIL_RAM_PCT)):
            self._compteurs[nom] = self._compteurs[nom] + 1 if m[nom] >= seuil else 0
        if self._compteurs["cpu"] >= self._cycles_requis:
            alertes.append(_alerte(
                "cpu_eleve", "MOYEN", "Le processeur est très sollicité",
                f"CPU à {m['cpu']:g} % (seuil {SEUIL_CPU_PCT} %)",
                "Repérer le processus coupable avec top, puis décider s'il doit être arrêté."))
        if self._compteurs["ram"] >= self._cycles_requis:
            gros = f", processus principal : {m['processus_ram']}" if m.get("processus_ram") else ""
            alertes.append(_alerte(
                "ram_elevee", "MOYEN", "La mémoire est presque pleine",
                f"RAM à {m['ram']:g} % (seuil {SEUIL_RAM_PCT} %){gros}",
                "Vérifier avec free -h ; sans libération de mémoire, le système peut arrêter des services."))
        return alertes


_defaut = MoniteurPerf()


def diagnostiquer():
    """Interface commune du plan : appelée par surveillance.py à chaque cycle."""
    return _defaut.diagnostiquer()


if __name__ == "__main__":
    ping, machine = mesurer_ping(), mesurer_machine()
    print("ping :", ping or "mesure impossible (pas de route ou ping absent)")
    print("machine :", machine)
    alertes = MoniteurPerf(ping=lambda: ping, machine=lambda: machine, cycles_requis=1).diagnostiquer()
    print("alertes :", alertes or "aucune")
    for a in alertes:
        print(f"  {a['gravite']} | {a['type']} | {a['preuve']}\n    conseil : {a['conseil']}")
