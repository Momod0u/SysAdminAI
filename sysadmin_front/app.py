"""SysAdmin AI : tableau de bord de supervision.

Lancement : streamlit run sysadmin_front/app.py --server.address localhost
"""
import sys
from base64 import b64encode
from html import escape
from pathlib import Path

import streamlit as st
import store

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pont  # charge aussi le .env (MODE_EXECUTION, IPS_PROTEGEES, accès VM)
import agent  # lecture seule : il ne peut rien exécuter

st.set_page_config(
    page_title="SysAdmin AI",
    page_icon="🛡️",
    layout="wide",
)

# ---------- Configuration ----------
PRIORITIES = {
    "P1": ("Critique", "#e5484d"),
    "P2": ("Urgent", "#f76b15"),
    "P3": ("À vérifier", "#d99a00"),
    "P4": ("Non urgent", "#3b82f6"),
    "P5": ("Information", "#8b93a7"),
}

URGENT = store.URGENT

FILTERS = [
    "Toutes les alertes",
    "Urgent / Critique",
    "Non urgent / À vérifier",
]

UNAVAILABLE = "L'agent n'est pas encore disponible."
WELCOME = "Bonjour ! Je peux vous aider à comprendre les alertes de vos serveurs."

# ---------- État ----------
state = st.session_state

# Les incidents sont chargés UNE fois par session (évite de rappeler l'IA à chaque clic).
if "alerts" not in state:
    try:
        state.alerts = pont.charger_incidents()
        state.logs_analysed = pont.nb_lignes
    except Exception as erreur:
        state.alerts = []
        state.logs_analysed = 0
        st.error(f"Impossible de charger les incidents : {type(erreur).__name__}")

state.setdefault("chat_open", False)
state.setdefault("messages", [
    {"role": "assistant", "content": WELCOME}
])
state.setdefault("filter", FILTERS[0])
state.setdefault("simulated", [])
state.setdefault("refused_alerts", [])
state.setdefault("pending_alert", None)
state.setdefault("decided", {})  # id -> (statut, message) : une alerte n'est décidée qu'une fois


# ---------- Actions ----------
def toggle_chat():
    state.chat_open = not state.chat_open


def reply(question):
    # les derniers échanges, sans le message d'accueil
    historique = state.messages[1:][-6:]
    try:
        reponse, _ = agent.repondre(question, historique)
    except Exception as erreur:
        reponse = f"{UNAVAILABLE} ({type(erreur).__name__})"

    state.messages.append({
        "role": "user",
        "content": question,
    })
    state.messages.append({
        "role": "assistant",
        "content": reponse or UNAVAILABLE,
    })


def analyse(alert):
    state.chat_open = True
    reply(
        f"Analyse l'alerte « {alert['title']} » "
        f"sur {alert['server']}."
    )


def send():
    question = state.get("question", "").strip()

    if question:
        reply(question)


def validate_execution(alert):
    """Demande une confirmation avant l'exécution."""
    state.pending_alert = alert["id"]


def _decider(alert, decision):
    """Appelle le pont (exécuteur + historique). Une alerte n'est décidée qu'une seule fois."""
    state.pending_alert = None
    if alert["id"] in state.decided:
        st.toast("Cette alerte a déjà été traitée.", icon="ℹ️")
        return None
    try:
        statut, message = pont.decider(alert, decision)
    except Exception as erreur:
        statut, message = "ECHEC", f"erreur interne : {type(erreur).__name__}"
    state.decided[alert["id"]] = (statut, message)
    return statut, message


def refuse_execution(alert):
    """Refuse la réparation : l'exécuteur enregistre un refus, aucune commande."""
    resultat = _decider(alert, "refuser")
    if resultat is None:
        return
    if alert["id"] not in state.refused_alerts:
        state.refused_alerts.append(alert["id"])
    st.toast("Réparation refusée. Aucune commande exécutée.", icon="❌")


