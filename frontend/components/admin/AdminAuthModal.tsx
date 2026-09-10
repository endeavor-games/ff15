"use client";

import { useState } from "react";
import { adminApi } from "@/lib/api";

interface AdminAuthModalProps {
  onSuccess: (token: string) => void;
}

export function AdminAuthModal({ onSuccess }: AdminAuthModalProps) {
  const [tokenInput, setTokenInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tokenInput.trim()) {
      setError("Por favor, informe a chave de acesso.");
      return;
    }

    setLoading(true);
    setError(null);
    try {
      await adminApi.getRarities(tokenInput.trim());
      localStorage.setItem("ff15_admin_token", tokenInput.trim());
      onSuccess(tokenInput.trim());
    } catch {
      setError("Chave administrativa inválida. Acesso negado.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
      <div className="w-full max-w-md bg-lol-stone-900 border-2 border-lol-gold-500/60 rounded-lg p-6 sm:p-8 shadow-[0_0_30px_rgba(200,170,110,0.2)] relative">
        <div className="text-center space-y-2 mb-6">
          <div className="w-12 h-12 rounded-full bg-lol-gold-500/10 border border-lol-gold-500/30 flex items-center justify-center mx-auto text-xl text-lol-gold-300">
            🛡️
          </div>
          <h2 className="text-xl font-cinzel font-bold text-lol-gold-100 tracking-wider">
            Console Administrativo
          </h2>
          <p className="text-xs text-lol-stone-300">
            Insira sua chave secreta para acessar as ferramentas de balanceamento e dados.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-mono uppercase text-lol-stone-300 mb-1.5">
              Chave de Acesso (ADMIN_TOKEN)
            </label>
            <input
              type="password"
              placeholder="Cole a chave administrativa"
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded bg-lol-stone-950 border border-lol-stone-700 text-lol-gold-100 placeholder-lol-stone-500 text-sm focus:outline-none focus:border-lol-gold-400 font-mono transition-colors"
              autoFocus
            />
          </div>

          {error && (
            <div className="p-2.5 rounded bg-red-950/50 border border-red-500/40 text-red-300 text-xs text-center font-medium">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded bg-gradient-to-b from-lol-gold-500 to-lol-gold-600 text-lol-stone-950 font-cinzel font-bold text-sm tracking-wider hover:brightness-110 disabled:opacity-50 transition-all cursor-pointer"
          >
            {loading ? "Validando Acesso..." : "Desbloquear Console"}
          </button>

          <p className="text-[11px] text-lol-stone-400 text-center">
            Definida via <code className="text-lol-gold-400">ADMIN_TOKEN</code> no ambiente do servidor.
          </p>
        </form>
      </div>
    </div>
  );
}
