"use client";

import { useEffect, useState } from "react";
import { AdminAuthModal } from "@/components/admin/AdminAuthModal";
import { BalancingPanel } from "@/components/admin/BalancingPanel";

type AdminTab = "balance" | "entities" | "operations";

export default function AdminPage() {
  const [token, setToken] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<AdminTab>("balance");
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem("ff15_admin_token");
    if (saved) {
      setToken(saved);
    }
    setHydrated(true);
  }, []);

  const handleLogout = () => {
    localStorage.removeItem("ff15_admin_token");
    setToken(null);
  };

  if (!hydrated) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="text-sm font-cinzel text-lol-gold-300 animate-pulse">
          Carregando Console Administrativo...
        </div>
      </div>
    );
  }

  if (!token) {
    return <AdminAuthModal onSuccess={(t) => setToken(t)} />;
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      {/* Barra de Topo do Console Admin */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-lol-stone-900/90 border border-lol-gold-500/30 p-4 sm:p-5 rounded-lg border-t-2 border-t-lol-gold-400">
        <div className="flex items-center gap-3">
          <span className="text-2xl">🛡️</span>
          <div>
            <h1 className="text-xl font-cinzel font-bold tracking-wider text-lol-gold-100 flex items-center gap-2">
              Console Administrativo
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-semibold">
                ● Conectado
              </span>
            </h1>
            <p className="text-xs text-lol-stone-400">
              Parametrização do motor de simulação, dados e governança do FF15
            </p>
          </div>
        </div>

        <button
          onClick={handleLogout}
          className="px-3.5 py-1.5 rounded border border-stone-700 bg-lol-stone-950 text-xs font-mono text-stone-400 hover:text-red-300 hover:border-red-500/50 transition-colors cursor-pointer"
        >
          Desconectar
        </button>
      </div>

      {/* Navegação de Abas Estilo LoL Client */}
      <div className="flex gap-2 border-b border-lol-gold-500/20 overflow-x-auto pb-px">
        <button
          onClick={() => setActiveTab("balance")}
          className={`px-5 py-2.5 text-xs font-cinzel font-bold tracking-wider rounded-t transition-all cursor-pointer flex items-center gap-2 ${
            activeTab === "balance"
              ? "text-lol-gold-100 bg-gradient-to-b from-lol-gold-500/20 to-transparent border-t-2 border-lol-gold-300 shadow-[0_0_15px_rgba(200,170,110,0.15)]"
              : "text-lol-stone-400 hover:text-lol-gold-200 hover:bg-lol-stone-800/40"
          }`}
        >
          <span>⚖️</span> Balanceamento & Draft
        </button>

        <button
          onClick={() => setActiveTab("entities")}
          className={`px-5 py-2.5 text-xs font-cinzel font-bold tracking-wider rounded-t transition-all cursor-pointer flex items-center gap-2 ${
            activeTab === "entities"
              ? "text-lol-gold-100 bg-gradient-to-b from-lol-gold-500/20 to-transparent border-t-2 border-lol-gold-300"
              : "text-lol-stone-400 hover:text-lol-gold-200 hover:bg-lol-stone-800/40"
          }`}
        >
          <span>👥</span> Jogadores & Times
          <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-lol-gold-500/20 text-lol-gold-400 border border-lol-gold-500/30">
            Sub-projeto 2
          </span>
        </button>

        <button
          onClick={() => setActiveTab("operations")}
          className={`px-5 py-2.5 text-xs font-cinzel font-bold tracking-wider rounded-t transition-all cursor-pointer flex items-center gap-2 ${
            activeTab === "operations"
              ? "text-lol-gold-100 bg-gradient-to-b from-lol-gold-500/20 to-transparent border-t-2 border-lol-gold-300"
              : "text-lol-stone-400 hover:text-lol-gold-200 hover:bg-lol-stone-800/40"
          }`}
        >
          <span>⚙️</span> Operações ETL & Logs
          <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-lol-gold-500/20 text-lol-gold-400 border border-lol-gold-500/30">
            Sub-projeto 3
          </span>
        </button>
      </div>

      {/* Conteúdo da Aba Ativa */}
      {activeTab === "balance" && <BalancingPanel token={token} />}

      {activeTab === "entities" && (
        <div className="bg-lol-stone-900/60 border border-lol-gold-500/20 rounded-lg p-12 text-center space-y-4">
          <div className="text-4xl">👥</div>
          <h2 className="text-xl font-cinzel font-bold text-lol-gold-100">
            Gestão e Edição de Entidades
          </h2>
          <p className="text-xs text-lol-stone-300 max-w-md mx-auto">
            Este módulo permitirá listar, filtrar, buscar e editar cadastros de atletas, escalações de times e temporadas competitivas.
          </p>
          <div className="inline-block px-3 py-1 rounded bg-lol-gold-500/10 border border-lol-gold-500/30 text-lol-gold-300 text-xs font-mono">
            Planejado para o Sub-projeto 2
          </div>
        </div>
      )}

      {activeTab === "operations" && (
        <div className="bg-lol-stone-900/60 border border-lol-gold-500/20 rounded-lg p-12 text-center space-y-4">
          <div className="text-4xl">⚙️</div>
          <h2 className="text-xl font-cinzel font-bold text-lol-gold-100">
            Operações de ETL e Seed
          </h2>
          <p className="text-xs text-lol-stone-300 max-w-md mx-auto">
            Este módulo permitirá disparar pipelines de ingestão de dados (Leaguepedia Cargo, Oracle&apos;s Elixir e Riot SoloQ) e inspecionar logs de execução em tempo real.
          </p>
          <div className="inline-block px-3 py-1 rounded bg-lol-gold-500/10 border border-lol-gold-500/30 text-lol-gold-300 text-xs font-mono">
            Planejado para o Sub-projeto 3
          </div>
        </div>
      )}
    </div>
  );
}
