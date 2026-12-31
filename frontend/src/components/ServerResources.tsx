import { useEffect, useState } from "react";
import { Activity, AlertTriangle, RefreshCw } from "lucide-react";
import {
  getDataAnomalies,
  getDataLatest,
  getDataRisk,
  getDataStatus,
  getMetricHistory,
  startDataCollector,
  stopDataCollector,
  type DataAnomaly,
  type DataPipelineStatus,
  type DataRisk,
  type ServerResources as ServerResourcesData,
} from "../services/api";

type MetricKind = "cpu" | "memory" | "disk";
type MetricTone = "normal" | "warning" | "critical";

type ResourceSample = {
  sampledAt: string;
  cpuPercent: number;
  memoryPercent: number;
  diskPercent: number;
  networkRxBytesPerSecond: number | null;
  networkTxBytesPerSecond: number | null;
};

type MetricCardProps = {
  kind: MetricKind;
  label: string;
  percent: number;
  detail: string;
};

const toneClasses: Record<
  MetricTone,
  { badge: string; value: string; bar: string; accent: string }
> = {
  normal: {
    badge: "border-[#303030] bg-[#181818] text-[#999999]",
    value: "text-white",
    bar: "bg-[#999999]",
    accent: "bg-[#555555]",
  },
  warning: {
    badge: "border-amber-500/30 bg-amber-500/10 text-amber-300",
    value: "text-amber-300",
    bar: "bg-amber-400",
    accent: "bg-amber-400",
  },
  critical: {
    badge: "border-red-500/30 bg-red-500/10 text-red-300",
    value: "text-red-300",
    bar: "bg-red-500",
    accent: "bg-red-500",
  },
};

const historyTabs: { id: MetricKind; label: string }[] = [
  { id: "cpu", label: "CPU" },
  { id: "memory", label: "Mémoire" },
  { id: "disk", label: "Disque" },
];

function getMetricTone(kind: MetricKind, percent: number): MetricTone {
  if (
    (kind === "cpu" && percent >= 90) ||
    (kind !== "cpu" && percent >= 95)
  ) {
    return "critical";
  }

  if (
    (kind === "cpu" && percent >= 75) ||
    (kind === "memory" && percent >= 85) ||
    (kind === "disk" && percent >= 80)
  ) {
    return "warning";
  }
  return "normal";
}