def execute_simulation(alert):
    """Confirmation reçue : l'exécuteur agit selon MODE_EXECUTION (SIMULATION par défaut)."""
    resultat = _decider(alert, "valider")
    if resultat is None:
        return
    statut, message = resultat
    if statut in ("SIMULE", "EXECUTE"):
        if alert["id"] not in state.simulated:
            state.simulated.append(alert["id"])
        st.toast(message, icon="✅")
    else:
        st.toast(f"{statut} : {message}", icon="⚠️")


def cancel_execution():
    state.pending_alert = None


# ---------- Style ----------
def inject_css():
    st.markdown("""
    <style>
    #MainMenu, footer, header[data-testid="stHeader"] {
        display: none;
    }

    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    .stApp {
        background: #f2faff;
        color: #0a3149;
    }

    .stApp :is(p, h1, h2, h3, h4, button p, input, textarea, .hero, .kpi) {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    .block-container {
        max-width: 1180px;
        padding: 1.8rem 2rem 7rem;
    }

    .muted {
        color: #737a94;
        font-size: 13.5px;
    }

    .hero {
        display: flex;
        align-items: center;
        gap: 18px;
        padding: 24px 28px;
        border-radius: 22px;
        color: #0a3149;
        background: #d9f1ff;
    }

    .logo {
        font-size: 30px;
        background: #fff;
        border-radius: 16px;
        padding: 8px 13px;
    }

    .hero b {
        display: block;
        font-size: 26px;
        font-weight: 800;
        letter-spacing: -.5px;
    }

    .hero span {
        opacity: .78;
        font-size: 14px;
    }

    .kpis {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
        gap: 14px;
        margin: 16px 0 10px;
    }

    .kpi {
        background: #fff;
        border-radius: 18px;
        padding: 16px 20px;
        border: 1px solid #dceefa;
        box-shadow: 0 4px 16px rgba(10, 49, 73, .05);
    }

    .kpi i {
        display: block;
        width: 28px;
        height: 4px;
        border-radius: 4px;
        margin-bottom: 12px;
    }

    .kpi b {
        display: block;
        font-size: 32px;
        font-weight: 800;
        line-height: 1.25;
    }

    [class*="st-key-alert_"] {
        background: #fff;
        border: 1px solid #dceefa;
        border-left-width: 5px;
        border-radius: 18px;
        padding: 16px 20px;
        box-shadow: 0 4px 16px rgba(10, 49, 73, .05);
        transition: transform .18s, box-shadow .18s;
    }

    [class*="st-key-alert_"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 28px rgba(10, 49, 73, .10);
    }

    .title {
        font-weight: 700;
        font-size: 16px;
    }

    .badge {
        display: inline-block;
        border-radius: 20px;
        padding: 3px 11px;
        font-size: 11.5px;
        font-weight: 700;
        margin-right: 10px;
    }

    [data-testid="stExpander"] details {
        border: none;
        background: #f2faff;
        border-radius: 12px;
    }

    .stButton button {
        border-radius: 12px;
        font-weight: 600;
        min-height: 42px;
        background: #fff;
        border: 1px solid #d3eaf8;
    }

    .stButton button:hover {
        border-color: #35b8ec;
        color: #0877a8;
    }

    button[data-testid="stBaseButton-primary"] {
        background: #8edbfb;
        border-color: #8edbfb;
        color: #0a3149;
    }

    button[data-testid="stBaseButton-primary"]:hover {
        background: #6fd0f8;
        color: #0a3149;
    }

    [class*="st-key-filter_"] button {
        border-radius: 30px;
    }

    .st-key-chat [data-testid="stChatMessage"] p {
        color: #0a3149;
    }

    .st-key-chat [data-testid="stChatMessage"] {
        background: #f2faff;
        border-radius: 14px;
    }

    .st-key-fab {
        position: fixed;
        right: 28px;
        bottom: 28px;
        width: 64px !important;
        z-index: 1000;
    }

    .st-key-fab button {
        width: 64px;
        height: 64px;
        border-radius: 50%;
        border: none;
        color: #0a3149;
        background: #5ccbf5;
        box-shadow: 0 6px 18px rgba(10, 49, 73, .18);
        transition: transform .2s;
    }

    .st-key-fab button:hover {
        transform: scale(1.08);
        color: #0a3149;
    }

    .st-key-fab button p {
        font-size: 28px;
    }

    .st-key-chat {
        position: fixed;
        top: 0;
        right: 0;
        width: 33.333vw !important;
        height: 100dvh;
        z-index: 999;
        background: #fff;
        padding: 20px;
        border-left: 1px solid #dceefa;
        box-shadow: -12px 0 32px rgba(10, 49, 73, .08);
        display: flex;
        flex-direction: column;
        flex-wrap: nowrap;
        animation: slide .25s ease-out;
    }

    .st-key-chat > div:has(.st-key-history),
    .st-key-history {
        flex: 1 1 0 !important;
        min-height: 0;
        height: auto !important;
    }

    .st-key-history {
        overflow-y: auto;
    }

    @keyframes slide {
        from { transform: translateX(100%); }
        to { transform: none; }
    }

    @media (max-width: 900px) {
        .st-key-chat {
            width: 100vw !important;
        }

        .block-container {
            padding: 1.5rem 1rem 7rem !important;
        }
    }
    </style>
    """, unsafe_allow_html=True)

    # Couleur du bord gauche selon la priorité
    st.markdown(
        "<style>" + "".join(
            f"[class*='st-key-alert_{p}_'] "
            f"{{ border-left-color: {c} !important; }}"
            for p, (_, c) in PRIORITIES.items()
        ) + "</style>",
        unsafe_allow_html=True,
    )

    if state.chat_open:
        st.markdown("""
        <style>
        @media (min-width: 901px) {
            .block-container {
                max-width: 100%;
                padding-right: calc(33.333vw + 2rem);
            }
        }
        .st-key-fab { display: none; }
        </style>
        """, unsafe_allow_html=True)


