import { Send, X } from "lucide-react";
import { useState } from "react";
import { answerQuestion } from "../assistant";
import type { Alert } from "../types/alert";

type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  text: string;
};

type AssistantProps = {
  alerts: Alert[];
  alertId: string | null;
  onSelectAlert: (id: string | null) => void;
  onClose: () => void;
};

export function Assistant({
  alerts,
  alertId,
  onSelectAlert,
  onClose,
}: AssistantProps) {
  const selectedAlert = alerts.find((alert) => alert.id === alertId);
  const discussionAlerts = selectedAlert ? [selectedAlert] : alerts;
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      text: selectedAlert
        ? `Je peux répondre à tes questions sur l'alerte « ${selectedAlert.title} ».`
        : alerts.length > 0
          ? "Je peux répondre à tes questions sur toutes les alertes actives."
          : "Il n'y a aucune alerte active pour le moment.",
    },
  ]);
  const [draft, setDraft] = useState("");

  function sendMessage() {
    const question = draft.trim();
    if (question === "") {
      return;
    }

    const reply = answerQuestion(question, discussionAlerts);

    setMessages((current) => [
      ...current,
      { id: `user-${current.length}`, role: "user", text: question },
      { id: `assistant-${current.length}`, role: "assistant", text: reply },
    ]);
    setDraft("");
  }

  return (
    <aside className="fixed right-3 bottom-3 z-30 flex h-[calc(100dvh-1.5rem)] max-h-[480px] w-[calc(100%-1.5rem)] max-w-[360px] flex-col overflow-hidden rounded-2xl border border-[#303030] bg-[#101010] shadow-lg sm:right-4 sm:bottom-4 sm:h-[calc(100dvh-2rem)] sm:w-[calc(100%-2rem)]">
      <header className="flex items-start justify-between gap-3 border-b border-[#303030] px-4 py-4">
        <div>
          <h2 className="text-base font-semibold text-white">Assistant IA</h2>
          <p className="mt-1 text-xs text-[#999999]">
            Discute des alertes actives de ton serveur.
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg border border-[#303030] p-1.5 text-[#999999] hover:text-white"
          aria-label="Fermer l'assistant"
        >
          <X size={16} />
        </button>
      </header>

      <div className="border-b border-[#303030] px-4 py-3">
        <label className="block">
          <span className="mb-1.5 block text-xs text-[#999999]">
            Contexte de la discussion
          </span>
          <select
            value={selectedAlert?.id ?? "all"}
            onChange={(event) =>
              onSelectAlert(event.target.value === "all" ? null : event.target.value)
            }
            className="h-10 w-full rounded-lg border border-[#303030] bg-[#080808] px-3 text-sm text-white outline-none scheme-dark"
          >
            <option value="all">Toutes les alertes actives</option>
            {alerts.map((alert) => (
              <option key={alert.id} value={alert.id}>
                {alert.priority} — {alert.title}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto px-4 py-4">
        {messages.map((message) => (
          <p
            key={message.id}
            className={`max-w-[90%] whitespace-pre-line rounded-xl px-3 py-2 text-sm leading-relaxed ${
              message.role === "user"
                ? "ml-auto bg-[#2a2a2a] text-white"
                : "border border-[#303030] text-[#dddddd]"
            }`}
          >
            {message.text}
          </p>
        ))}
      </div>

      <form
        className="flex items-center gap-2 border-t border-[#303030] p-3"
        onSubmit={(event) => {
          event.preventDefault();
          sendMessage();
        }}
      >
        <input
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Écris ta question..."
          className="h-10 flex-1 rounded-full border border-[#303030] bg-[#080808] px-4 text-sm text-white outline-none placeholder:text-[#999999]"
        />
        <button
          type="submit"
          className="flex h-10 w-10 items-center justify-center rounded-full border border-[#303030] bg-[#1a1a1a] text-white hover:bg-[#242424]"
          aria-label="Envoyer"
        >
          <Send size={16} />
        </button>
      </form>
    </aside>
  );
}
