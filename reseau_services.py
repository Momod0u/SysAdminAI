"""Diagnostic des services, des ports et du pare-feu."""
import re
import socket
import subprocess

SERVICES = {"nginx": 80, "ssh": 22}


def lancer(*commande):
    """Renvoie (code, sortie). Code 1 si la commande ne peut pas tourner."""
    try:
        r = subprocess.run(commande, capture_output=True, text=True,
                           timeout=10, env={"LC_ALL": "C", "PATH": "/usr/sbin:/usr/bin:/sbin:/bin"})
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def alerte(type_, cause, preuve, commandes, verification, gravite="CRITIQUE"):
    return {"type": type_, "gravite": gravite, "cause": cause, "preuve": preuve,
            "commandes": commandes, "verification": verification}


def service_actif(nom):
    unites = [nom]
    if nom == "ssh":  # Ubuntu 24.04 peut démarrer SSH via ssh.socket
        unites.append("ssh.socket")
    return any(lancer("systemctl", "is-active", u)[0] == 0 for u in unites)


def port_repond(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=3):
            return True
    except OSError:
        return False


def port_80_autorise(statut):
    regle = r"^(80/tcp|80|Nginx HTTP|Nginx Full)\s+ALLOW(\s+IN)?\s+Anywhere"
    return re.search(regle, statut, re.MULTILINE) is not None


def diagnostiquer():
    alertes = []
    for nom, port in SERVICES.items():
        if not service_actif(nom):
            alertes.append(alerte(
                "service_arrete", f"Le service {nom} est arrêté",
                f"systemctl is-active {nom} ne répond pas active",
                [f"sudo systemctl restart {nom}"], f"systemctl is-active {nom}"))
        elif not port_repond(port):
            alertes.append(alerte(
                "port_muet", f"{nom} est actif mais le port {port} ne répond pas",
                f"Connexion à 127.0.0.1:{port} impossible",
                [f"sudo systemctl restart {nom}"], f"ss -tln sport = :{port}"))

    code, statut = lancer("sudo", "-n", "/usr/sbin/ufw", "status")
    if code != 0:
        alertes.append(alerte(
            "pare_feu_illisible", "Impossible de lire le pare-feu", statut,
            [], "sudo -n /usr/sbin/ufw status", "ATTENTION"))
    elif "Status: active" in statut and not port_80_autorise(statut):
        alertes.append(alerte(
            "port_bloque", "Le pare-feu n'autorise pas le port 80",
            "Aucune règle ALLOW pour 80/tcp dans ufw status",
            ["sudo ufw allow 80/tcp"], "sudo ufw status"))
    return alertes


if __name__ == "__main__":
    print(diagnostiquer() or "OK")
