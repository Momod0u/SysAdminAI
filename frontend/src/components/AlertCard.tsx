import { Check, Clock, Layers, Monitor, X } from "lucide-react";
import type { Alert, RecommendationDecision } from "../types/alert";
import { priorityAccentClass, priorityClass } from "../types/alert";
import { formatRelativeTime } from "../utils/date";

type AlertCardProps = {
  alert: Alert;
  selected: boolean;
  busy: boolean;
  onOpen: (id: string) => void;
  onDecision: (id: string, decision: RecommendationDecision) => Promise<boolean>;
};

function ServiceIcon({ service }: { service: string }) {
  if (service === "Système") {
    return <Monitor size={14} />;
  }

  return <Layers size={14} />;
}

export function AlertCard({
  alert,
  selected,
  busy,
  onOpen,
  onDecision,
}: AlertCardProps) {
  function confirmDecision(decision: RecommendationDecision) {
    const actionLabel =
      decision === "approve"
        ? "autoriser l'exécution de cette recommandation"
        : "refuser la recommandation et clôturer l'alerte";
    const confirmation = window.confirm(
      decision === "approve"
        ? `Voulez-vous vraiment ${actionLabel} pour « ${alert.title} » ? L'autorisation sera enregistrée et restera en attente tant que l'agent Linux n'est pas connecté.`
        : `Voulez-vous vraiment ${actionLabel} « ${alert.title} » ?`,
    );

    if (confirmation) {
      void onDecision(alert.id, decision);
    }
  }

  return (
    <article
      onClick={() => onOpen(alert.id)}
      className={`relative flex cursor-pointer flex-col rounded-xl border bg-[#111111] p-4 transition-colors hover:border-[#454545] ${
        selected ? "border-[#777777] ring-1 ring-[#777777]" : "border-[#242424]"
      }`}
    >
      <span
        aria-hidden="true"
        className={`absolute inset-y-3 left-0 w-0.75 rounded-r ${priorityAccentClass[alert.priority]}`}
      />
      <div className="flex items-start gap-3 pl-1">
        <span
          className={`inline-flex h-7 min-w-7 items-center justify-center rounded-md px-1.5 text-xs font-bold ${priorityClass[alert.priority]}`}
        >
          {alert.priority}
        </span>
        <h2 className="text-[15px] font-semibold leading-snug text-white">
          <button
            type="button"
            onClick={(event) => {
              event.stopPropagation();
              onOpen(alert.id);
            }}
            className="text-left focus-visible:outline focus-visible:outline-white"
            aria-label={`Ouvrir les détails de ${alert.title}`}
          >
            {alert.title}
          </button>
        </h2>
      </div>

      <p className="mt-3 pl-1 text-sm leading-relaxed text-[#a3a3a3]">
        {alert.description}
      </p>

      <div className="mt-4 rounded-lg border border-[#242424] bg-[#0b0b0b] p-3">
        <p className="text-[11px] font-medium uppercase tracking-wide text-[#888888]">
          {alert.recommendation
            ? alert.recommendation.source === "demo"
              ? "Recommandation · exemple"
              : "Recommandation de l’agent"
            : "Recommandation indisponible"}
        </p>
        <p className="mt-1.5 text-sm leading-relaxed text-[#dddddd]">
          {alert.recommendation?.summary ??
            "L’agent n’a pas encore proposé d’action pour cette alerte."}
        </p>
        {alert.recommendation?.status === "awaiting_execution" ? (
          <p role="status" className="mt-2 text-xs text-[#999999]">
            Recommandation autorisée · en attente de l’agent Linux
          </p>
        ) : null}
      </div>

      <div className="mt-auto flex flex-wrap items-center justify-between gap-3 pt-5">
        <div className="flex flex-wrap items-center gap-3 text-xs text-[#999999]">
          <span className="inline-flex items-center gap-1.5">
            <ServiceIcon service={alert.service} />
            {alert.service}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <Clock size={14} />
            <time dateTime={alert.createdAt}>
              {formatRelativeTime(alert.createdAt)}
            </time>
          </span>
        </div>

        {alert.recommendation?.status === "pending" ? (
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={(event) => {
                event.stopPropagation();
                confirmDecision("approve");
              }}
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1.5 text-xs font-medium text-[#080808] hover:bg-[#dddddd] disabled:cursor-wait disabled:opacity-60"
              aria-label={`Autoriser la recommandation pour ${alert.title}`}
            >
              <Check size={14} />
              Autoriser
            </button>
            <button
              type="button"
              onClick={(event) => {
                event.stopPropagation();
                confirmDecision("reject");
              }}
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded-full border border-[#303030] bg-transparent px-3 py-1.5 text-xs text-[#999999] hover:border-[#555555] hover:text-white disabled:cursor-wait disabled:opacity-60"
              aria-label={`Refuser et clôturer l'alerte ${alert.title}`}
            >
              <X size={14} />
              Refuser
            </button>
          </div>
        ) : null}
      </div>
    </article>
  );
}
