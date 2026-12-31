"""SysAdmin AI : tableau de bord de supervision.

Lancement depuis la racine : streamlit run sysadmin_front/app.py
"""
import os
import sys
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from network_view import (INDICATORS, REPORT_PATH, STALE_AFTER_SECONDS, STATUS_LABELS,
                          format_value, show_network)
from report import MODULES, ReportError, load_report

PRIORITIES = {"P1": "Critique", "P3": "À vérifier", "P5": "Information"}

STYLE = """
<style>
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1250px; padding-top: 2.5rem; }
section[data-testid="stSidebar"] { border-right: 1px solid #2a2148; }
section[data-testid="stSidebar"] button { justify-content: flex-start; min-height: 3rem; }
section[data-testid="stSidebar"] button > div { justify-content: flex-start; }
section[data-testid="stSidebar"] button[kind="secondary"] { background: transparent; border-color: transparent; }
button[kind="primary"] { background: linear-gradient(90deg, #7c2df0, #4a10b8); border: 0; }
.top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .5rem;
       border-bottom: 1px solid #3b1d7a; padding-bottom: .8rem; }
.top b { font-size: 2rem; } .muted { color: #a9a3c2; font-size: .9rem; }
.hero { border: 1px solid #3b1d7a; border-left: 4px solid #8b3dff; border-radius: 12px; padding: 1.3rem 2rem;
        background: linear-gradient(115deg, #150b33 45%, #2a0f66 62%, #120a2b 66%, #2d1173 82%, #0f0a22 90%); }
.hero h2 { margin: 0; padding: 0; color: #fff; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 1rem; }
.card { background: #0f0b1f; border: 1px solid #2a2148; border-left: 5px solid var(--c); border-radius: 12px; padding: 1rem 1.3rem; }
.card strong { display: block; font-size: 1.9rem; color: var(--c); }
.row { display: grid; grid-template-columns: 1.6rem 1fr 1fr; gap: .6rem; padding: .5rem 0; border-bottom: 1px solid #1f1838; }
.info { display: flex; justify-content: space-between; gap: 1rem; font-size: .9rem; padding: .15rem 0; }
.st-key-detail, .st-key-actions, .st-key-infos { background: #0c0919; }
[class*="st-key-status_"], [class*="st-key-alert_"] { background: #0f0b1f; border-left: 4px solid #8b3dff; }
[class*="st-key-status_OK"] { border-left-color: #2fe06a; }
[class*="st-key-status_DEGRADED"], [class*="st-key-alert_P3"] { border-left-color: #ffb020; }
[class*="st-key-status_CRITICAL"], [class*="st-key-alert_P1"] { border-left-color: #ff3d6e; }
</style>
"""


def load_backend():
    try:
        import pont
        import historique
    except ImportError as error:
        st.error(f"Module de sécurité indisponible : {error.name} n'est pas installé.")
        return None, None
    # L'assistant doit lire le même journal que le tableau de bord.
    os.environ.setdefault("FICHIER_LOGS", pont.FICHIER_DEFAUT)
    return pont, historique


@st.cache_resource
def decisions() -> dict:
    """Partagé entre les sessions pour ne pas exécuter deux fois la même action."""
    return {}


def decision_key(alert) -> str:
    return f"{alert['id']}|{alert['title']}|{alert['incident'].get('fin')}"


def decide(alert, choice: str) -> None:
    st.session_state.pending = None
    key = decision_key(alert)
    if key in decisions():
        return
    decisions()[key] = ("EN_COURS", "Action en cours.")
    try:
        decisions()[key] = pont.decider(alert, choice)
    except Exception as error:
        decisions()[key] = ("ECHEC", f"Erreur interne : {type(error).__name__}")


def request_confirmation(alert_key) -> None:
    st.session_state.pending = alert_key


def show_actions(alert) -> None:
    key = decision_key(alert)
    if key in decisions():
        status, message = decisions()[key]
        show = st.error if status == "ECHEC" else st.success
        show(f"{status} : {message}")
    elif not alert["command"]:
        st.caption("Aucune action automatisée pour cette alerte.")
    elif st.session_state.get("pending") == key:
        real = pont.mode_reel() and alert["incident"].get("action") in ("restart_nginx", "reparer_dns")
        st.warning("La commande sera exécutée sur le serveur." if real
                   else "Simulation : aucune commande ne sera exécutée.")
        confirm, cancel = st.columns(2)
        confirm.button("Confirmer", key=f"yes_{key}", type="primary", on_click=decide,
                       args=(alert, "valider"), width="stretch")
        cancel.button("Annuler", key=f"no_{key}", on_click=request_confirmation,
                      args=(None,), width="stretch")
    else:
        run, refuse = st.columns(2)
        run.button("Exécuter", key=f"run_{key}", type="primary", on_click=request_confirmation,
                   args=(key,), width="stretch")
        refuse.button("Refuser", key=f"refuse_{key}", on_click=decide,
                      args=(alert, "refuser"), width="stretch")


