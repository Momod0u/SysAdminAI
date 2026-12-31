import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pont  # noqa: E402


def il_y_a(minutes):
    """Heure UTC sans fuseau, comme l'écrit surveillance.py."""
    t = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=minutes)
    return t.isoformat(timespec="seconds")


def alerte(type_="latence_elevee", minutes=1, gravite="MOYEN", id_=None):
    return {"id": id_ or f"NET-{type_}", "type": type_, "gravite": gravite, "source_ip": "localhost",
            "hypothese": "La latence vers Internet est élevée", "faits": ["Latence moyenne 312 ms"],
            "recommandation": "Tester la passerelle", "commande_proposee": None,
            "detecte_le": il_y_a(minutes)}


def charger(monkeypatch, tmp_path, lignes, vm=False, commandes=None):
    monkeypatch.setattr(pont, "analyser", lambda _l: [])
    fichier = tmp_path / "alertes.jsonl"
    fichier.write_text("\n".join(l if isinstance(l, str) else json.dumps(l) for l in lignes), encoding="utf-8")
    if vm:
        def faux_ssh(cmd):
            if commandes is not None:
                commandes.append(cmd)
            return (0, fichier.read_text(encoding="utf-8"), "") if "alertes.jsonl" in cmd else (0, "", "")
        monkeypatch.setattr(pont, "lancer_sur_vm", faux_ssh)
        return pont.charger_incidents("VM")
    log = tmp_path / "vide.log"
    log.write_text("", encoding="utf-8")
    monkeypatch.setenv("FICHIER_ALERTES", str(fichier))
    return pont.charger_incidents(str(log))


def test_alerte_reseau_recente_affichee(monkeypatch, tmp_path):
    (a,) = charger(monkeypatch, tmp_path, [alerte()])
    assert a["title"] == "Latence réseau élevée" and a["priority"] == "P3"
    assert a["server"] == "srv-sysadmin" and a["command"] == ""   # pas de bouton Exécuter actif
    assert "312 ms" in a["description"] and a["action"] == "Tester la passerelle"


def test_alerte_ancienne_ignoree(monkeypatch, tmp_path):
    assert charger(monkeypatch, tmp_path, [alerte(minutes=20)]) == []


def test_types_non_reseau_ignores(monkeypatch, tmp_path):
    lignes = [alerte("nginx_arrete"), alerte("ssh_bruteforce"), alerte("cpu_eleve")]
    assert [a["incident"]["type"] for a in charger(monkeypatch, tmp_path, lignes)] == ["cpu_eleve"]


def test_une_seule_alerte_par_type(monkeypatch, tmp_path):
    lignes = [alerte(id_="NET-ancienne", minutes=5), alerte(id_="NET-recente", minutes=1)]
    (a,) = charger(monkeypatch, tmp_path, lignes)
    assert a["id"] == "NET-recente"


def test_lignes_illisibles_et_fichier_absent(monkeypatch, tmp_path):
    assert len(charger(monkeypatch, tmp_path, ["pas du json", "[1, 2]", alerte()])) == 1
    monkeypatch.setenv("FICHIER_ALERTES", str(tmp_path / "absent.jsonl"))
    assert pont._lire_alertes_reseau(False) == []


def test_mode_vm_commande_fixe_en_lecture_seule(monkeypatch, tmp_path):
    commandes = []
    (a,) = charger(monkeypatch, tmp_path, [alerte("pertes_paquets")], vm=True, commandes=commandes)
    assert a["title"] == "Pertes de paquets vers Internet"
    assert "tail -n 50 /var/lib/sysadmin-ai/alertes.jsonl" in commandes


def test_vm_injoignable_pour_les_alertes_ne_plante_pas(monkeypatch, tmp_path):
    monkeypatch.setattr(pont, "analyser", lambda _l: [])

    def ssh(cmd):
        if "alertes.jsonl" in cmd:
            raise ConnectionError("VM éteinte")
        return 0, "", ""
    monkeypatch.setattr(pont, "lancer_sur_vm", ssh)
    assert pont.charger_incidents("VM") == []
