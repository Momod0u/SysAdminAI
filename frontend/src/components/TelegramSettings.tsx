import { Send } from "lucide-react";
import { useState } from "react";
import type { TelegramSettings } from "../types/settings";
import { SecretField, TextField, SettingsCard } from "./SettingsCard";

type TelegramSettingsProps = {
  value: TelegramSettings;
  status: string;
  message: string;
  saving: boolean;
  testing: boolean;
  onChange: (value: TelegramSettings) => void;
  onSave: () => void;
  onTest: () => void;
};

export function TelegramSettings({
  value,
  status,
  message,
  saving,
  testing,
  onChange,
  onSave,
  onTest,
}: TelegramSettingsProps) {
  const [open, setOpen] = useState(false);

  return (
    <SettingsCard
      icon={Send}
      title="Notifications Telegram"
      description="Recevez les alertes sur Telegram."
      status={status}
      enabled={value.enabled}
      open={open}
      onToggle={() => onChange({ ...value, enabled: !value.enabled })}
      onToggleOpen={() => setOpen((current) => !current)}
    >
      {value.enabled ? (
        <>
          <p className="mb-4 text-sm text-white">
            Activation Telegram
            <span className="ml-2 text-[#16C45A]">Activée</span>
          </p>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <SecretField
              label="Bot Token Telegram"
              value={value.botToken}
              onChange={(botToken) => onChange({ ...value, botToken })}
              configured={value.botTokenConfigured}
            />
            <TextField
              label="Chat ID"
              value={value.chatId}
              onChange={(chatId) => onChange({ ...value, chatId })}
            />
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
              className="rounded-full border border-[#303030] bg-[#1a1a1a] px-4 py-2 text-sm text-white hover:bg-[#242424] disabled:cursor-wait disabled:opacity-60"
            >
              {testing ? "Vérification..." : "Tester Telegram"}
            </button>
            {message ? <p className="text-sm text-[#999999]">{message}</p> : null}
          </div>
        </>
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-[#999999]">
            Activez Telegram pour renseigner le bot et le chat.
          </p>
          <button
            type="button"
            onClick={onSave}
            disabled={saving}
            className="rounded-full border border-[#303030] bg-[#1a1a1a] px-4 py-2 text-sm text-white hover:bg-[#242424] disabled:cursor-wait disabled:opacity-60"
          >
            {saving ? "Enregistrement..." : "Enregistrer"}
          </button>
        </div>
      )}
    </SettingsCard>
  );
}
