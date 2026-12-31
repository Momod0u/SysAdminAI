import { useEffect, useState } from "react";
import { AISettings } from "../components/AISettings";
import { EmailSettings } from "../components/EmailSettings";
import { PageHeader } from "../components/PageHeader";
import { TelegramSettings } from "../components/TelegramSettings";
import {
  getSettings,
  saveAiSettings,
  saveEmailSettings,
  saveTelegramSettings,
  testAiConnection,
  testEmailNotification,
  testTelegramNotification,
} from "../services/api";
import type {
  AiSettings as AiSettingsValue,
  AppSettings,
  EmailSettings as EmailSettingsValue,
  TelegramSettings as TelegramSettingsValue,
} from "../types/settings";

type SettingsSection = "ai" | "email" | "telegram";

type SettingsProps = {
  sidebarExpanded: boolean;
};

function errorMessage(error: unknown) {
  return error instanceof Error
    ? error.message
    : "Une erreur inconnue est survenue.";
}

function aiStatus(value: AiSettingsValue) {
  if (value.provider === "Ollama") {
    return "À vérifier";
  }
  return value.apiKeyConfigured || value.apiKey.trim()
    ? "Configuré"
    : "Clé manquante";
}

function emailStatus(value: EmailSettingsValue) {
  if (!value.enabled) return "Désactivé";
  if (
    !value.address.trim() ||
    !value.smtpHost.trim() ||
    !value.smtpPort.trim() ||
    !value.smtpUser.trim()
  ) {
    return "Non configuré";
  }
  return value.smtpPasswordConfigured || value.smtpPassword
    ? "Configuré"
    : "Clé manquante";
}

function telegramStatus(value: TelegramSettingsValue) {
  if (!value.enabled) return "Désactivé";
  if (!value.chatId.trim()) return "Non configuré";
  return value.botTokenConfigured || value.botToken
    ? "Configuré"
    : "Clé manquante";
}

