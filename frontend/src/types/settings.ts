export type AiProvider =
  | "OpenAI"
  | "Anthropic"
  | "Google"
  | "Mistral"
  | "Ollama";

export type AiSettings = {
  enabled: boolean;
  provider: AiProvider;
  model: string;
  apiKey: string;
  apiKeyConfigured: boolean;
  temperature: number;
};

export type EmailSettings = {
  enabled: boolean;
  address: string;
  smtpHost: string;
  smtpPort: string;
  smtpUser: string;
  smtpPassword: string;
  smtpPasswordConfigured: boolean;
};

export type TelegramSettings = {
  enabled: boolean;
  botToken: string;
  botTokenConfigured: boolean;
  chatId: string;
};

export type AppSettings = {
  ai: AiSettings;
  email: EmailSettings;
  telegram: TelegramSettings;
};

export const defaultSettings: AppSettings = {
  ai: {
    enabled: false,
    provider: "OpenAI",
    model: "gpt-4o",
    apiKey: "",
    apiKeyConfigured: false,
    temperature: 0.2,
  },
  email: {
    enabled: false,
    address: "",
    smtpHost: "",
    smtpPort: "587",
    smtpUser: "",
    smtpPassword: "",
    smtpPasswordConfigured: false,
  },
  telegram: {
    enabled: false,
    botToken: "",
    botTokenConfigured: false,
    chatId: "",
  },
};
