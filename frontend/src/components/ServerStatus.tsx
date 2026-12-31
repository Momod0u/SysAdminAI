import { useEffect, useState } from "react";
import { getServerHealth } from "../services/api";

type ServerState = {
  status: "checking" | "agent-offline" | "api-offline";
};

type ServerStatusProps = {
  compact?: boolean;
};

export function ServerStatus({ compact = false }: ServerStatusProps) {
  const [server, setServer] = useState<ServerState>({
    status: "checking",
  });

  useEffect(() => {
    let active = true;

    async function checkServer() {
      try {
        await getServerHealth();
        if (active) {
          setServer({ status: "agent-offline" });
        }
      } catch {
        if (active) {
          setServer({ status: "api-offline" });
        }
      }
    }

    void checkServer();
    const checkTimer = window.setInterval(() => {
      void checkServer();
    }, 30_000);

    return () => {
      active = false;
      window.clearInterval(checkTimer);
    };
  }, []);

  const statusLabel = {
    checking: "Vérification de l'API...",
    "agent-offline": "Agent Linux non connecté",
    "api-offline": "API Nodex hors ligne",
  }[server.status];

  return compact ? (
    <span
      role="status"
      aria-label={statusLabel}
      title={statusLabel}
      className={`block h-2.5 w-2.5 rounded-full ${
        server.status === "agent-offline" ? "bg-amber-400" : "bg-[#303030]"
      }`}
    />
  ) : (
    <div
      role="status"
      className="flex items-center gap-2 rounded-xl border border-[#1d1d1d] bg-[#101010] px-3 py-2.5"
    >
      <span
        className={`h-2.5 w-2.5 shrink-0 rounded-full ${
          server.status === "agent-offline" ? "bg-amber-400" : "bg-[#303030]"
        }`}
      />
      <div>
        <span className="whitespace-nowrap text-xs text-white">
          {statusLabel}
        </span>
        {server.status === "agent-offline" ? (
          <span className="mt-0.5 block text-[11px] text-[#777777]">
            API Nodex en ligne
          </span>
        ) : null}
      </div>
    </div>
  );
}