# ---------- Composants ----------
def header():
    types = {
        ".png": "png",
        ".jpg": "jpeg",
        ".jpeg": "jpeg",
        ".webp": "webp",
        ".svg": "svg+xml",
    }

    images = sorted(
        f for f in Path(__file__).with_name("logo").glob("*")
        if f.suffix.lower() in types
    )

    logo = "🛡️"

    if images:
        data = b64encode(images[0].read_bytes()).decode()
        logo = (
            f"<img src='data:image/{types[images[0].suffix.lower()]};base64,{data}' "
            "width='48' height='48' style='object-fit:contain'>"
        )

    st.markdown(
        f"<div class='hero'><div class='logo'>{logo}</div>"
        "<div><b>SysAdmin AI</b>"
        "<span>Surveillance intelligente de votre infrastructure</span>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def kpis():
    alerts = state.alerts
    urgent = sum(a["priority"] in URGENT for a in alerts)

    values = [
        ("Alertes actives", len(alerts), "#35b8ec"),
        ("Urgent / Critique", urgent, "#e5484d"),
        ("À vérifier", len(alerts) - urgent, "#d99a00"),
        ("Serveurs touchés", len({a["server"] for a in alerts}), "#12a46f"),
        ("Logs analysés", state.logs_analysed, "#3b82f6"),
    ]

    cards = "".join(
        f"<div class='kpi'><i style='background:{color}'></i>"
        f"<span class='muted'>{label}</span><b>{value}</b></div>"
        for label, value, color in values
    )

    st.markdown(
        f"<div class='kpis'>{cards}</div>",
        unsafe_allow_html=True,
    )


def alert_card(alert):
    label, color = PRIORITIES[alert["priority"]]
    key = f"alert_{alert['priority']}_{alert['id']}"

    with st.container(key=key):
        info, actions = st.columns(
            [4, 3],
            vertical_alignment="center",
        )

        info.markdown(
            f"<span class='badge' style='color:{color};background:{color}1a'>"
            f"{alert['priority']} · {label}</span>"
            f"<span class='title'>{escape(alert['title'])}</span><br>"
            f"<span class='muted'>{escape(alert['description'])}<br>"
            f"🖥️ {escape(alert['server'])} · il y a {alert['minutes']} min</span>",
            unsafe_allow_html=True,
        )

        # Trois boutons directement sur la carte
        analyze_col, refuse_col, execute_col = actions.columns(3)

        analyze_col.button(
            "✦ Analyser",
            key=f"ai_{alert['id']}",
            type="primary",
            use_container_width=True,
            on_click=analyse,
            args=(alert,),
        )

        refuse_col.button(
            "✕ Refuser",
            key=f"refuse_{alert['id']}",
            use_container_width=True,
            on_click=refuse_execution,
            args=(alert,),
        )

        execute_col.button(
            "▶ Exécuter",
            key=f"execute_{alert['id']}",
            use_container_width=True,
            disabled=not bool(alert.get("command")),
            on_click=validate_execution,
            args=(alert,),
        )

        # Détails et recommandation
        decide = state.decided.get(alert["id"])
        with st.expander(
            "💡 Détails et recommandation",
            expanded=(state.pending_alert == alert["id"] or decide is not None),
        ):
            st.write(alert["details"])
            st.info(alert["action"])

            if alert.get("command"):
                st.markdown("**Commande proposée :**")
                st.code(alert["command"], language="bash")

                if alert["id"] in state.simulated:
                    statut, message = decide if decide else ("SIMULE", "")
                    if statut == "EXECUTE":
                        st.success(f"Réparation exécutée et vérifiée. {message}")
                    else:
                        st.success(f"Réparation simulée. {message}")

                elif decide is not None and decide[0] == "ECHEC":
                    st.error(f"Échec : {decide[1]}")

                elif alert["id"] in state.refused_alerts:
                    st.warning(
                        "Réparation refusée. "
                        "Aucune commande exécutée."
                    )

                elif state.pending_alert == alert["id"]:
                    st.warning(
                        "Confirmez l'exécution ou annulez. "
                        + ("ATTENTION : mode RÉEL, la commande sera exécutée sur le serveur."
                           if pont.mode_reel() else
                           "Mode simulation : aucune commande ne sera exécutée.")
                    )

                    confirm_col, cancel_col = st.columns(2)

                    confirm_col.button(
                        "✓ Confirmer",
                        key=f"confirm_{alert['id']}",
                        type="primary",
                        use_container_width=True,
                        on_click=execute_simulation,
                        args=(alert,),
                    )

                    cancel_col.button(
                        "Annuler",
                        key=f"cancel_{alert['id']}",
                        use_container_width=True,
                        on_click=cancel_execution,
                    )

                else:
                    st.caption("En attente de votre décision : Exécuter ou Refuser.")


def alert_list():
    for column, name in zip(st.columns(3), FILTERS):
        count = sum(
            name == FILTERS[0]
            or (a["priority"] in URGENT) == (name == FILTERS[1])
            for a in state.alerts
        )

        column.button(
            f"{name} ({count})",
            key=f"filter_{FILTERS.index(name)}",
            use_container_width=True,
            type="primary" if state.filter == name else "secondary",
            on_click=state.__setitem__,
            args=("filter", name),
        )

    choice = state.filter

    visible = sorted(
        (
            a for a in state.alerts
            if choice == FILTERS[0]
            or (a["priority"] in URGENT) == (choice == FILTERS[1])
        ),
        key=lambda a: (a["priority"], a["minutes"]),
    )

    if not visible:
        st.success("Aucune alerte dans cette catégorie.")

    for alert in visible:
        alert_card(alert)


def chat_panel():
    with st.container(key="chat"):
        title, close = st.columns(
            [5, 1],
            vertical_alignment="center",
        )

        title.markdown("#### ✦ Assistant")

        close.button(
            "✕",
            key="close_chat",
            on_click=toggle_chat,
            help="Fermer",
        )

        with st.container(
            height=400,
            border=False,
            key="history",
        ):
            for message in state.messages:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])

        st.chat_input(
            "Posez votre question...",
            key="question",
            on_submit=send,
        )


# ---------- Page ----------
inject_css()
header()
kpis()
alert_list()

with st.container(key="fab"):
    st.button(
        "🤖",
        key="open_chat",
        on_click=toggle_chat,
        help="Fermer" if False else "Ouvrir l'assistant",
    )

if state.chat_open:
    chat_panel()