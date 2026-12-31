import { Brain } from "lucide-react";
import { useState } from "react";
import type { AiProvider, AiSettings } from "../types/settings";
import { SecretField, SelectField, SettingsCard } from "./SettingsCard";

const providers: AiProvider[] = [
  "OpenAI",
  "Anthropic",
  "Google",
  "Mistral",
  "Ollama",
];

const models: Record<AiProvider, string[]> = {
  OpenAI: ["gpt-4o", "gpt-4.1-mini"],
  Anthropic: ["claude-sonnet", "claude-haiku"],
  Google: ["gemini-flash", "gemini-pro"],
  Mistral: ["mistral-large", "mistral-small"],
  Ollama: ["llama3.1", "mistral"],
};

type AISettingsProps = {
  value: AiSettings;
  status: string;
  message: string;
  saving: boolean;
  testing: boolean;
  onChange: (value: AiSettings) => void;
  onSave: () => void;
  onTest: () => void;
};

export function AISettings({
  value,
  status,
  message,
  saving,
  testing,
  onChange,
  onSave,
  onTest,
}: AISettingsProps) {
  const [open, setOpen] = useState(false);
  const modelOptions = models[value.provider];

  function changeProvider(provider: string) {
    const nextProvider = provider as AiProvider;
    const nextModels = models[nextProvider];

    onChange({
      ...value,
      provider: nextProvider,
      model: nextModels.includes(value.model) ? value.model : nextModels[0],
    });
  }

  return (
    <SettingsCard
      icon={Brain}
      title="Configuration de l'IA"
      description="Activez et personnalisez l'assistant intelligent."
      status={status}
      enabled={value.enabled}
      open={open}
      onToggle={() => onChange({ ...value, enabled: !value.enabled })}
      onToggleOpen={() => setOpen((current) => !current)}
    >
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="flex flex-col gap-4">
          <SelectField
            label="Fournisseur IA"
            value={value.provider}
            options={providers}
            onChange={changeProvider}
          />
          <SelectField
            label="Modèle"
            value={value.model}
            options={modelOptions}
            onChange={(model) => onChange({ ...value, model })}
          />
        </div>
        <div className="flex flex-col gap-4">
          <SecretField
            label="Clé API"
            value={value.apiKey}
            onChange={(apiKey) => onChange({ ...value, apiKey })}
            configured={value.apiKeyConfigured}
          />
          <label className="block">
            <span className="mb-1.5 flex items-center justify-between text-sm text-[#999999]">
              Température
              <span className="text-white">{value.temperature.toFixed(1)}</span>
            </span>
            <input
              type="range"
              min={0}
              max={1}
              step={0.1}
              value={value.temperature}
              onChange={(event) =>
                onChange({ ...value, temperature: Number(event.target.value) })
              }
              className="w-full accent-white"
            />
          </label>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={onSave}
          disabled={saving}
          className="rounded-full border border-[#303030] bg-[#1a1a1a] px-4 py-2 text-sm text-white hover:bg-[#242424] disabled:cursor-wait disabled:opacity-60"
        >
          {saving ? "Enregistrement..." : "Enregistrer"}
        </button>
        <button
          type="button"
          onClick={onTest}
          disabled={testing}
          className="rounded-full border border-[#303030] px-4 py-2 text-sm text-[#cccccc] hover:bg-[#151515] disabled:cursor-wait disabled:opacity-60"
        >
          {testing ? "Test..." : "Tester"}
        </button>
        {message ? <p className="text-sm text-[#16C45A]">{message}</p> : null}
      </div>
      <p className="mt-2 text-xs text-[#777777]">
        OpenClaw ou un autre orchestrateur externe n'est pas encore installé.
        Cette interface utilise actuellement un retour local informatif.
      </p>
    </SettingsCard>
  );
}
