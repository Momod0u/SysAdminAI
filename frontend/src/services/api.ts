import type {
  Alert,
  AlertDetails,
  AlertHistoryAction,
  Priority,
  RecommendationDecision,
} from "../types/alert";
import type {
  AiSettings,
  AppSettings,
  EmailSettings,
  TelegramSettings,
} from "../types/settings";

type AlertResponse = {
  id: string;
  priority: Priority;
  title: string;
  description: string;
  service: string;
  status: Alert["status"];
  createdAt: string;
  recommendation: Alert["recommendation"];
};

type AlertDetailsResponse = AlertResponse & {
  history: { action: AlertHistoryAction; createdAt: string }[];
};

const apiRoutes = {
  alerts: "/api/alerts",
  health: "/api/health",
  resources: "/api/resources",
  dataLatest: "/api/data/latest",
  dataStatus: "/api/data/status",
  dataAnomalies: "/api/data/anomalies",
  dataRisk: "/api/data/risk",
  dataCollectorStart: "/api/data/collector/start",
  dataCollectorStop: "/api/data/collector/stop",
  dataHistory: "/api/data/history",
  ai: "/api/settings/ai",
  aiTest: "/api/settings/ai/test",
  email: "/api/settings/email",
  telegram: "/api/settings/telegram",
  emailTest: "/api/settings/email/test",
  telegramTest: "/api/settings/telegram/test",
};

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json" },
  });

  if (!response.ok) {
    const responseText = await response.text();
    let message = `Erreur API (${response.status}).`;

    if (responseText) {
      try {
        const body: unknown = JSON.parse(responseText);
        if (
          typeof body === "object" &&
          body !== null &&
          "detail" in body &&
          typeof body.detail === "string"
        ) {
          message = body.detail;
        } else {
          message = responseText;
        }
      } catch (error) {
        if (!(error instanceof SyntaxError)) {
          throw error;
        }
        message = responseText;
      }
    }

    throw new Error(message);
  }

  return (await response.json()) as T;
}

function toAlert(response: AlertResponse): Alert {
  return {
    id: response.id,
    priority: response.priority,
    title: response.title,
    description: response.description,
    service: response.service,
    createdAt: response.createdAt,
    status: response.status,
    recommendation: response.recommendation,
  };
}

export async function getAlerts(): Promise<Alert[]> {
  const alerts = await request<AlertResponse[]>(apiRoutes.alerts);
  return alerts.map(toAlert);
}

export async function getAlertDetails(id: string): Promise<AlertDetails> {
  const response = await request<AlertDetailsResponse>(
    `${apiRoutes.alerts}/${encodeURIComponent(id)}`,
  );
  return {
    ...toAlert(response),
    status: response.status,
    history: response.history,
  };
}

export async function handleAlert(
  id: string,
  action: "validate" | "reject",
): Promise<void> {
  await request(`${apiRoutes.alerts}/${encodeURIComponent(id)}/${action}`, {
    method: "POST",
  });
}

export async function decideAlertRecommendation(
  id: string,
  decision: RecommendationDecision,
): Promise<Alert> {
  const response = await request<AlertResponse>(
    `${apiRoutes.alerts}/${encodeURIComponent(id)}/recommendation/${decision}`,
    { method: "POST" },
  );
  return toAlert(response);
}

export type ServerHealth = {
  status: "ok";
  uptimeSeconds: number;
};

export type ServerResources = {
  hostname: string;
  cpuPercent: number;
  cpuCount: number | null;
  memoryPercent: number;
  memoryUsedBytes: number;
  memoryTotalBytes: number;
  diskPercent: number;
  diskUsedBytes: number;
  diskTotalBytes: number;
  networkRxBytes: number | null;
  networkTxBytes: number | null;
  networkRxBytesPerSecond: number | null;
  networkTxBytesPerSecond: number | null;
  loadAverage: string | null;
  uptimeSeconds: number;
  temperature: Array<{ name: string; label: string; current: number | null }>;
  processes: Array<{
    pid: number;
    name: string;
    username: string | null;
    cpu_percent: number;
    memory_percent: number;
    status: string;
  }> | null;
  services: Array<{
    name: string;
    load: string;
    active: string;
    sub: string;
    description: string;
  }> | null;
  networkConnections: Array<{
    family: string;
    type: string;
    status: string;
    localAddress: string;
    remoteAddress: string;
    pid: number | null;
  }> | null;
  sampledAt: string;
};

