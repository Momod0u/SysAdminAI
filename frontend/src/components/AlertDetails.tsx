import { useEffect, useState } from "react";
import { Bot, Check, Clock3, X } from "lucide-react";
import { getAlertDetails } from "../services/api";
import type {
  AlertDetails as AlertDetailsData,
  RecommendationDecision,
} from "../types/alert";
import { priorityClass } from "../types/alert";
import { formatRelativeTime } from "../utils/date";

type AlertDetailsProps = {
  alertId: string;
  busy: boolean;
  onClose: () => void;
  onDiscuss: (id: string) => void;
  onDecision: (
    id: string,
    decision: RecommendationDecision,
  ) => Promise<boolean>;
};

export function AlertDetails({
  alertId,
  busy,
  onClose,
  onDiscuss,
  onDecision,
}: AlertDetailsProps) {
  const [details, setDetails] = useState<AlertDetailsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retryCount, setRetryCount] = useState(0);

  useEffect(() => {
    let active = true;

    async function loadDetails() {
      try {
        const value = await getAlertDetails(alertId);
        if (active) {
          setDetails(value);
          setError("");
        }
      } catch (loadError) {
        if (active) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "Impossible de charger les détails de l'alerte.",
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadDetails();
    return () => {
      active = false;
    };
  }, [alertId, retryCount]);

  useEffect(() => {
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }

    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [onClose]);

  const statusLabel = details
    ? {
        active: "Active",
        validated: "Acquittée",
        rejected: "Refusée",
      }[details.status]
    : "";

  async function confirmDecision(decision: RecommendationDecision) {
    if (!details?.recommendation || details.recommendation.status !== "pending") {
      return;
    }

    const confirmation = window.confirm(
      decision === "approve"
        ? `Autoriser l'agent à appliquer cette recommandation pour « ${details.title} » ? L'accord sera enregistré et restera en attente tant que l'agent Linux n'est pas connecté.`
        : `Refuser la recommandation et clôturer l'alerte « ${details.title} » ?`,
    );
    if (!confirmation) {
      return;
    }

    const succeeded = await onDecision(alertId, decision);
    if (!succeeded) {
      return;
    }
    if (decision === "reject") {
      onClose();
      return;
    }

    setLoading(true);
    setRetryCount((count) => count + 1);
  }

  return (
    <>
      <button
        type="button"
        onClick={onClose}
        aria-label="Fermer les détails de l'alerte"
        className="fixed inset-0 z-40 bg-black/60"
      />
      <aside
        role="dialog"
        aria-modal="true"
        aria-labelledby="alert-details-title"
        className="fixed top-3 right-3 bottom-3 z-50 flex w-[calc(100%-1.5rem)] max-w-110 flex-col overflow-hidden rounded-2xl border border-[#303030] bg-[#101010] shadow-xl sm:top-4 sm:right-4 sm:bottom-4 sm:w-[calc(100%-2rem)]"
      >
        <header className="flex items-start justify-between gap-4 border-b border-[#242424] p-4">
          <div>
            <h2
              id="alert-details-title"
              className="text-base font-semibold text-white"
            >
              Détails de l'alerte
            </h2>
            {details ? (
              <div className="mt-2 flex items-center gap-2">
                <span
                  className={`rounded-md px-2 py-1 text-xs font-bold ${priorityClass[details.priority]}`}
                >
                  {details.priority}
                </span>
                <span className="text-xs text-[#999999]">{statusLabel}</span>
              </div>
            ) : null}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-[#999999] hover:bg-[#1a1a1a] hover:text-white"
            aria-label="Fermer les détails"
          >
            <X size={18} />
          </button>
        </header>

        <div className="flex-1 space-y-5 overflow-y-auto p-4">
          {loading && !details ? (
            <p role="status" className="text-sm text-[#999999]">
              Chargement des détails...
            </p>
          ) : null}

          {error ? (
            <div role="alert" className="rounded-lg border border-[#303030] p-3">
              <p className="text-sm text-white">{error}</p>
              <button
                type="button"
                onClick={() => {
                  setLoading(true);
                  setRetryCount((count) => count + 1);
                }}
                className="mt-3 text-xs text-[#cccccc] underline underline-offset-4"
              >
                Réessayer
              </button>
            </div>
          ) : null}

          {details ? (
            <>
              <section>
                <h3 className="text-xs font-medium uppercase tracking-wide text-[#999999]">
                  Incident
                </h3>
                <h4 className="mt-2 text-lg font-semibold text-white">
                  {details.title}
                </h4>
                <p className="mt-2 text-sm leading-relaxed text-[#b0b0b0]">
                  {details.description}
                </p>
                <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-[#999999]">
                  <span>{details.service}</span>
                  <time
                    dateTime={details.createdAt}
                    title={new Date(details.createdAt).toLocaleString("fr-FR")}
                    className="inline-flex items-center gap-1.5"
                  >
                    <Clock3 size={13} />
                    {formatRelativeTime(details.createdAt)}
                  </time>
                </div>
                <p className="mt-4 text-xs text-[#999999]">ID d'incident</p>
                <code className="mt-1 block break-all rounded-lg bg-[#080808] p-2 text-xs text-[#cccccc]">
                  {details.id}
                </code>
              </section>

              <section className="border-t border-[#242424] pt-4">
                <div className="flex items-center justify-between gap-3">
                  <h3 className="text-sm font-medium text-white">
                    Recommandation
                  </h3>
                  {details.recommendation ? (
                    <span className="text-[11px] text-[#888888]">
                      {details.recommendation.source === "demo"
                        ? "Exemple"
                        : "Agent"}
                    </span>
                  ) : null}
                </div>
                {details.recommendation ? (
                  <>
                    <p className="mt-2 text-sm leading-relaxed text-[#cccccc]">
                      {details.recommendation.summary}
                    </p>
                    {details.recommendation.status === "pending" ? (
                      <div className="mt-4 flex flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={() => void confirmDecision("approve")}
                          disabled={busy}
                          className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1.5 text-xs font-medium text-[#080808] hover:bg-[#dddddd] disabled:cursor-wait disabled:opacity-60"
                        >
                          <Check size={14} />
                          Autoriser l’exécution
                        </button>
                        <button
                          type="button"
                          onClick={() => void confirmDecision("reject")}
                          disabled={busy}
                          className="inline-flex items-center gap-1.5 rounded-full border border-[#303030] px-3 py-1.5 text-xs text-[#cccccc] hover:border-[#555555] disabled:cursor-wait disabled:opacity-60"
                        >
                          Refuser et clôturer
                        </button>
                      </div>
                    ) : details.recommendation.status === "awaiting_execution" ? (
                      <p role="status" className="mt-3 text-xs text-[#999999]">
                        Autorisation enregistrée. L’exécution attend
                        l’intégration de l’agent Linux.
                      </p>
                    ) : (
                      <p className="mt-3 text-xs text-[#999999]">
                        Recommandation refusée.
                      </p>
                    )}
                  </>
                ) : (
                  <p className="mt-2 text-sm text-[#999999]">
                    Aucune recommandation n’a été transmise pour cette alerte.
                  </p>
                )}
              </section>

            </>
          ) : null}
        </div>

        <footer className="border-t border-[#242424] p-4">
          <button
            type="button"
            disabled={!details}
            onClick={() => {
              if (details) {
                onDiscuss(details.id);
              }
            }}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-[#303030] bg-[#1a1a1a] px-4 py-2.5 text-sm text-white hover:bg-[#242424] disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Bot size={16} />
            Discuter avec l'assistant
          </button>
        </footer>
      </aside>
    </>
  );
}
