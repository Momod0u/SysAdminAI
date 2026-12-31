import { useState } from "react";
import { AlertDetails } from "../components/AlertDetails";
import { AlertCard } from "../components/AlertCard";
import { AlertFilters } from "../components/AlertFilters";
import type {
  Alert,
  AlertFilter,
  Priority,
  RecommendationDecision,
} from "../types/alert";

const priorityOrder: Record<Priority, number> = {
  P1: 1,
  P2: 2,
  P3: 3,
  P4: 4,
};

type AlertsProps = {
  alerts: Alert[];
  loading: boolean;
  error: string;
  pendingAlertId: string | null;
  selectedAlertId: string | null;
  sidebarExpanded: boolean;
  onRetry: () => void;
  onDecision: (
    id: string,
    decision: RecommendationDecision,
  ) => Promise<boolean>;
  onOpenAlert: (id: string) => void;
};

export function Alerts({
  alerts,
  loading,
  error,
  pendingAlertId,
  selectedAlertId,
  sidebarExpanded,
  onRetry,
  onDecision,
  onOpenAlert,
}: AlertsProps) {
  const [filter, setFilter] = useState<AlertFilter>("all");
  const [detailAlertId, setDetailAlertId] = useState<string | null>(null);

  const visibleAlerts = alerts
    .filter((alert) => filter === "all" || alert.priority === filter)
    .sort((first, second) => {
      const priorityDifference =
        priorityOrder[first.priority] - priorityOrder[second.priority];
      if (priorityDifference !== 0) {
        return priorityDifference;
      }

      const firstTime = Date.parse(first.createdAt);
      const secondTime = Date.parse(second.createdAt);
      if (Number.isNaN(firstTime)) return 1;
      if (Number.isNaN(secondTime)) return -1;
      return secondTime - firstTime;
    });

  function discussAlert(id: string) {
    setDetailAlertId(null);
    onOpenAlert(id);
  }

  return (
    <>
      <header
        className={`fixed inset-x-0 top-17 z-20 border-b border-[#1d1d1d] bg-[#080808] px-4 py-2 shadow-lg sm:px-6 md:top-0 md:px-8 ${
          sidebarExpanded ? "md:left-55" : "md:left-16"
        }`}
      >
        <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between md:gap-4">
          <h1 className="text-base font-semibold tracking-tight text-white">
            Alertes
          </h1>
          <AlertFilters
            alerts={alerts}
            value={filter}
            onChange={setFilter}
          />
        </div>
      </header>

      <section className="px-4 pb-6 pt-19 sm:px-6 md:px-8 md:pb-8 md:pt-17">
        <div className="mt-2">
          {error ? (
            <div
              role="alert"
              className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#303030] bg-[#101010] p-3 text-sm text-white"
            >
              <span>{error}</span>
              <button
                type="button"
                onClick={onRetry}
                className="rounded-full border border-[#303030] bg-[#1a1a1a] px-3 py-1.5 text-xs hover:bg-[#242424]"
              >
                Réessayer
              </button>
            </div>
          ) : null}

          {loading ? (
            <p role="status" className="py-16 text-center text-sm text-[#999999]">
              Chargement des alertes...
            </p>
          ) : visibleAlerts.length === 0 ? (
            <p className="py-16 text-center text-sm text-[#999999]">
              Aucune alerte à afficher.
            </p>
          ) : (
            <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,300px),1fr))] gap-4">
              {visibleAlerts.map((alert) => (
                <AlertCard
                  key={alert.id}
                  alert={alert}
                  selected={
                    selectedAlertId === alert.id || detailAlertId === alert.id
                  }
                  busy={pendingAlertId === alert.id}
                  onOpen={setDetailAlertId}
                  onDecision={onDecision}
                />
              ))}
            </div>
          )}
        </div>
      </section>
      {detailAlertId ? (
        <AlertDetails
          key={detailAlertId}
          alertId={detailAlertId}
          busy={pendingAlertId === detailAlertId}
          onClose={() => setDetailAlertId(null)}
          onDiscuss={discussAlert}
          onDecision={onDecision}
        />
      ) : null}
    </>
  );
}
