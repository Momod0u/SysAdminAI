import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from modules import reseau_perf as rp  # noqa: E402

PING_OK = """PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.
64 bytes from 8.8.8.8: icmp_seq=1 ttl=117 time=14.2 ms

--- 8.8.8.8 ping statistics ---
10 packets transmitted, 10 received, 0% packet loss, time 2704ms
rtt min/avg/max/mdev = 13.1/15.2/19.8/2.1 ms
"""
PING_PERTES = """--- 8.8.8.8 ping statistics ---
10 packets transmitted, 7 received, 30% packet loss, time 3010ms
rtt min/avg/max/mdev = 20.0/312.5/400.1/30.0 ms
"""
PING_COUPE = """--- 8.8.8.8 ping statistics ---
10 packets transmitted, 0 received, 100% packet loss, time 9200ms
"""
MACHINE_OK = {"cpu": 10.0, "ram": 40.0, "processus_ram": None}


def moniteur(ping=None, machine=None, cycles=2, horloge=None):
    return rp.MoniteurPerf(ping=lambda: ping, machine=lambda: machine or MACHINE_OK,
                           horloge=horloge or (lambda: 0), cycles_requis=cycles)


def mesure(pertes=0.0, latence=20.0):
    return {"emis": 10, "recus": 10, "pertes_pct": pertes, "latence_ms": latence}


def test_lecture_de_ping():
    assert rp.lire_ping(PING_OK) == {"emis": 10, "recus": 10, "pertes_pct": 0.0, "latence_ms": 15.2}
    assert rp.lire_ping(PING_PERTES)["pertes_pct"] == 30.0
    assert rp.lire_ping(PING_COUPE)["latence_ms"] is None
    assert rp.lire_ping("connect: Network is unreachable") is None


def test_mesurer_ping_sans_commande_ou_sans_route(monkeypatch):
    def absent(*_a, **_k):
        raise FileNotFoundError
    monkeypatch.setattr(rp.subprocess, "run", absent)
    assert rp.mesurer_ping() is None

    def timeout(*_a, **_k):
        raise subprocess.TimeoutExpired("ping", 40)
    monkeypatch.setattr(rp.subprocess, "run", timeout)
    assert rp.mesurer_ping() is None


def test_reseau_sain_aucune_alerte():
    assert moniteur(ping=mesure()).diagnostiquer() == []


def test_latence_elevee_format_du_plan():
    (a,) = moniteur(ping=mesure(latence=312.5)).diagnostiquer()
    assert a["type"] == "latence_elevee" and a["gravite"] == "CRITIQUE"
    assert "312.5 ms" in a["preuve"] and a["commandes"] == []
    for cle in ("type", "gravite", "cause", "preuve", "commandes", "verification", "conseil"):
        assert cle in a


def test_latence_moyenne_sous_le_seuil_critique():
    (a,) = moniteur(ping=mesure(latence=180)).diagnostiquer()
    assert a["gravite"] == "MOYEN"
    assert moniteur(ping=mesure(latence=149)).diagnostiquer() == []


def test_pertes_gravite():
    (a,) = moniteur(ping=mesure(pertes=5)).diagnostiquer()
    assert a["type"] == "pertes_paquets" and a["gravite"] == "MOYEN"
    (a,) = moniteur(ping=mesure(pertes=30)).diagnostiquer()
    assert a["gravite"] == "CRITIQUE"
    assert moniteur(ping=mesure(pertes=4)).diagnostiquer() == []


def test_connexion_coupee_n_est_pas_une_alerte_de_lenteur():
    assert moniteur(ping={"emis": 10, "recus": 0, "pertes_pct": 100.0, "latence_ms": None}).diagnostiquer() == []
    assert moniteur(ping=None).diagnostiquer() == []  # mesure impossible


def test_ping_limite_a_une_fois_par_minute():
    appels, temps = [], [0]

    def ping():
        appels.append(1)
        return mesure(latence=300)
    m = rp.MoniteurPerf(ping=ping, machine=lambda: MACHINE_OK, horloge=lambda: temps[0])
    for t in (0, 10, 20, 59):
        temps[0] = t
        assert m.diagnostiquer()  # l'alerte persiste grâce à la dernière mesure
    assert len(appels) == 1
    temps[0] = 61
    m.diagnostiquer()
    assert len(appels) == 2


def test_cpu_alerte_apres_deux_cycles_puis_se_reinitialise():
    etat = {"cpu": 95.0}
    m = rp.MoniteurPerf(ping=lambda: mesure(), machine=lambda: {**MACHINE_OK, "cpu": etat["cpu"]},
                        horloge=lambda: 0)
    assert m.diagnostiquer() == []                      # un seul pic : rien
    (a,) = m.diagnostiquer()                            # deuxième cycle de suite : alerte
    assert a["type"] == "cpu_eleve" and "95 %" in a["preuve"]
    etat["cpu"] = 20.0
    assert m.diagnostiquer() == []
    etat["cpu"] = 95.0
    assert m.diagnostiquer() == []                      # le compteur est reparti de zéro


def test_ram_indique_le_processus_principal():
    machine = {"cpu": 10.0, "ram": 93.0, "processus_ram": "python3 (PID 4242)"}
    m = moniteur(ping=mesure(), machine=machine, cycles=1)
    (a,) = m.diagnostiquer()
    assert a["type"] == "ram_elevee" and "python3 (PID 4242)" in a["preuve"]


def test_une_panne_de_mesure_ne_plante_pas():
    def casse():
        raise RuntimeError("psutil indisponible")

    def ping_casse():
        raise OSError
    m = rp.MoniteurPerf(ping=ping_casse, machine=casse, horloge=lambda: 0)
    assert m.diagnostiquer() == []
