import { ChevronDown, Eye, EyeOff } from "lucide-react";
import { useId, useState } from "react";
import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

type SettingsCardProps = {
  icon: LucideIcon;
  title: string;
  description: string;
  status: string;
  enabled: boolean;
  open: boolean;
  onToggle: () => void;
  onToggleOpen: () => void;
  children?: ReactNode;
};

const fieldClass =
  "h-10 w-full rounded-lg border border-[#303030] bg-[#080808] px-3 text-sm text-white outline-none";

export function SettingsCard({
  icon: Icon,
  title,
  description,
  status,
  enabled,
  open,
  onToggle,
  onToggleOpen,
  children,
}: SettingsCardProps) {
  const detailsId = useId();
  const statusClass =
    status === "Configuré" || status === "Prêt"
      ? "border-[#16C45A]/20 bg-[#16C45A]/5 text-[#8bc99f]"
      : status === "Clé manquante"
        ? "border-amber-500/25 bg-amber-500/5 text-amber-200"
        : "border-[#303030] bg-[#151515] text-[#999999]";

  return (
    <section className="rounded-xl border border-[#242424] bg-[#101010]">
      <div className="flex items-center gap-3 p-4">
        <button
          type="button"
          onClick={onToggleOpen}
          aria-expanded={open}
          aria-controls={detailsId}
          className="flex min-w-0 flex-1 items-center gap-3 text-left"
        >
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-[#242424] text-white">
            <Icon size={18} />
          </span>
          <span className="min-w-0">
            <span className="flex flex-wrap items-center gap-2 text-sm font-semibold text-white">
              {title}
              <span
                className={`rounded-full border px-2 py-0.5 text-[10px] font-normal ${statusClass}`}
              >
                {status}
              </span>
            </span>
            <span className="mt-0.5 block text-sm text-[#999999]">{description}</span>
          </span>
        </button>

        <div className="flex shrink-0 items-center gap-2 border-l border-[#242424] pl-3">
          <span className="hidden text-[10px] text-[#777777] sm:inline">
            {enabled ? "ON" : "OFF"}
          </span>
          <button
            type="button"
            role="switch"
            aria-checked={enabled}
            aria-label={`${enabled ? "Désactiver" : "Activer"} ${title}`}
            onClick={onToggle}
            className={`relative h-6 w-11 shrink-0 rounded-full border border-[#303030] ${
              enabled ? "bg-[#16C45A]" : "bg-[#1a1a1a]"
            }`}
          >
            <span
              className={`absolute top-0.5 h-4 w-4 rounded-full bg-white ${
                enabled ? "left-6" : "left-0.5"
              }`}
            />
          </button>
        </div>

        <button
          type="button"
          onClick={onToggleOpen}
          className="rounded-lg border border-[#242424] p-1.5 text-[#999999] hover:bg-[#181818] hover:text-white"
          aria-expanded={open}
          aria-controls={detailsId}
          aria-label={open ? `Replier ${title}` : `Déplier ${title}`}
        >
          <ChevronDown
            size={18}
            className={open ? "rotate-180" : undefined}
          />
        </button>
      </div>

      <div
        id={detailsId}
        hidden={!open}
        className="border-t border-[#242424] px-4 py-4"
      >
        {children}
      </div>
    </section>
  );
}

type FieldProps = {
  label: string;
  value: string;
  onChange: (value: string) => void;
};

export function TextField({ label, value, onChange }: FieldProps) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm text-[#999999]">{label}</span>
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className={fieldClass}
      />
    </label>
  );
}

export function SecretField({
  label,
  value,
  onChange,
  configured = false,
}: FieldProps & { configured?: boolean }) {
  const [visible, setVisible] = useState(false);

  return (
    <label className="block">
      <span className="mb-1.5 block text-sm text-[#999999]">{label}</span>
      <div className="flex items-center rounded-lg border border-[#303030] bg-[#080808]">
        <input
          type={visible ? "text" : "password"}
          value={value}
          autoComplete="off"
          onChange={(event) => onChange(event.target.value)}
          className="h-10 w-full bg-transparent px-3 text-sm text-white outline-none"
        />
        <button
          type="button"
          onClick={() => setVisible((current) => !current)}
          className="px-3 text-[#999999]"
          aria-label={visible ? "Masquer" : "Afficher"}
        >
          {visible ? <EyeOff size={16} /> : <Eye size={16} />}
        </button>
      </div>
      {configured && !value ? (
        <span className="mt-1.5 block text-xs text-[#999999]">
          Une valeur est enregistrée. Saisissez-en une nouvelle pour la remplacer.
        </span>
      ) : null}
    </label>
  );
}

type SelectFieldProps = {
  label: string;
  value: string;
  options: string[];
  onChange: (value: string) => void;
};

export function SelectField({ label, value, options, onChange }: SelectFieldProps) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm text-[#999999]">{label}</span>
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className={`${fieldClass} scheme-dark`}
      >
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  );
}
