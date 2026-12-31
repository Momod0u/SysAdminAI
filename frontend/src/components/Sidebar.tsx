import { ChevronLeft, ChevronRight, Gauge, Home, Menu, Settings, X } from "lucide-react";
import { useState } from "react";
import { ServerStatus } from "./ServerStatus";

export type AppPage = "overview" | "resources" | "settings";

const navigation: { id: AppPage; label: string; icon: typeof Home }[] = [
  { id: "overview", label: "Vue d'ensemble", icon: Home },
  { id: "resources", label: "Ressources", icon: Gauge },
  { id: "settings", label: "Paramètres", icon: Settings },
];

type SidebarProps = {
  page: AppPage;
  onChange: (page: AppPage) => void;
  expanded: boolean;
  onToggle: () => void;
};

type NavigationProps = {
  page: AppPage;
  expanded: boolean;
  onChange: (page: AppPage) => void;
};

function Navigation({ page, expanded, onChange }: NavigationProps) {
  return (
    <nav aria-label="Navigation principale" className="flex flex-col gap-2">
      {navigation.map((item) => {
        const Icon = item.icon;
        const active = page === item.id;

        return (
          <button
            key={item.id}
            type="button"
            onClick={() => onChange(item.id)}
            className={`flex w-full items-center rounded-xl py-2.5 text-sm ${
              expanded ? "gap-3 px-3" : "justify-center px-0"
            } ${active ? "bg-[#1a1a1a] text-white" : "text-[#999999] hover:bg-[#101010] hover:text-white"}`}
            aria-current={active ? "page" : undefined}
            aria-label={!expanded ? item.label : undefined}
            title={!expanded ? item.label : undefined}
          >
            <Icon size={20} />
            {expanded ? <span>{item.label}</span> : null}
          </button>
        );
      })}
    </nav>
  );
}

export function Sidebar({
  page,
  onChange,
  expanded,
  onToggle,
}: SidebarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  function navigate(pageToOpen: AppPage) {
    onChange(pageToOpen);
    setMobileOpen(false);
  }

  return (
    <>
      <header className="fixed inset-x-0 top-0 z-20 flex h-16 items-center justify-between border-b border-[#1d1d1d] bg-[#080808] px-4 md:hidden">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Ouvrir le menu"
            aria-expanded={mobileOpen}
            aria-controls="nodex-mobile-menu"
            className="rounded-lg p-2 text-[#999999] hover:bg-[#101010] hover:text-white"
          >
            <Menu size={20} />
          </button>
          <span className="text-base font-semibold text-white">Nodex</span>
        </div>
        <ServerStatus compact />
      </header>

      <aside
        aria-label="Navigation principale"
        className={`fixed inset-y-0 left-0 z-10 hidden flex-col justify-between border-r border-[#1d1d1d] bg-[#080808] py-6 transition-[width] duration-200 md:flex ${
          expanded ? "w-[220px] px-4" : "w-16 items-center px-2"
        }`}
      >
        <div className={`flex w-full flex-col ${expanded ? "gap-6" : "items-center gap-5"}`}>
          <div
            className={`flex items-center ${
              expanded ? "justify-between" : "flex-col gap-3"
            }`}
          >
            {expanded ? (
              <span className="text-lg font-semibold tracking-tight text-white">
                Nodex
              </span>
            ) : (
              <span className="text-lg font-semibold text-white" aria-label="Nodex">
                S
              </span>
            )}
            <button
              type="button"
              onClick={onToggle}
              aria-label={expanded ? "Replier le menu" : "Déployer le menu"}
              aria-expanded={expanded}
              className="rounded-lg p-2 text-[#999999] hover:bg-[#101010] hover:text-white"
            >
              {expanded ? <ChevronLeft size={18} /> : <ChevronRight size={18} />}
            </button>
          </div>
          <Navigation page={page} expanded={expanded} onChange={onChange} />
        </div>

        <ServerStatus compact={!expanded} />
      </aside>

      {mobileOpen ? (
        <>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            aria-label="Fermer le menu"
            className="fixed inset-0 z-30 bg-black/60 md:hidden"
          />
          <aside
            id="nodex-mobile-menu"
            aria-label="Menu de navigation"
            className="fixed inset-y-0 left-0 z-40 flex w-[260px] flex-col border-r border-[#1d1d1d] bg-[#080808] px-4 py-6 md:hidden"
          >
            <div className="mb-8 flex items-center justify-between">
              <span className="text-lg font-semibold tracking-tight text-white">
                Nodex
              </span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Fermer le menu"
                className="rounded-lg p-2 text-[#999999] hover:bg-[#101010] hover:text-white"
              >
                <X size={18} />
              </button>
            </div>
            <Navigation page={page} expanded onChange={navigate} />
            <div className="mt-auto">
              <ServerStatus />
            </div>
          </aside>
        </>
      ) : null}
    </>
  );
}