export type MetricHistorySample = {
  sampledAt: string;
  cpuPercent: number;
  memoryPercent: number;
  diskPercent: number;
  memoryUsedBytes: number;
  memoryTotalBytes: number;
  diskUsedBytes: number;
  diskTotalBytes: number;
  loadAverage: string | null;
  uptimeSeconds: number | null;
  temperature: Array<{ name: string; label: string; current: number | null }>;
  networkRxBytes: number | null;
  networkTxBytes: number | null;
  networkRxBytesPerSecond: number | null;
  networkTxBytesPerSecond: number | null;
};

export type DataPipelineStatus = {
  running: boolean;
  intervalSeconds: number;
  lastCollection: string | null;
  lastError: string | null;
  source: "local-host";
  thresholds: Record<string, number>;
};

export type DataRisk = {
  sampledAt: string;
  riskScore: number;
  riskLevel: "low" | "medium" | "high" | "critical";
  trends: Record<
    string,
    { direction: string; slope_per_sample: number | null; samples: number }
  >;
  aggregates: Record<
    string,
    { count: number; min: number; max: number; average: number }
  >;
};

export type DataAnomaly = {
  id: string;
  serverId: string;
  sampledAt: string;
  metric: string;
  value: number;
  severity: "warning" | "critical";
  detector:
    | "configured_threshold"
    | "rolling_z_score"
    | "constant_baseline_change";
  reason: string;
};

export function getServerHealth(): Promise<ServerHealth> {
  return request<ServerHealth>(apiRoutes.health);
}

export function getServerResources(): Promise<ServerResources> {
  return request<ServerResources>(apiRoutes.resources);
}

export function getDataLatest(): Promise<ServerResources> {
  return request<ServerResources>(apiRoutes.dataLatest);
}

export function getDataStatus(): Promise<DataPipelineStatus> {
  return request<DataPipelineStatus>(apiRoutes.dataStatus);
}

export function getDataAnomalies(): Promise<DataAnomaly[]> {
  return request<DataAnomaly[]>(apiRoutes.dataAnomalies);
}

export function getDataRisk(): Promise<DataRisk> {
  return request<DataRisk>(apiRoutes.dataRisk);
}

export function startDataCollector(): Promise<DataPipelineStatus> {
  return request<DataPipelineStatus>(apiRoutes.dataCollectorStart, {
    method: "POST",
  });
}

export function stopDataCollector(): Promise<DataPipelineStatus> {
  return request<DataPipelineStatus>(apiRoutes.dataCollectorStop, {
    method: "POST",
  });
}

export async function getMetricHistory(
  limit = 100,
): Promise<MetricHistorySample[]> {
  return request<MetricHistorySample[]>(
    `${apiRoutes.dataHistory}?limit=${limit}`,
  );
}

export async function getSettings(): Promise<AppSettings> {
  const [ai, email, telegram] = await Promise.all([
    request<AiSettings>(apiRoutes.ai),
    request<EmailSettings>(apiRoutes.email),
    request<TelegramSettings>(apiRoutes.telegram),
  ]);

  return { ai, email, telegram };
}

export function saveAiSettings(value: AiSettings): Promise<AiSettings> {
  const body = {
    enabled: value.enabled,
    provider: value.provider,
    model: value.model,
    temperature: value.temperature,
    ...(value.apiKey ? { apiKey: value.apiKey } : {}),
  };

  return request<AiSettings>(apiRoutes.ai, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export async function testAiConnection(): Promise<string> {
  const response = await request<{ message: string }>(apiRoutes.aiTest, {
    method: "POST",
  });
  return response.message;
}

export function saveEmailSettings(value: EmailSettings): Promise<EmailSettings> {
  const body = {
    enabled: value.enabled,
    address: value.address,
    smtpHost: value.smtpHost,
    smtpPort: value.smtpPort,
    smtpUser: value.smtpUser,
    ...(value.smtpPassword ? { smtpPassword: value.smtpPassword } : {}),
  };

  return request<EmailSettings>(apiRoutes.email, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export function saveTelegramSettings(
  value: TelegramSettings,
): Promise<TelegramSettings> {
  const body = {
    enabled: value.enabled,
    chatId: value.chatId,
    ...(value.botToken ? { botToken: value.botToken } : {}),
  };

  return request<TelegramSettings>(apiRoutes.telegram, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export async function testEmailNotification(): Promise<string> {
  const response = await request<{ message: string }>(apiRoutes.emailTest, {
    method: "POST",
  });
  return response.message;
}

export async function testTelegramNotification(): Promise<string> {
  const response = await request<{ message: string }>(apiRoutes.telegramTest, {
    method: "POST",
  });
  return response.message;
}