export function Settings({ sidebarExpanded }: SettingsProps) {
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [retryCount, setRetryCount] = useState(0);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState<SettingsSection | null>(null);
  const [testing, setTesting] = useState<"ai" | "email" | "telegram" | null>(null);
  const [aiMessage, setAiMessage] = useState("");
  const [emailMessage, setEmailMessage] = useState("");
  const [telegramMessage, setTelegramMessage] = useState("");

  useEffect(() => {
    let active = true;

    getSettings()
      .then((value) => {
        if (active) {
          setSettings(value);
        }
      })
      .catch((loadError: unknown) => {
        if (active) {
          setError(errorMessage(loadError));
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [retryCount]);

  function retryLoading() {
    setLoading(true);
    setError("");
    setRetryCount((current) => current + 1);
  }

  function updateAi(value: AiSettingsValue) {
    setSettings((current) => (current ? { ...current, ai: value } : current));
    setAiMessage("");
  }

  function updateEmail(value: EmailSettingsValue) {
    setSettings((current) => (current ? { ...current, email: value } : current));
    setEmailMessage("");
  }

  function updateTelegram(value: TelegramSettingsValue) {
    setSettings((current) =>
      current ? { ...current, telegram: value } : current,
    );
    setTelegramMessage("");
  }

  async function saveAi() {
    if (!settings) return;
    setSaving("ai");
    setError("");
    setAiMessage("");

    try {
      const saved = await saveAiSettings(settings.ai);
      setSettings((current) =>
        current
          ? {
              ...current,
              ai: { ...current.ai, apiKeyConfigured: saved.apiKeyConfigured },
            }
          : current,
      );
      setAiMessage("Configuration enregistrée sur le serveur.");
    } catch (saveError) {
      setError(errorMessage(saveError));
    } finally {
      setSaving(null);
    }
  }

  async function saveEmail() {
    if (!settings) return;
    setSaving("email");
    setError("");
    setEmailMessage("");

    try {
      const saved = await saveEmailSettings(settings.email);
      setSettings((current) =>
        current
          ? {
              ...current,
              email: {
                ...current.email,
                smtpPasswordConfigured: saved.smtpPasswordConfigured,
              },
            }
          : current,
      );
      setEmailMessage("Configuration enregistrée sur le serveur.");
    } catch (saveError) {
      setError(errorMessage(saveError));
    } finally {
      setSaving(null);
    }
  }

  async function saveTelegram() {
    if (!settings) return;
    setSaving("telegram");
    setError("");
    setTelegramMessage("");

    try {
      const saved = await saveTelegramSettings(settings.telegram);
      setSettings((current) =>
        current
          ? {
              ...current,
              telegram: {
                ...current.telegram,
                botTokenConfigured: saved.botTokenConfigured,
              },
            }
          : current,
      );
      setTelegramMessage("Configuration enregistrée sur le serveur.");
    } catch (saveError) {
      setError(errorMessage(saveError));
    } finally {
      setSaving(null);
    }
  }

  async function testAi() {
    setTesting("ai");
    setError("");
    setAiMessage("");

    try {
      setAiMessage(await testAiConnection());
    } catch (testError) {
      setError(errorMessage(testError));
    } finally {
      setTesting(null);
    }
  }

  async function testEmail() {
    setTesting("email");
    setError("");
    setEmailMessage("");

    try {
      setEmailMessage(await testEmailNotification());
    } catch (testError) {
      setError(errorMessage(testError));
    } finally {
      setTesting(null);
    }
  }

  async function testTelegram() {
    setTesting("telegram");
    setError("");
    setTelegramMessage("");

    try {
      setTelegramMessage(await testTelegramNotification());
    } catch (testError) {
      setError(errorMessage(testError));
    } finally {
      setTesting(null);
    }
  }

  return (
    <>
      <PageHeader title="Paramètres" sidebarExpanded={sidebarExpanded} />
      <section className="px-4 pb-6 pt-[44px] sm:px-6 md:px-8 md:pb-8 md:pt-[68px]">
        {error ? (
          <p
            role="alert"
            className="mt-4 rounded-lg border border-[#303030] bg-[#101010] p-3 text-sm text-white"
          >
            {error}
          </p>
        ) : null}

        {loading ? (
          <p role="status" className="mt-6 text-sm text-[#999999]">
            Chargement des paramètres...
          </p>
        ) : settings ? (
          <div className="mx-auto mt-7 max-w-4xl space-y-8">
            <section aria-labelledby="settings-ai-heading">
              <header className="mb-4 border-b border-[#202020] pb-3">
                <h2
                  id="settings-ai-heading"
                  className="text-base font-semibold text-white"
                >
                  Intelligence artificielle
                </h2>
                <p className="mt-1 text-sm text-[#888888]">
                  Choisissez le fournisseur et les paramètres de l'assistant.
                </p>
              </header>
              <AISettings
                value={settings.ai}
                status={aiStatus(settings.ai)}
                message={aiMessage}
                saving={saving === "ai"}
                testing={testing === "ai"}
                onChange={updateAi}
                onSave={saveAi}
                onTest={testAi}
              />
            </section>

            <section aria-labelledby="settings-notifications-heading">
              <header className="mb-4 border-b border-[#202020] pb-3">
                <h2
                  id="settings-notifications-heading"
                  className="text-base font-semibold text-white"
                >
                  Notifications
                </h2>
                <p className="mt-1 text-sm text-[#888888]">
                  Configurez les canaux utilisés pour transmettre les alertes.
                </p>
              </header>
              <div className="flex flex-col gap-3">
                <EmailSettings
                  value={settings.email}
                  status={emailStatus(settings.email)}
                  message={emailMessage}
                  saving={saving === "email"}
                  testing={testing === "email"}
                  onChange={updateEmail}
                  onSave={saveEmail}
                  onTest={testEmail}
                />
                <TelegramSettings
                  value={settings.telegram}
                  status={telegramStatus(settings.telegram)}
                  message={telegramMessage}
                  saving={saving === "telegram"}
                  testing={testing === "telegram"}
                  onChange={updateTelegram}
                  onSave={saveTelegram}
                  onTest={testTelegram}
                />
              </div>
            </section>
          </div>
        ) : (
          <div className="mt-6">
            <p className="text-sm text-[#999999]">
              Impossible de charger les paramètres depuis le serveur.
            </p>
            <button
              type="button"
              onClick={retryLoading}
              className="mt-3 rounded-full border border-[#303030] bg-[#1a1a1a] px-4 py-2 text-sm text-white hover:bg-[#242424]"
            >
              Réessayer
            </button>
          </div>
        )}
      </section>
    </>
  );
}
