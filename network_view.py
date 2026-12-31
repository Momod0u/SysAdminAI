"""Onglet Réseau : affiche le rapport du collecteur."""
import os
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from report import MODULES, ReportError, load_report, module_statuses

REPORT_PATH = Path(os.environ.get("SYSADMIN_REPORT", Path(__file__).with_name("report.json")))
STALE_AFTER_SECONDS = 60
STATUS_LABELS = {"OK": "Normal", "DEGRADED": "Dégradé", "CRITICAL": "Critique", None: "Non évalué"}

INDICATORS = {
    "IP et routage": ("layer3", [
        ("interface", "Interface", ""),
        ("link_up", "Interface activée", ""),
        ("has_carrier", "Lien détecté", ""),
        ("ipv4", "Adresse IPv4", ""),
        ("ip_conflict", "Conflit d'adresse IP", ""),
        ("default_gateway", "Passerelle", ""),
        ("gateway_reachable", "Passerelle joignable", ""),
        ("wan_ip_reachable", "WAN joignable par IP", ""),
        ("tailscale_ip", "Adresse Tailscale", ""),
    ]),
    "DNS": ("dns", [
        ("systemd_resolved_active", "systemd-resolved actif", ""),
        ("resolv_conf_valid", "resolv.conf valide", ""),
        ("nameservers", "Serveurs DNS", ""),
        ("resolution_ok", "Résolution de noms", ""),
        ("latency_ms", "Latence", "ms"),
        ("direct_dns_ok", "DNS externe direct", ""),
        ("failed_domain", "Domaine en échec", ""),
    ]),
    "Performances et MTU": ("performance", [
        ("gateway_latency_ms", "Latence passerelle", "ms"),
        ("gateway_packet_loss_pct", "Pertes passerelle", "%"),
        ("wan_latency_ms", "Latence WAN", "ms"),
        ("wan_packet_loss_pct", "Pertes WAN", "%"),
        ("tailscale_latency_ms", "Latence Tailscale", "ms"),
        ("rx_mbps", "Débit reçu", "Mb/s"),
        ("tx_mbps", "Débit émis", "Mb/s"),
        ("bandwidth_saturated", "Saturation", ""),
        ("top_network_process", "Processus principal", ""),
        ("rx_dropped_delta", "Nouveaux paquets reçus perdus", ""),
        ("tx_dropped_delta", "Nouveaux paquets émis perdus", ""),
        ("mtu_check_lan_ok", "MTU LAN conforme", ""),
        ("mtu_check_tailscale_ok", "MTU Tailscale conforme", ""),
    ]),
}


def format_value(value, unit: str) -> str:
    if value is None or value == []:
        return "—"
    if isinstance(value, bool):
        return "Oui" if value else "Non"
    if isinstance(value, list):
        return ", ".join(map(str, value))
    return f"{value} {unit}".strip()


def format_value(value, unit: str) -> str:
    if value is None or value == []:
        return "—"
    if isinstance(value, bool):
        return "Oui" if value else "Non"
    if isinstance(value, list):
        return ", ".join(map(str, value))
    return f"{value} {unit}".strip()


@st.fragment(run_every=5)
def show_network() -> None:
    try:
        report = load_report(REPORT_PATH)
    except ReportError as error:
        st.error(str(error))
        return

    measured_at = report["measured_at"]
    st.caption(f"{report.get('host', 'Hôte inconnu')}, relevé du {measured_at:%d/%m/%Y à %H:%M:%S %Z}")
    if (datetime.now(timezone.utc) - measured_at).total_seconds() > STALE_AFTER_SECONDS:
        st.warning("Ce relevé est ancien. Vérifiez que le collecteur est en cours d'exécution.")

    diagnosis = report["diagnosis"]
    statuses = module_statuses(diagnosis)
    for column, (module, label) in zip(st.columns(len(MODULES)), MODULES.items()):
        status = statuses[module]
        with column.container(border=True, key=f"status_{status or 'NONE'}_{module}"):
            st.caption(label)
            st.subheader(STATUS_LABELS[status])

    with st.container(border=True):
        st.markdown("**Diagnostic**")
        st.text(f"Cause racine : {diagnosis.get('root_cause', '—')}")
        if diagnosis.get("explanation"):
            st.text(diagnosis["explanation"])
        elif not diagnosis.get("groq_available"):
            st.caption("Explication Groq indisponible. Le diagnostic local reste valable.")

    failing = MODULES.get(diagnosis["module"], next(iter(MODULES.values())))
    title = st.segmented_control("Mesures détaillées", list(INDICATORS), default=failing) or failing
    section, fields = INDICATORS[title]
    st.dataframe(
        [{"Indicateur": label, "Valeur": format_value(report[section].get(key), unit)}
         for key, label, unit in fields],
        hide_index=True,
        width="stretch",
    )
