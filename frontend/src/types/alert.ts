export type Priority = "P1" | "P2" | "P3" | "P4";

export type AlertFilter = "all" | Priority;

export type RecommendationDecision = "approve" | "reject";
export type RecommendationStatus = "pending" | "awaiting_execution" | "rejected";
export type RecommendationSource = "agent" | "demo";

export type Alert = {
  id: string;
  priority: Priority;
  title: string;
  description: string;
  service: string;
  createdAt: string;
  status: "active" | "validated" | "rejected";
  recommendation: {
    summary: string;
    status: RecommendationStatus;
    source: RecommendationSource;
    decidedAt: string | null;
  } | null;
};

export type AlertHistoryAction =
  | "created"
  | "acknowledged"
  | "ignored"
  | "recommendation_approved"
  | "recommendation_rejected";

export type AlertDetails = Alert & {
  history: { action: AlertHistoryAction; createdAt: string }[];
};

export const priorityClass: Record<Priority, string> = {
  P1: "bg-[#ef4444] text-white",
  P2: "bg-[#f97316] text-white",
  P3: "bg-[#facc15] text-black",
  P4: "bg-[#22c55e] text-white",
};

export const priorityAccentClass: Record<Priority, string> = {
  P1: "bg-[#ef4444]",
  P2: "bg-[#f97316]",
  P3: "bg-[#facc15]",
  P4: "bg-[#22c55e]",
};
