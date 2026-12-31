import type { Alert, AlertFilter } from "../types/alert";
import { priorityClass } from "../types/alert";

const filters: { id: AlertFilter; label: string }[] = [
  { id: "all", label: "Toutes" },
  { id: "P1", label: "P1" },
  { id: "P2", label: "P2" },
  { id: "P3", label: "P3" },
  { id: "P4", label: "P4" },
];

type AlertFiltersProps = {
  alerts: Alert[];
  value: AlertFilter;
  onChange: (value: AlertFilter) => void;
};

export function AlertFilters({ alerts, value, onChange }: AlertFiltersProps) {
  const counts: Record<AlertFilter, number> = {
    all: alerts.length,
    P1: 0,
    P2: 0,
    P3: 0,
    P4: 0,
  };

  for (const alert of alerts) {
    counts[alert.priority] += 1;
  }

  return (
    <div
      role="group"
      aria-label="Filtrer les alertes par priorité"
      className="flex flex-nowrap items-center gap-2 overflow-x-auto"
    >
      {filters.map((filter) => {
        const selected = value === filter.id;

        const className =
          filter.id !== "all"
            ? `${priorityClass[filter.id]} ${
                selected
                  ? "ring-2 ring-white ring-offset-2 ring-offset-[#080808]"
                  : ""
              }`
            : selected
              ? "bg-[#2a2a2a] text-white"
              : "border border-[#303030] text-[#999999]";

        return (
          <button
            key={filter.id}
            type="button"
            onClick={() => onChange(filter.id)}
            className={`shrink-0 rounded-full px-3 py-1 text-xs font-medium ${className}`}
            aria-pressed={selected}
          >
            {filter.label}
            <span className="ml-1 tabular-nums opacity-75">
              {counts[filter.id]}
            </span>
          </button>
        );
      })}
    </div>
  );
}
