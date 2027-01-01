import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from modules import explication_reseau as er  # noqa: E402


def panne_dns(groq=False, **l3):
    return {
        "layer3": {"gateway_reachable": True, "wan_ip_reachable": True, **l3},
        "dns": {"systemd_resolved_active": False, "resolution_ok": False,
                "direct_dns_ok": True, "failed_domain": "api.groq.com"},
        "diagnosis": {"root_cause": "RESOLVED_DOWN", "groq_available": groq},
    }


def test_texte_fixe_sans_internet():
    r = er.expliquer(panne_dns(groq=False))
    assert "systemd-resolved est arrêté" in r["faits"]
    assert "n'est pas indiquée" in r["texte"]          # la raison de l'arrêt n'est pas inventée
    assert "limité au DNS local" in r["texte"]
    assert r["reformulation"] is None and r["source"] == "regles"


def test_pas_de_phrase_reseau_ok_si_passerelle_injoignable():
    r = er.expliquer(panne_dns(gateway_reachable=False))
    assert "fonctionne" not in r["texte"]


def test_reformulation_acceptee_et_texte_fixe_conserve():
    r = er.expliquer(panne_dns(groq=True), reformuleur=lambda f, t: "Le service DNS est arrêté.")
    assert r["reformulation"] == "Le service DNS est arrêté." and r["source"] == "groq"
    assert "n'est pas indiquée" in r["texte"]


def test_reformulation_avec_cause_inventee_rejetee():
    for faux in ("Probablement une attaque DoS.", "Manque de mémoire probable.", "Lancez sudo reboot.", ""):
        r = er.expliquer(panne_dns(groq=True), reformuleur=lambda f, t, x=faux: x)
        assert r["reformulation"] is None, faux


def test_panne_du_modele_ne_plante_pas(monkeypatch):
    def panne(*_a):
        raise ConnectionError("pas de réseau")
    assert er.expliquer(panne_dns(groq=True), reformuleur=panne)["reformulation"] is None
    monkeypatch.delenv("GROQ_API_KEY", raising=False)  # pas de clé : même résultat
    assert er.expliquer(panne_dns(groq=True))["reformulation"] is None


def test_cause_inconnue():
    d = panne_dns()
    d["diagnosis"]["root_cause"] = "AUTRE"
    r = er.expliquer(d)
    assert "ne reconnaissent pas" in r["texte"]