function MetricCard({ kind, label, percent, detail }: MetricCardProps) {
  const normalizedPercent = Math.min(100, Math.max(0, percent));
  const tone = getMetricTone(kind, percent);

  return (
    <article
      className={`relative overflow-hidden rounded-xl border border-[#252525] bg-[#101010] p-4`}
    >
      <span
        aria-hidden="true"
        className={`absolute inset-y-3 left-0 w-0.5 ${toneClasses[tone].accent}`}
      />
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-sm font-medium text-[#b0b0b0]">{label}</h3>
        <span
          className={`rounded-full border px-2 py-0.5 text-[11px] ${toneClasses[tone].badge}`}
        >
          {tone === "critical"
            ? "Critique"
            : tone === "warning"
              ? "Attention"
              : "Normal"}
        </span>
      </div>
      <p
        className={`mt-3 text-2xl font-semibold tabular-nums ${toneClasses[tone].value}`}
      >
        {percent.toLocaleString("fr-FR", { maximumFractionDigits: 1 })} %
      </p>
      <div
        className="mt-3 h-1.5 overflow-hidden rounded-full bg-[#303030]"
        role="progressbar"
        aria-label={`${label} utilisé`}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={normalizedPercent}
      >
        <div
          className={`h-full rounded-full ${toneClasses[tone].bar}`}
          style={{ width: `${normalizedPercent}%` }}
        />
      </div>
      <p className="mt-2 text-xs text-[#999999]">{detail}</p>
    </article>
  );
}

function formatGibibytes(bytes: number) {
  return (bytes / 1024 ** 3).toLocaleString("fr-FR", {
    maximumFractionDigits: 1,
  });
}

function formatMebibytes(bytesPerSecond: number) {
  return (bytesPerSecond / 1024 ** 2).toLocaleString("fr-FR", {
    maximumFractionDigits: 2,
  });
}

function formatSampleTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return null;
  }

  return new Intl.DateTimeFormat("fr-FR", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function sampleValue(sample: ResourceSample, kind: MetricKind) {
  if (kind === "cpu") return sample.cpuPercent;
  if (kind === "memory") return sample.memoryPercent;
  return sample.diskPercent;
}

export function ServerResources() {
  const [resources, setResources] = useState<ServerResourcesData | null>(null);
  const [samples, setSamples] = useState<ResourceSample[]>([]);
  const [pipelineStatus, setPipelineStatus] =
    useState<DataPipelineStatus | null>(null);
  const [anomalies, setAnomalies] = useState<DataAnomaly[] | null>(null);
  const [risk, setRisk] = useState<DataRisk | null>(null);
  const [historyMetric, setHistoryMetric] = useState<MetricKind>("cpu");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [collectorBusy, setCollectorBusy] = useState(false);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);
  const [agentInfoOpen, setAgentInfoOpen] = useState(false);

  useEffect(() => {
    let active = true;

    async function refreshResources() {
      try {
        const status = await getDataStatus();
        if (active) {
          setPipelineStatus(status);
        }
        const [value, history] = await Promise.all([
          getDataLatest(),
          getMetricHistory(100),
        ]);
        if (active) {
          setResources(value);
          setSamples(
            history.map((sample) => ({
              sampledAt: sample.sampledAt,
              cpuPercent: sample.cpuPercent,
              memoryPercent: sample.memoryPercent,
              diskPercent: sample.diskPercent,
              networkRxBytesPerSecond: sample.networkRxBytesPerSecond,
              networkTxBytesPerSecond: sample.networkTxBytesPerSecond,
            })),
          );
          setPipelineStatus(status);
        }
        const [anomalyResult, riskResult] = await Promise.allSettled([
          getDataAnomalies(),
          getDataRisk(),
        ]);
        if (active) {
          setAnomalies(
            anomalyResult.status === "fulfilled" ? anomalyResult.value : null,
          );
          setRisk(riskResult.status === "fulfilled" ? riskResult.value : null);
          const unavailable = [anomalyResult, riskResult].find(
            (result) => result.status === "rejected",
          );
          setError(
            unavailable?.status === "rejected"
              ? unavailable.reason instanceof Error
                ? unavailable.reason.message
                : "Une partie de l'analyse Data est indisponible."
              : "",
          );
        }
      } catch (refreshError) {
        if (active) {
          setError(
            refreshError instanceof Error
              ? refreshError.message
              : "Impossible de charger les ressources du serveur.",
          );
        }
      } finally {
        if (active) {
          setLoading(false);
          setRefreshing(false);
        }
      }
    }

    void refreshResources();
    const refreshTimer = window.setInterval(() => {
      void refreshResources();
    }, 30_000);

    return () => {
      active = false;
      window.clearInterval(refreshTimer);
    };
  }, [refreshKey]);

  function retryResources() {
    setLoading((current) => current || resources === null);
    setRefreshing(true);
    setError("");
    setRefreshKey((current) => current + 1);
  }

  async function setCollectorState(action: "start" | "stop") {
    setCollectorBusy(true);
    setError("");
    try {
      const status =
        action === "start"
          ? await startDataCollector()
          : await stopDataCollector();
      setPipelineStatus(status);
      setRefreshKey((current) => current + 1);
    } catch (collectorError) {
      setError(
        collectorError instanceof Error
          ? collectorError.message
          : "Impossible de modifier l'état du collecteur.",
      );
    } finally {
      setCollectorBusy(false);
    }
  }

  const updateTime = resources ? formatSampleTime(resources.sampledAt) : null;
  const historyValues = samples.map((sample) => sampleValue(sample, historyMetric));
  const linePoints = historyValues
    .map((value, index) => {
      const x =
        historyValues.length < 2
          ? 180
          : 8 + (index / (historyValues.length - 1)) * 344;
      const y = 76 - (Math.min(100, Math.max(0, value)) / 100) * 64;
      return `${x},${y}`;
    })
    .join(" ");
  const selectedHistoryLabel = historyTabs.find(
    (tab) => tab.id === historyMetric,
  )?.label;
  const historyTone =
    historyValues.length > 0
      ? getMetricTone(historyMetric, historyValues[historyValues.length - 1])
      : "normal";

  return (
    <section
      aria-labelledby="server-resources-heading"
      className="mt-6 space-y-4"
    >
      <div className="rounded-xl border border-amber-500/25 bg-amber-500/[0.04] p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex min-w-0 items-start gap-3">
            <AlertTriangle
              size={18}
              className="mt-0.5 shrink-0 text-amber-300"
            />
            <div>
              <h2
                id="server-resources-heading"
                className="text-sm font-semibold text-amber-200"
              >
                Agent Linux non connecté
              </h2>
              <p className="mt-1 text-xs leading-relaxed text-[#b0a58f]">
                Les mesures affichées proviennent de l'hôte qui exécute FastAPI,
                pas encore de l'agent Linux surveillé.
              </p>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            <button
              type="button"
              onClick={() => setAgentInfoOpen((current) => !current)}
              aria-expanded={agentInfoOpen}
              className="rounded-lg border border-[#3a3427] px-3 py-1.5 text-xs text-[#dddddd] hover:bg-[#201d17]"
            >
              Configurer l'agent
            </button>
            <button
              type="button"
              onClick={retryResources}
              disabled={refreshing}
              title="Actualiser les données disponibles depuis l'API"
              className="rounded-lg p-2 text-[#999999] hover:bg-[#201d17] hover:text-white disabled:opacity-50"
              aria-label="Réessayer l'actualisation"
            >
              <RefreshCw
                size={15}
                className={refreshing ? "animate-spin" : undefined}
              />
            </button>
            {pipelineStatus ? (
              <button
                type="button"
                onClick={() =>
                  void setCollectorState(
                    pipelineStatus.running ? "stop" : "start",
                  )
                }
                disabled={collectorBusy}
                className="rounded-lg border border-[#292929] px-3 py-1.5 text-xs text-white hover:bg-[#151515] disabled:opacity-50"
              >
                {collectorBusy
                  ? "..."
                  : pipelineStatus.running
                    ? "Arrêter la collecte"
                    : "Démarrer la collecte"}
              </button>
            ) : null}
          </div>
        </div>
        {agentInfoOpen ? (
          <p
            role="status"
            className="mt-3 border-t border-amber-500/15 pt-3 text-xs leading-relaxed text-[#b0a58f]"
          >
            L'installation et l'authentification de l'agent ne sont pas encore
            disponibles. Les métriques de l'agent apparaîtront après son
            intégration au backend.
          </p>
        ) : null}
      </div>

      <div className="rounded-xl border border-[#242424] bg-[#0b0b0b] p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-semibold text-white">
              Ressources de l'hôte API
            </h3>
            <p className="mt-1 text-xs text-[#999999]">
              Actualisation automatique toutes les 30 secondes.
            </p>
          </div>
          <div className="flex items-center gap-3">
            {updateTime ? (
              <p className="text-xs text-[#999999]">
                Mis à jour à {updateTime}
              </p>
            ) : null}
            <button
              type="button"
              onClick={retryResources}
              disabled={refreshing || loading}
              className="inline-flex items-center gap-2 rounded-lg border border-[#292929] px-3 py-1.5 text-xs text-[#cccccc] hover:bg-[#151515] disabled:cursor-wait disabled:opacity-50"
            >
              <RefreshCw
                size={14}
                className={refreshing ? "animate-spin" : undefined}
              />
              Actualiser
            </button>
          </div>
        </div>

        {error ? (
          <div
            role="alert"
            className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#303030] bg-[#101010] p-3 text-sm text-white"
          >
            <span>{error}</span>
            <button
              type="button"
              onClick={retryResources}
              className="text-xs text-[#cccccc] underline underline-offset-4"
            >
              Réessayer
            </button>
          </div>
        ) : null}

        {resources ? (
          <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-3">
            <MetricCard
              kind="cpu"
              label="CPU"
              percent={resources.cpuPercent}
              detail={
                resources.cpuCount === null
                  ? "Cœurs logiques indisponibles"
                  : `${resources.cpuCount} cœurs logiques`
              }
            />
            <MetricCard
              kind="memory"
              label="RAM"
              percent={resources.memoryPercent}
              detail={`${formatGibibytes(resources.memoryUsedBytes)} / ${formatGibibytes(resources.memoryTotalBytes)} Gio utilisés`}
            />
            <MetricCard
              kind="disk"
              label="Disque système"
              percent={resources.diskPercent}
              detail={`${formatGibibytes(resources.diskUsedBytes)} / ${formatGibibytes(resources.diskTotalBytes)} Gio utilisés`}
            />
          </div>
        ) : loading ? (
          <p role="status" className="mt-4 text-sm text-[#999999]">
            Chargement des ressources...
          </p>
        ) : null}
        {pipelineStatus ? (
          <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-xs text-[#999999]">
            <span>
              Collecteur :{" "}
              <strong className="text-white">
                {pipelineStatus.running ? "Actif" : "Arrêté"}
              </strong>
            </span>
            <span>
              Dernière collecte :{" "}
              <strong className="text-white">
                {pipelineStatus.lastCollection
                  ? formatSampleTime(pipelineStatus.lastCollection) ?? "Inconnue"
                  : "Aucune"}
              </strong>
            </span>
            <span>
              Intervalle : {pipelineStatus.intervalSeconds} s
            </span>
            {pipelineStatus.lastError ? (
              <span role="alert" className="text-red-300">
                Erreur collecteur : {pipelineStatus.lastError}
              </span>
            ) : null}
          </div>
        ) : null}
      </div>

      {resources ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <section className="rounded-xl border border-[#242424] bg-[#0b0b0b] p-4 sm:p-5">
            <h3 className="text-sm font-semibold text-white">
              Réseau et risque
            </h3>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="rounded-lg bg-[#080808] p-3">
                <p className="text-xs text-[#888888]">Débit reçu</p>
                <p className="mt-1 text-lg font-semibold text-white">
                  {resources.networkRxBytesPerSecond === null
                    ? "En attente"
                    : `${formatMebibytes(resources.networkRxBytesPerSecond)} Mio/s`}
                </p>
              </div>
              <div className="rounded-lg bg-[#080808] p-3">
                <p className="text-xs text-[#888888]">Débit envoyé</p>
                <p className="mt-1 text-lg font-semibold text-white">
                  {resources.networkTxBytesPerSecond === null
                    ? "En attente"
                    : `${formatMebibytes(resources.networkTxBytesPerSecond)} Mio/s`}
                </p>
              </div>
              <div className="rounded-lg bg-[#080808] p-3">
                <p className="text-xs text-[#888888]">Score de risque</p>
                <p className="mt-1 text-lg font-semibold text-white">
                  {risk ? `${risk.riskScore}/100 · ${risk.riskLevel}` : "Indisponible"}
                </p>
              </div>
            </div>
            <p className="mt-3 text-xs text-[#777777]">
              Le score combine les seuils CPU/RAM/disque et les anomalies
              statistiques explicables ; aucun modèle de machine learning n'est utilisé.
            </p>
          </section>

          <section className="rounded-xl border border-[#242424] bg-[#0b0b0b] p-4 sm:p-5">
            <h3 className="text-sm font-semibold text-white">
              Anomalies récentes
            </h3>
            {risk === null || anomalies === null ? (
              <p className="mt-3 text-sm text-[#999999]">
                Analyse indisponible ; démarrez la collecte pour produire une
                première analyse.
              </p>
            ) : anomalies.length > 0 ? (
              <ul className="mt-3 space-y-2">
                {anomalies.slice(0, 5).map((anomaly) => (
                  <li
                    key={anomaly.id}
                    className="rounded-lg border border-[#252525] bg-[#080808] p-3"
                  >
                    <p className="text-sm text-white">
                      {anomaly.metric} · {anomaly.value.toLocaleString("fr-FR")} ·{" "}
                      {anomaly.severity}
                    </p>
                    <p className="mt-1 text-xs text-[#999999]">
                      {anomaly.reason}
                    </p>
                  </li>
                ))}
              </ul>
            ) : resources.networkConnections === null ? (
              <p className="mt-3 text-xs text-[#777777]">
                Inventaire réseau indisponible pour cet échantillon.
              </p>
            ) : (
              <p className="mt-3 text-sm text-[#999999]">
                Aucune anomalie détectée dans les collectes persistées.
              </p>
            )}
          </section>

          <section className="rounded-xl border border-[#242424] bg-[#0b0b0b] p-4 sm:p-5">
            <h3 className="text-sm font-semibold text-white">
              Processus actifs
            </h3>
            <p className="mt-1 text-xs text-[#777777]">
              Les 30 processus principaux sont disponibles dans la collecte.
            </p>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="text-[#777777]">
                  <tr>
                    <th className="py-2">PID</th>
                    <th className="py-2">Processus</th>
                    <th className="py-2">CPU</th>
                    <th className="py-2">RAM</th>
                  </tr>
                </thead>
                <tbody>
                  {resources.processes?.slice(0, 10).map((process) => (
                    <tr
                      key={process.pid}
                      className="border-t border-[#222222] text-[#bbbbbb]"
                    >
                      <td className="py-2 tabular-nums">{process.pid}</td>
                      <td className="max-w-32 truncate py-2 text-white">
                        {process.name || "Sans nom"}
                      </td>
                      <td className="py-2 tabular-nums">
                        {process.cpu_percent.toLocaleString("fr-FR", {
                          maximumFractionDigits: 1,
                        })} %
                      </td>
                      <td className="py-2 tabular-nums">
                        {process.memory_percent.toLocaleString("fr-FR", {
                          maximumFractionDigits: 1,
                        })} %
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {resources.processes === null ? (
                <p className="py-3 text-xs text-[#888888]">
                  Inventaire des processus indisponible pour cet échantillon.
                </p>
              ) : null}
            </div>
          </section>

          <section className="rounded-xl border border-[#242424] bg-[#0b0b0b] p-4 sm:p-5">
            <h3 className="text-sm font-semibold text-white">
              Services et réseau
            </h3>
            <p className="mt-1 text-xs text-[#777777]">
              État systemd disponible sur Linux; connexions réseau toujours inspectées.
            </p>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <div className="rounded-lg bg-[#080808] p-3">
                <p className="text-2xl font-semibold text-white">
                  {resources.services?.length ?? "—"}
                </p>
                <p className="mt-1 text-xs text-[#888888]">Services systemd</p>
              </div>
              <div className="rounded-lg bg-[#080808] p-3">
                <p className="text-2xl font-semibold text-white">
                  {resources.networkConnections?.length ?? "—"}
                </p>
                <p className="mt-1 text-xs text-[#888888]">Connexions réseau</p>
              </div>
            </div>
            {resources.networkConnections &&
            resources.networkConnections.length > 0 ? (
              <div className="mt-3 space-y-2">
                {resources.networkConnections
                  .filter((connection) => connection.status === "LISTEN")
                  .slice(0, 5)
                  .map((connection, index) => (
                    <div
                      key={`${connection.localAddress}-${index}`}
                      className="flex items-center justify-between gap-3 rounded-lg border border-[#222222] px-3 py-2 text-xs"
                    >
                      <span className="truncate text-[#cccccc]">
                        {connection.localAddress}
                      </span>
                      <span className="shrink-0 text-[#777777]">
                        PID {connection.pid ?? "—"}
                      </span>
                    </div>
                  ))}
              </div>
            ) : (
              <p className="mt-3 text-xs text-[#777777]">
                Aucun détail réseau accessible.
              </p>
            )}
          </section>
        </div>
      ) : null}

      <section
        aria-labelledby="resource-history-heading"
        className="rounded-xl border border-[#242424] bg-[#0b0b0b] p-4 sm:p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3
              id="resource-history-heading"
              className="flex items-center gap-2 text-sm font-semibold text-white"
            >
              <Activity size={15} className="text-[#999999]" />
              Historique récent
            </h3>
            <p className="mt-1 text-xs text-[#777777]">
              Historique réel des mesures persistées dans SQLite.
            </p>
          </div>
          <div
            role="tablist"
            aria-label="Ressource à afficher dans l'historique"
            className="flex items-center gap-1 rounded-lg border border-[#222222] p-1"
          >
            {historyTabs.map((tab) => (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={historyMetric === tab.id}
                onClick={() => setHistoryMetric(tab.id)}
                className={`rounded-md px-2.5 py-1 text-xs ${
                  historyMetric === tab.id
                    ? "bg-[#202020] text-white"
                    : "text-[#888888] hover:text-white"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {samples.length > 1 ? (
          <div
            role="tabpanel"
            aria-label={`Historique ${selectedHistoryLabel}`}
            className="mt-4 rounded-lg bg-[#080808] p-3"
          >
            <svg
              viewBox="0 0 360 84"
              className="h-20 w-full"
              role="img"
              aria-label={`${selectedHistoryLabel}, ${historyValues.length} mesures`}
            >
              <line
                x1="8"
                y1="76"
                x2="352"
                y2="76"
                stroke="#303030"
                strokeWidth="1"
              />
              <polyline
                fill="none"
                stroke={
                  historyTone === "critical"
                    ? "#ef4444"
                    : historyTone === "warning"
                      ? "#f59e0b"
                      : "#999999"
                }
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                points={linePoints}
              />
            </svg>
          </div>
        ) : (
          <p
            role="status"
            className="mt-4 rounded-lg bg-[#080808] p-4 text-xs text-[#888888]"
          >
            L'historique apparaîtra après plusieurs actualisations.
          </p>
        )}
      </section>
    </section>
  );
}
