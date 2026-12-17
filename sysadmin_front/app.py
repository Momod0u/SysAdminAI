"""SysAdmin AI : tableau de bord de supervision (alertes lues dans alerts.json).

Lancement :  streamlit run app.py
"""
from base64 import b64encode
from html import escape
from pathlib import Path

import streamlit as st

import store

st.set_page_config(page_title="SysAdmin AI", page_icon="afaire", layout="wide")

# Score de priorité : libellé et couleur
PRIORITIES = {
    "P1": ("Critique", "#e5484d"),
    "P2": ("Urgent", "#f76b15"),
    "P3": ("À vérifier", "#d99a00"),
    "P4": ("Non urgent", "#3b82f6"),
    "P5": ("Information", "#8b93a7"),
}
URGENT = store.URGENT
FILTERS = ["Toutes les alertes", "Urgent / Critique", "Non urgent / À vérifier"]

UNAVAILABLE = "L'agent n'est pas encore disponible."
WELCOME = "Bonjour ! Je peux vous aider à comprendre les alertes de vos serveurs."

# ---------- État ----------
state = st.session_state
state.alerts = store.load()
state.setdefault("chat_open", False)
state.setdefault("messages", [{"role": "assistant", "content": WELCOME}])


# ---------- Actions ----------
def toggle_chat():
    state.chat_open = not state.chat_open


def resolve(alert_id):
    store.save([a for a in store.load() if a["id"] != alert_id])
    st.toast("Alerte marquée comme résolue", icon="✅")


def reply(question):
    state.messages.append({"role": "user", "content": question})
    state.messages.append({"role": "assistant", "content": UNAVAILABLE})


def analyse(alert):
    state.chat_open = True
    reply(f"Analyse l'alerte « {alert['title']} » sur {alert['server']}.")


def send():
    if state.question:
        reply(state.question)


# ---------- Style ----------
def inject_css():
    st.markdown("""
    <style>
    #MainMenu, footer, header[data-testid="stHeader"] { display: none; }
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    .stApp { background: #f2faff; color: #0a3149; }
    .stApp :is(p, h1, h2, h3, h4, button p, input, textarea, .hero, .kpi) { font-family: 'Plus Jakarta Sans', sans-serif; }
    .block-container { max-width: 1180px; padding: 1.8rem 2rem 7rem; }
    .muted { color: #737a94; font-size: 13.5px; }

    .hero { display: flex; align-items: center; gap: 18px; padding: 24px 28px; border-radius: 22px; color: #0a3149;
            background: #d9f1ff; }
    .logo { font-size: 30px; background: #fff; border-radius: 16px; padding: 8px 13px; }
    .hero b { display: block; font-size: 26px; font-weight: 800; letter-spacing: -.5px; }
    .hero span { opacity: .78; font-size: 14px; }

    .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px; margin: 16px 0 10px; }
    .kpi { background: #fff; border-radius: 18px; padding: 16px 20px; border: 1px solid #dceefa;
           box-shadow: 0 4px 16px rgba(10, 49, 73, .05); }
    .kpi i { display: block; width: 28px; height: 4px; border-radius: 4px; margin-bottom: 12px; }
    .kpi b { display: block; font-size: 32px; font-weight: 800; line-height: 1.25; }

    [class*="st-key-alert_"] { background: #fff; border: 1px solid #dceefa; border-left-width: 5px; border-radius: 18px;
            padding: 16px 20px; box-shadow: 0 4px 16px rgba(10, 49, 73, .05); transition: transform .18s, box-shadow .18s; }
    [class*="st-key-alert_"]:hover { transform: translateY(-2px); box-shadow: 0 12px 28px rgba(10, 49, 73, .10); }
    .title { font-weight: 700; font-size: 16px; }
    .badge { display: inline-block; border-radius: 20px; padding: 3px 11px; font-size: 11.5px; font-weight: 700; margin-right: 10px; }
    [data-testid="stExpander"] details { border: none; background: #f2faff; border-radius: 12px; }

    .stButton button { border-radius: 12px; font-weight: 600; min-height: 42px; background: #fff; border: 1px solid #d3eaf8; }
    .stButton button:hover { border-color: #35b8ec; color: #0877a8; }
    button[data-testid="stBaseButton-primary"] { background: #8edbfb; border-color: #8edbfb; color: #0a3149; }
    button[data-testid="stBaseButton-primary"]:hover { background: #6fd0f8; color: #0a3149; }
    [class*="st-key-filter_"] button { border-radius: 30px; }

    /* Messages du chat : texte foncé et lisible */
    .st-key-chat [data-testid="stChatMessage"] p { color: #0a3149; }
    .st-key-chat [data-testid="stChatMessage"] { background: #f2faff; border-radius: 14px; }

    /* Bouton rond flottant */
    .st-key-fab { position: fixed; right: 28px; bottom: 28px; width: 64px !important; z-index: 1000; }
    .st-key-fab button {
        width: 64px; height: 64px; border-radius: 50%; border: none; color: #0a3149;
        background: #5ccbf5;
        box-shadow: 0 6px 18px rgba(10, 49, 73, .18); transition: transform .2s;
    }
    .st-key-fab button:hover { transform: scale(1.08); color: #0a3149; }
    .st-key-fab button p { font-size: 28px; }

    /* Panneau de l'assistant : 1/3 de l'écran */
    .st-key-chat {
        position: fixed; top: 0; right: 0; width: 33.333vw !important;
        height: 100dvh; z-index: 999; background: #fff; padding: 20px;
        border-left: 1px solid #dceefa; box-shadow: -12px 0 32px rgba(10, 49, 73, .08);
        display: flex; flex-direction: column; flex-wrap: nowrap;
        animation: slide .25s ease-out;
    }
    /* L'historique occupe la hauteur restante et défile */
    .st-key-chat > div:has(.st-key-history), .st-key-history {
        flex: 1 1 0 !important; min-height: 0; height: auto !important;
    }
    .st-key-history { overflow-y: auto; }
    @keyframes slide { from { transform: translateX(100%); } to { transform: none; } }

    @media (max-width: 900px) {
        .st-key-chat { width: 100vw !important; }
        .block-container { padding: 1.5rem 1rem 7rem !important; }
    }
    </style>
    """, unsafe_allow_html=True)

    # Liseré de couleur selon le score de priorité
    st.markdown("<style>" + "".join(
        f"[class*='st-key-alert_{p}_'] {{ border-left-color: {c} !important; }}"
        for p, (_, c) in PRIORITIES.items()) + "</style>", unsafe_allow_html=True)

    if state.chat_open:
        # Le tableau de bord se resserre sur les 2/3 restants
        st.markdown("""
        <style>
        @media (min-width: 901px) {
            .block-container { max-width: 100%; padding-right: calc(33.333vw + 2rem); }
        }
        .st-key-fab { display: none; }
        </style>
        """, unsafe_allow_html=True)


