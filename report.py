"""Lecture et validation du rapport JSON produit par le collecteur."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

MODULES = {"LAYER3": "IP et routage", "DNS": "DNS", "PERFORMANCE": "Performances et MTU"}
SEVERITIES = {"OK", "DEGRADED", "CRITICAL"}
SECTIONS = ("layer3", "dns", "performance", "diagnosis")


class ReportError(Exception):
    pass


def load_report(path: Path) -> dict:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ReportError(f"Aucun rapport trouvé : {path}. Lancez le collecteur.")
    except (OSError, ValueError) as error:
        raise ReportError(f"Rapport illisible ({path}) : {error}")

    if not isinstance(report, dict) or not all(isinstance(report.get(s), dict) for s in SECTIONS):
        raise ReportError(f"Sections attendues dans le rapport : {', '.join(SECTIONS)}.")

    diagnosis = report["diagnosis"]
    if diagnosis.get("severity") not in SEVERITIES:
        raise ReportError(f"Sévérité inconnue : {diagnosis.get('severity')!r}.")
    if diagnosis.get("module") not in {*MODULES, "NONE"}:
        raise ReportError(f"Module inconnu : {diagnosis.get('module')!r}.")
    if (diagnosis["module"] == "NONE") != (diagnosis["severity"] == "OK"):
        raise ReportError("Module et sévérité du diagnostic sont incohérents.")

    try:
        report["measured_at"] = datetime.fromisoformat(report["timestamp"].replace("Z", "+00:00"))
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ReportError("Horodatage absent ou invalide.")
    if report["measured_at"].tzinfo is None:
        raise ReportError("L'horodatage doit préciser son fuseau horaire.")
    return report


def module_statuses(diagnosis: dict) -> dict[str, str | None]:
    """Ordre bottom-up : les modules situés après la panne ne sont pas évalués (None)."""
    order = list(MODULES)
    if diagnosis["module"] == "NONE":
        return dict.fromkeys(order, "OK")
    failing = order.index(diagnosis["module"])
    return {
        module: "OK" if index < failing else diagnosis["severity"] if index == failing else None
        for index, module in enumerate(order)
    }
