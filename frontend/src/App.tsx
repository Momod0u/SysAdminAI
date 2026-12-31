import { useEffect, useState } from "react";
import { Bot } from "lucide-react";
import { Assistant } from "./components/Assistant";
import { Sidebar, type AppPage } from "./components/Sidebar";
import { Alerts } from "./pages/Alerts";
import { Resources } from "./pages/Resources";
import { Settings } from "./pages/Settings";
import { decideAlertRecommendation, getAlerts } from "./services/api";
import type { Alert, RecommendationDecision } from "./types/alert";

export default function App() {
  const [page, setPage] = useState<AppPage>("overview");
  const [sidebarExpanded, setSidebarExpanded] = useState(false);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [alertsLoading, setAlertsLoading] = useState(true);
  const [alertsError, setAlertsError] = useState("");
  const [alertsRetry, setAlertsRetry] = useState(0);
  const [pendingAlertId, setPendingAlertId] = useState<string | null>(null);
  const [assistantOpen, setAssistantOpen] = useState(false);
  const [assistantAlertId, setAssistantAlertId] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function refreshAlerts() {
      try {
        const value = await getAlerts();
        if (active) {
          setAlerts(value);
          setAssistantAlertId((current) =>
            current && value.some((alert) => alert.id === current) ? current : null,
          );
          setAlertsError("");
        }
      } catch (error) {
        if (active) {
          setAlertsError(
            error instanceof Error
              ? error.message
              : "Impossible de charger les alertes.",
          );
        }
      } finally {
        if (active) {
          setAlertsLoading(false);
        }
      }
    }

    void refreshAlerts();
    const refreshTimer = window.setInterval(() => {
      void refreshAlerts();
    }, 30_000);

    return () => {
      active = false;
      window.clearInterval(refreshTimer);
    };
  }, [alertsRetry]);

  function retryAlerts() {
    setAlertsLoading(true);
    setAlertsError("");
    setAlertsRetry((current) => current + 1);
  }

  function removeAlert(id: string) {
    setAlerts((current) => current.filter((alert) => alert.id !== id));
    setAssistantAlertId((current) => (current === id ? null : current));
  }

  async function processRecommendationDecision(
    id: string,
    decision: RecommendationDecision,
  ): Promise<boolean> {
    setPendingAlertId(id);
    setAlertsError("");
    try {
      const updatedAlert = await decideAlertRecommendation(id, decision);
      if (updatedAlert.status === "rejected") {
        removeAlert(id);
      } else {
        setAlerts((current) =>
          current.map((alert) => (alert.id === id ? updatedAlert : alert)),
        );
      }
      return true;
    } catch (error) {
      setAlertsError(
        error instanceof Error
          ? error.message
          : "Impossible de traiter la recommandation.",
      );
      return false;
    } finally {
      setPendingAlertId(null);
    }
  }

  function openAssistantForAlert(id: string) {
    setAssistantAlertId(id);
    setAssistantOpen(true);
  }

  function openAssistantForAll() {
    setAssistantAlertId(null);
    setAssistantOpen(true);
  }

  return (
    <div className="min-h-screen bg-[#080808] text-white">
      <Sidebar
        page={page}
        onChange={setPage}
        expanded={sidebarExpanded}
        onToggle={() => setSidebarExpanded((current) => !current)}
      />
      <main
        className={`min-h-screen pt-19 md:pt-0 ${
          sidebarExpanded ? "md:pl-55" : "md:pl-16"
        }`}
      >
        {page === "overview" ? (
          <Alerts
            alerts={alerts}
            loading={alertsLoading}
            error={alertsError}
            pendingAlertId={pendingAlertId}
            selectedAlertId={assistantAlertId}
            sidebarExpanded={sidebarExpanded}
            onRetry={retryAlerts}
            onDecision={processRecommendationDecision}
            onOpenAlert={openAssistantForAlert}
          />
        ) : page === "resources" ? (
          <Resources sidebarExpanded={sidebarExpanded} />
        ) : (
          <Settings sidebarExpanded={sidebarExpanded} />
        )}
      </main>

      {page === "overview" && assistantOpen ? (
        <Assistant
          key={assistantAlertId ?? "all"}
          alerts={alerts}
          alertId={assistantAlertId}
          onSelectAlert={setAssistantAlertId}
          onClose={() => setAssistantOpen(false)}
        />
      ) : null}
      {page === "overview" && !assistantOpen ? (
        <button
          type="button"
          onClick={openAssistantForAll}
          className="fixed right-4 bottom-4 z-20 flex h-12 w-12 items-center justify-center rounded-full border border-[#303030] bg-[#101010] text-white hover:bg-[#1a1a1a]"
          aria-label="Ouvrir l'assistant IA"
        >
          <Bot size={22} strokeWidth={1.75} />
          <span className="absolute top-1 right-1 h-2.5 w-2.5 rounded-full bg-[#16C45A]" />
        </button>
      ) : null}
    </div>
  );
}
