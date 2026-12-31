import { Mail } from "lucide-react";
import { useState } from "react";
import type { EmailSettings } from "../types/settings";
import { SecretField, TextField, SettingsCard } from "./SettingsCard";

type EmailSettingsProps = {
  value: EmailSettings;
  status: string;
  message: string;
  saving: boolean;
  testing: boolean;
  onChange: (value: EmailSettings) => void;
  onSave: () => void;
  onTest: () => void;
};

export function EmailSettings({
  value,
  status,
  message,
  saving,
  testing,
  onChange,
  onSave,
  onTest,
}: EmailSettingsProps) {
  const [open, setOpen] = useState(false);

  return (
    <SettingsCard
      icon={Mail}
      title="Notifications e-mail"
      description="Recevez des alertes par e-mail."
      status={status}
      enabled={value.enabled}
      open={open}
      onToggle={() => onChange({ ...value, enabled: !value.enabled })}
      onToggleOpen={() => setOpen((current) => !current)}
    >
      {value.enabled ? (
        <>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <TextField
              label="Adresse e-mail de l'administrateur"
              value={value.address}
              onChange={(address) => onChange({ ...value, address })}
            />
            <TextField
              label="Serveur SMTP"
              value={value.smtpHost}
              onChange={(smtpHost) => onChange({ ...value, smtpHost })}
            />
            <TextField
              label="Port SMTP"
              value={value.smtpPort}
              onChange={(smtpPort) => onChange({ ...value, smtpPort })}
            />
            <TextField
              label="Identifiant SMTP"
              value={value.smtpUser}
              onChange={(smtpUser) => onChange({ ...value, smtpUser })}
            />
            <SecretField
              label="Mot de passe SMTP"
              value={value.smtpPassword}
              onChange={(smtpPassword) => onChange({ ...value, smtpPassword })}
              configured={value.smtpPasswordConfigured}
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
              {testing ? "Vérification..." : "Envoyer un e-mail de test"}
            </button>
            {message ? <p className="text-sm text-[#999999]">{message}</p> : null}
          </div>
        </>
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-[#999999]">
            Activez les notifications pour renseigner l'e-mail.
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