def show_alert(alert) -> None:
    with st.container(border=True, key=f"alert_{alert['priority']}_{alert['id']}"):
        st.markdown(f"**{alert['title']}**")
        st.caption(f"{PRIORITIES[alert['priority']]}, {alert['server']}, il y a {alert['minutes']} min")
        st.text(alert["description"])
        with st.expander("Détails et recommandation"):
            st.text(alert["details"])
            st.text(alert["action"])
            if alert["command"]:
                st.code(alert["command"], language="bash")
        show_actions(alert)


def show_security() -> None:
    if st.button("Relire les journaux") or "alerts" not in st.session_state:
        try:
            with st.spinner("Analyse des journaux"):
                st.session_state.alerts = pont.charger_incidents()
        except Exception as error:
            st.error(f"Impossible de lire les incidents : {type(error).__name__}")
            return
    alerts = st.session_state.alerts

    total, critical = st.columns(2)
    total.metric("Alertes", len(alerts), border=True)
    critical.metric("Critiques", sum(a["priority"] == "P1" for a in alerts), border=True)

    chosen = st.segmented_control("Priorité", list(PRIORITIES), format_func=PRIORITIES.get)
    visible = sorted((a for a in alerts if chosen in (None, a["priority"])),
                     key=lambda a: (a["priority"], a["minutes"]))
    if not visible:
        st.info("Aucune alerte à afficher.")
    for alert in visible:
        show_alert(alert)

    with st.expander("Historique des décisions"):
        rows = historique.lire()
        if rows:
            columns = ("Date (UTC)", "Incident", "Type", "Source", "Gravité", "Action", "Statut", "Message")
            st.dataframe([dict(zip(columns, row)) for row in reversed(rows)], hide_index=True)
        else:
            st.caption("Aucune décision enregistrée.")


def show_assistant() -> None:
    messages = st.session_state.setdefault("messages", [])
    history = st.container(height=380)
    question = st.chat_input("Question sur les incidents")
    if question:
        try:
            from agent import repondre
            with st.spinner("Réponse en cours"):
                answer, _ = repondre(question, list(messages))
        except Exception as error:
            answer = f"Assistant indisponible ({type(error).__name__}). Vérifiez le fichier .env."
        messages += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
    for message in messages:
        history.chat_message(message["role"]).markdown(message["content"])


def read_report():
    try:
        return load_report(REPORT_PATH), None
    except ReportError as error:
        return None, str(error)


def get_alerts():
    if pont and "alerts" not in st.session_state:
        try:
            st.session_state.alerts = pont.charger_incidents()
        except Exception as error:
            st.error(f"Impossible de lire les incidents : {type(error).__name__}")
    return st.session_state.get("alerts")


def go(page) -> None:
    st.session_state.page = page


def refresh() -> None:
    st.session_state.pop("alerts", None)


def card(color, label, value, note) -> str:
    return (f'<div class="card" style="--c:{color}">{escape(label)}<strong>{escape(str(value))}</strong>'
            f'<span class="muted">{escape(note)}</span></div>')


def row(section, key, label, unit) -> str:
    value = section.get(key)
    text = format_value(value, unit)
    good = None  # None : mesure sans jugement
    if isinstance(value, bool):
        good = not value if key in ("ip_conflict", "bandwidth_saturated") else value
    elif key == "failed_domain":
        if value:
            good = False
        elif section.get("resolution_ok"):
            good, text = True, "Aucun échec"
    icon = {True: "✅", False: "❌", None: "▫️"}[good]
    return f'<div class="row"><span>{icon}</span><span>{escape(label)}</span><span>{escape(text)}</span></div>'


