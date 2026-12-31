import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "modules"))
import executeur  # noqa: E402
import pont  # noqa: E402
from operateur import proposer_action  # noqa: E402

REVERT = "sudo -n resolvectl revert ens33"
RECONF = "sudo -n networkctl reconfigure ens33"
GETENT = "getent hosts ubuntu.com"


def incident_dns():
    return proposer_action({"id": "NET-dns", "type": "dns_en_panne", "gravite": "CRITIQUE",
                            "source_ip": "localhost"})


class FauxSSH:
    """Remplace lancer_sur_vm : enregistre les commandes, répond selon un scénario."""
    def __init__(self, reponses=None, panne_sur=None):
        self.commandes, self.reponses, self.panne_sur = [], reponses or {}, panne_sur

    def __call__(self, cmd):
        self.commandes.append(cmd)
        if cmd == self.panne_sur:
            raise ConnectionError("connexion coupée")
        return self.reponses.get(cmd, (0, "91.189.91.49 ubuntu.com" if cmd == GETENT else "", ""))


def en_reel(monkeypatch, ssh):
    monkeypatch.setattr(executeur, "mode_reel", lambda: True)
    monkeypatch.setattr(executeur, "lancer_sur_vm", ssh)
    monkeypatch.setattr(executeur.time, "sleep", lambda _s: None)


def test_operateur_propose_la_reparation_dns():
    i = incident_dns()
    assert i["action"] == "reparer_dns" and i["statut"] == "EN_ATTENTE_VALIDATION"
    assert REVERT in i["commande_proposee"] and RECONF in i["commande_proposee"]


def test_simulation_par_defaut_ne_touche_pas_la_vm(monkeypatch):
    monkeypatch.delenv("MODE_EXECUTION", raising=False)
    ssh = FauxSSH()
    monkeypatch.setattr(executeur, "lancer_sur_vm", ssh)
    r = executeur.executer(incident_dns(), "valider")
    assert r["statut"] == "SIMULE" and ssh.commandes == []


def test_refus_n_execute_rien(monkeypatch):
    ssh = FauxSSH()
    en_reel(monkeypatch, ssh)
    assert executeur.executer(incident_dns(), "refuser")["statut"] == "REFUSE" and ssh.commandes == []


def test_reel_repare_puis_verifie(monkeypatch):
    ssh = FauxSSH()
    en_reel(monkeypatch, ssh)
    r = executeur.executer(incident_dns(), "valider")
    assert r["statut"] == "EXECUTE" and "ubuntu.com se résout" in r["message"]
    assert ssh.commandes == [REVERT, RECONF, GETENT]       # ordre exact, rien d'autre


def test_reel_connexion_coupee_pendant_la_reconfiguration(monkeypatch):
    ssh = FauxSSH(panne_sur=RECONF)
    en_reel(monkeypatch, ssh)
    assert executeur.executer(incident_dns(), "valider")["statut"] == "EXECUTE"


def test_reel_echec_si_le_dns_ne_revient_pas(monkeypatch):
    ssh = FauxSSH(reponses={GETENT: (2, "", "")})
    en_reel(monkeypatch, ssh)
    r = executeur.executer(incident_dns(), "valider")
    assert r["statut"] == "ECHEC" and "toujours pas" in r["message"]
    assert ssh.commandes.count(GETENT) == 6                # il a bien réessayé


def test_reel_sudo_refuse_arrete_tout(monkeypatch):
    ssh = FauxSSH(reponses={REVERT: (1, "", "sudo: a password is required")})
    en_reel(monkeypatch, ssh)
    r = executeur.executer(incident_dns(), "valider")
    assert r["statut"] == "ECHEC" and "password" in r["message"]
    assert ssh.commandes == [REVERT]


def test_reel_vm_injoignable(monkeypatch):
    ssh = FauxSSH(panne_sur=REVERT)
    en_reel(monkeypatch, ssh)
    r = executeur.executer(incident_dns(), "valider")
    assert r["statut"] == "ECHEC" and "connexion VM impossible" in r["message"]


def test_block_ip_reste_simule_meme_en_reel(monkeypatch):
    ssh = FauxSSH()
    en_reel(monkeypatch, ssh)
    inc = proposer_action({"id": "A", "type": "ssh_bruteforce", "gravite": "CRITIQUE",
                           "source_ip": "192.168.1.45"})
    assert inc["action"] == "block_ip"
    assert executeur.executer(inc, "valider")["statut"] == "SIMULE" and ssh.commandes == []


def test_action_inconnue_refusee(monkeypatch):
    ssh = FauxSSH()
    en_reel(monkeypatch, ssh)
    faux = {**incident_dns(), "action": "supprimer_tout"}
    assert executeur.executer(faux, "valider")["statut"] == "ECHEC" and ssh.commandes == []


def test_alerte_dns_visible_dans_l_interface(monkeypatch, tmp_path):
    maintenant = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
    fichier = tmp_path / "alertes.jsonl"
    fichier.write_text(json.dumps({"id": "NET-dns_en_panne-1", "type": "dns_en_panne", "gravite": "CRITIQUE",
                                   "hypothese": "Les noms ne sont plus résolus",
                                   "faits": ["Internet répond par IP, pas par nom"],
                                   "recommandation": "Après réparation, vérification : getent hosts ubuntu.com",
                                   "detecte_le": maintenant}), encoding="utf-8")
    monkeypatch.setenv("FICHIER_ALERTES", str(fichier))
    monkeypatch.setattr(pont, "analyser", lambda _l: [])
    log = tmp_path / "vide.log"
    log.write_text("", encoding="utf-8")
    (a,) = pont.charger_incidents(str(log))
    assert a["title"] == "Résolution DNS en panne" and a["priority"] == "P1"
    assert REVERT in a["command"] and a["incident"]["action"] == "reparer_dns"