# ---------- Composants ----------
def header():
    # Le logo est la première image du dossier "logo" placé à côté de app.py
    types = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp", ".svg": "svg+xml"}
    images = sorted(f for f in Path(__file__).with_name("logo").glob("*") if f.suffix.lower() in types)
    logo = "🛡️"  # affiché si aucune image n'est trouvée
    if images:
        data = b64encode(images[0].read_bytes()).decode()
        logo = (f"<img src='data:image/{types[images[0].suffix.lower()]};base64,{data}' "
                "width='48' height='48' style='object-fit:contain'>")
    st.markdown(f"<div class='hero'><div class='logo'>{logo}</div><div><b>SysAdmin AI</b>"
                "<span>Surveillance intelligente de votre infrastructure</span></div></div>",
                unsafe_allow_html=True)


def kpis():
    alerts = state.alerts
    urgent = sum(a["priority"] in URGENT for a in alerts)
    values = [
        ("Alertes actives", len(alerts), "#35b8ec"),
        ("Urgent / Critique", urgent, "#e5484d"),
        ("À vérifier", len(alerts) - urgent, "#d99a00"),
        ("Serveurs touchés", len({a["server"] for a in alerts}), "#12a46f"),
    ]
    cards = "".join(f"<div class='kpi'><i style='background:{color}'></i>"
                    f"<span class='muted'>{label}</span><b>{value}</b></div>"
                    for label, value, color in values)
    st.markdown(f"<div class='kpis'>{cards}</div>", unsafe_allow_html=True)


def alert_card(alert):
    label, color = PRIORITIES[alert["priority"]]
    key = f"alert_{alert['priority']}_{alert['id']}"
    with st.container(key=key):
        info, actions = st.columns([4, 1], vertical_alignment="center")
        info.markdown(
            f"<span class='badge' style='color:{color};background:{color}1a'>"
            f"{alert['priority']} · {label}</span>"
            f"<span class='title'>{escape(alert['title'])}</span><br>"
            f"<span class='muted'>{escape(alert['description'])}<br>"
            f"🖥️ {escape(alert['server'])} · il y a {alert['minutes']} min</span>",
            unsafe_allow_html=True,
        )
        actions.button("✦ Analyser", key=f"ai_{alert['id']}", type="primary",
                       on_click=analyse, args=(alert,), use_container_width=True)
        actions.button("✓ Résolu", key=f"ok_{alert['id']}",
                       on_click=resolve, args=(alert["id"],), use_container_width=True)
        with st.expander("💡 Détails et recommandation"):
            st.write(alert["details"])
            st.info(alert["action"])


def alert_list():
    state.setdefault("filter", FILTERS[0])
    for column, name in zip(st.columns(3), FILTERS):
        count = sum(name == FILTERS[0] or (a["priority"] in URGENT) == (name == FILTERS[1])
                    for a in state.alerts)
        column.button(f"{name}  ({count})", key=f"filter_{FILTERS.index(name)}", use_container_width=True,
                      type="primary" if state.filter == name else "secondary",
                      on_click=state.__setitem__, args=("filter", name))
    choice = state.filter
    visible = sorted(
        (a for a in state.alerts
         if choice == FILTERS[0] or (a["priority"] in URGENT) == (choice == FILTERS[1])),
        key=lambda a: (a["priority"], a["minutes"]),
    )
    if not visible:
        st.success("Aucune alerte dans cette catégorie.")
    for alert in visible:
        alert_card(alert)


def chat_panel():
    with st.container(key="chat"):
        title, close = st.columns([5, 1], vertical_alignment="center")
        title.markdown("#### ✦ Assistant")
        close.button("✕", key="close_chat", on_click=toggle_chat, help="Fermer")

        with st.container(height=400, border=False, key="history"):
            for message in state.messages:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])

        st.chat_input("Posez votre question...", key="question", on_submit=send)


# ---------- Page ----------
inject_css()
header()
kpis()
alert_list()

with st.container(key="fab"):
    st.button("🤖", key="open_chat", on_click=toggle_chat, help="Ouvrir l'assistant")

if state.chat_open:
    chat_panel()