def show_dashboard() -> None:
    report, problem = read_report()
    alerts = get_alerts()
    critical = None if alerts is None else sum(a["priority"] == "P1" for a in alerts)
    severity = report["diagnosis"]["severity"] if report else None
    stale = bool(report) and (datetime.now(timezone.utc) - report["measured_at"]).total_seconds() > STALE_AFTER_SECONDS

    if severity == "CRITICAL" or critical:
        message = "⚠️ Une intervention est nécessaire."
    elif severity == "DEGRADED":
        message = "⚠️ Le système fonctionne en mode dégradé."
    elif severity == "OK" and critical == 0 and not stale:
        message = "✅ Aucune anomalie critique détectée."
    else:
        message = "ℹ️ État actuel non confirmé."
    st.html(f'<div class="hero"><h2>Bienvenue sur SysAdmin AI</h2><div>{message}</div></div>')
    if problem:
        st.error(problem)
    elif stale:
        st.warning("Le relevé réseau est ancien. Vérifiez que le collecteur est en cours d'exécution.")

    colors = {"OK": "#2fe06a", "DEGRADED": "#ffb020", "CRITICAL": "#ff3d6e", None: "#8b3dff"}
    perf = report["performance"] if report else {}
    loss = perf.get("wan_packet_loss_pct")
    mtu = perf.get("mtu_check_lan_ok")
    st.html('<div class="cards">'
            + card(colors[severity], "État du réseau", STATUS_LABELS[severity],
                   report["diagnosis"].get("root_cause") or "Aucune cause signalée" if report else "Pas de rapport")
            + card("#ff3d6e" if critical else "#2fe06a" if critical == 0 else "#8b3dff", "Alertes critiques",
                   "—" if critical is None else critical, "Issues des journaux analysés")
            + card("#8b3dff", "MTU (LAN)", "—" if mtu is None else "Conforme" if mtu else "Non conforme",
                   "Pertes WAN : " + format_value(loss, "%"))
            + '</div>')

    main, side = st.columns([2.4, 1])
    with main, st.container(border=True, key="detail"):
        title, button = st.columns([3, 1])
        title.markdown("#### Diagnostic détaillé")
        button.button("Actualiser", icon=":material/refresh:", on_click=refresh, width="stretch")
        if report:
            default = MODULES.get(report["diagnosis"]["module"], next(iter(MODULES.values())))
            chosen = st.segmented_control("Section", list(INDICATORS), default=default,
                                          label_visibility="collapsed") or default
            section, fields = INDICATORS[chosen]
            st.html("".join(row(report[section], *field) for field in fields))
    with side:
        with st.container(border=True, key="actions"):
            st.markdown("#### ⚡ Actions rapides")
            st.button("Voir le diagnostic", type="primary", icon=":material/play_arrow:",
                      on_click=go, args=("Diagnostic",), width="stretch")
            st.button("Voir les alertes", icon=":material/shield:", on_click=go, args=("Sécurité",), width="stretch")
            if report:
                st.download_button("Exporter le rapport", REPORT_PATH.read_bytes(), "rapport.json",
                                   "application/json", icon=":material/download:", width="stretch")
        with st.container(border=True, key="infos"):
            st.markdown("**Informations système**")
            infos = {"Hôte": report.get("host", "—") if report else "—",
                     "Interface": report["layer3"].get("interface", "—") if report else "—",
                     "Adresse IPv4": report["layer3"].get("ipv4", "—") if report else "—",
                     "Exécution": "Réelle" if pont and pont.mode_reel() else "Simulation"}
            st.html("".join(f'<div class="info"><span class="muted">{escape(k)}</span>'
                            f'<span>{escape(str(v))}</span></div>' for k, v in infos.items()))


def show_history() -> None:
    st.subheader("Rapports")
    report, problem = read_report()
    if report:
        st.download_button("Exporter le rapport réseau", REPORT_PATH.read_bytes(), "rapport.json", "application/json")
    else:
        st.error(problem)
    if historique:
        st.markdown("**Historique des décisions**")
        rows = historique.lire()
        if rows:
            columns = ("Date (UTC)", "Incident", "Type", "Source", "Gravité", "Action", "Statut", "Message")
            st.dataframe([dict(zip(columns, r)) for r in reversed(rows)], hide_index=True)
        else:
            st.caption("Aucune décision enregistrée.")


st.set_page_config(page_title="SysAdmin AI", page_icon="🛡️", layout="wide")
st.markdown(STYLE, unsafe_allow_html=True)
pont, historique = load_backend()

PAGES = {"Tableau de bord": "home", "Diagnostic": "monitor_heart", "Sécurité": "shield",
         "Assistant": "chat", "Rapports": "description"}
current = st.session_state.setdefault("page", "Tableau de bord")
with st.sidebar:
    st.markdown("## 🛡️ SysAdmin AI")
    for name, icon in PAGES.items():
        st.button(name, key=f"nav_{name}", icon=f":material/{icon}:", on_click=go, args=(name,),
                  type="primary" if name == current else "secondary", width="stretch")

report, _ = read_report()
measured = f"Relevé : {report['measured_at']:%d/%m %H:%M} UTC" if report else "Aucun relevé"
st.html(f'<div class="top"><div><b>SysAdmin AI</b><br><span class="muted">Supervision de srv-sysadmin</span></div>'
        f'<span class="muted">{measured}</span></div>')

if current == "Tableau de bord":
    show_dashboard()
elif current == "Diagnostic":
    show_network()
elif current == "Rapports":
    show_history()
elif not pont:
    st.info("Module indisponible.")
elif current == "Sécurité":
    show_security()
else:
    show_assistant()
