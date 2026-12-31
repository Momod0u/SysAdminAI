import type { Alert, Priority } from "./types/alert";
import { formatRelativeTime } from "./utils/date";

const adviceById: Record<string, string> = {
  "1": "Bloque l'adresse IP source, puis vérifie les journaux SSH pour voir si une connexion a abouti.",
  "2": "Vérifie si Nginx tourne encore. S'il est arrêté, redémarre-le et lis le journal d'erreur.",
  "3": "Libère de l'espace sur /var, en commençant par les anciens journaux. Une partition pleine peut couper d'autres services.",
  "4": "Repère le processus qui consomme le processeur. S'il s'agit d'un service connu, limite-le ou redémarre-le.",
  "5": "Regarde l'origine des requêtes. Si ce trafic n'est pas attendu, limite le débit côté Nginx.",
  "6": "Vérifie que le service répond de nouveau. Un redémarrage automatique est souvent sans gravité, sauf s'il se répète.",
};

const priorityText: Record<Priority, string> = {
  P1: "C'est critique : cette alerte passe avant les autres.",
  P2: "C'est important : le serveur peut se dégrader si on attend.",
  P3: "C'est à surveiller : le service fonctionne encore.",
  P4: "C'est informatif : aucune action urgente n'est nécessaire.",
};

function includesAny(text: string, words: string[]) {
  return words.some((word) => text.includes(word));
}

function names(alerts: Alert[]) {
  return alerts.map((alert) => `${alert.priority} ${alert.title}`).join(", ");
}

export function answerQuestion(question: string, alerts: Alert[]) {
  const text = question.trim().toLowerCase();

  if (alerts.length === 0) {
    return "Choisis au moins une alerte. Tu peux en sélectionner plusieurs, puis poser ta question.";
  }

  const subject =
    alerts.length === 1 ? "cette alerte" : `ces ${alerts.length} alertes`;

  if (includesAny(text, ["bonjour", "salut", "hello", "bonsoir"])) {
    return `Bonjour. On peut discuter de ${subject} : ${names(alerts)}.`;
  }

  if (includesAny(text, ["priorit", "grav", "urgent", "niveau", "important"])) {
    return alerts
      .map(
        (alert) =>
          `${alert.priority} — ${alert.title}. ${priorityText[alert.priority]}`,
      )
      .join("\n\n");
  }

  if (includesAny(text, ["service", "concerne", "où", "ou "])) {
    return alerts
      .map((alert) => `${alert.title} concerne le service ${alert.service}.`)
      .join("\n");
  }

  if (includesAny(text, ["quand", "heure", "date", "moment"])) {
    return alerts
      .map(
        (alert) =>
          `${alert.title} : ${formatRelativeTime(alert.createdAt)}.`,
      )
      .join("\n");
  }

  if (
    includesAny(text, [
      "faire",
      "action",
      "conseil",
      "recommand",
      "résoudre",
      "resoudre",
      "corriger",
      "solution",
    ])
  ) {
    return alerts
      .map(
        (alert) =>
          `${alert.title}\n${adviceById[alert.id] ?? alert.description}`,
      )
      .join("\n\n");
  }

  if (
    includesAny(text, [
      "compare",
      "ensemble",
      "laquelle",
      "plus grave",
      "différence",
      "difference",
    ])
  ) {
    const sorted = [...alerts].sort((a, b) =>
      a.priority.localeCompare(b.priority),
    );
    const first = sorted[0];

    return `La plus urgente est ${first.priority} : ${first.title}.\n\n${sorted
      .map(
        (alert) =>
          `${alert.priority} — ${alert.title} (${alert.service}). ${alert.description}`,
      )
      .join("\n")}`;
  }

  return alerts
    .map(
      (alert) =>
        `${alert.priority} — ${alert.title}\n${alert.description}\nService : ${alert.service}. ${formatRelativeTime(alert.createdAt)}.`,
    )
    .join("\n\n");
}
