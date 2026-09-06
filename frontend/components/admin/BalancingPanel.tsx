"use client";

import { useCallback, useEffect, useState } from "react";
import {
  adminApi,
  RarityConfig,
  RatingV2ConfigData,
} from "@/lib/api";
import { DistributionBar } from "./DistributionBar";

interface BalancingPanelProps {
  token: string;
}

export function BalancingPanel({ token }: BalancingPanelProps) {
  const [difficulty, setDifficulty] = useState<"normal" | "challenger">("normal");
  const [rarities, setRarities] = useState<{ normal: RarityConfig; challenger: RarityConfig } | null>(null);
  const [ratingConfig, setRatingConfig] = useState<RatingV2ConfigData | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [recomputingCards, setRecomputingCards] = useState(false);
  const [recomputingRatings, setRecomputingRatings] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; message: string } | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [rData, rateData] = await Promise.all([
        adminApi.getRarities(token),
        adminApi.getRatingConfig(token),
      ]);
      setRarities(rData);
      setRatingConfig(rateData);
    } catch {
      setFeedback({ type: "error", message: "Falha ao carregar configurações do servidor." });
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    loadData();
  }, [loadData]);


  const handleWeightChange = (key: keyof RarityConfig, val: number) => {
    if (!rarities) return;
    setRarities({
      ...rarities,
      [difficulty]: {
        ...rarities[difficulty],
        [key]: Math.max(0, val),
      },
    });
  };

  const handleRatingChange = (key: keyof RatingV2ConfigData, val: number) => {
    if (!ratingConfig) return;
    setRatingConfig({
      ...ratingConfig,
      [key]: val,
    });
  };

  const handleSave = async () => {
    if (!rarities || !ratingConfig) return;
    setSaving(true);
    setFeedback(null);
    try {
      await Promise.all([
        adminApi.updateRarity(difficulty, rarities[difficulty], token),
        adminApi.updateRatingConfig(ratingConfig, token),
      ]);
      setFeedback({
        type: "success",
        message: "Configurações de balanceamento salvas com sucesso no banco de dados!",
      });
    } catch {
      setFeedback({ type: "error", message: "Erro ao salvar alterações." });
    } finally {
      setSaving(false);
    }
  };

  const handleReset = async () => {
    if (!confirm("Tem certeza que deseja restaurar as configurações padrão de fábrica?")) return;
    setSaving(true);
    setFeedback(null);
    try {
      const res = await adminApi.resetConfig(token);
      await loadData();
      setFeedback({ type: "success", message: res.message });
    } catch {
      setFeedback({ type: "error", message: "Erro ao restaurar configurações." });
    } finally {
      setSaving(false);
    }
  };

  const handleRecomputeCards = async () => {
    setRecomputingCards(true);
    setFeedback(null);
    try {
      const res = await adminApi.recomputeCards(token);
      setFeedback({
        type: "success",
        message: `Sucesso: ${res.recomputed} cartas recalculadas no banco em ${res.duration_ms}ms!`,
      });
    } catch {
      setFeedback({ type: "error", message: "Falha ao recomputar cartas." });
    } finally {
      setRecomputingCards(false);
    }
  };

  const handleRecomputeRatings = async () => {
    setRecomputingRatings(true);
    setFeedback(null);
    try {
      const res = await adminApi.recomputeRatings(token);
      setFeedback({
        type: "success",
        message: `Sucesso: ${res.recomputed} times recalculados no banco em ${res.duration_ms}ms!`,
      });
    } catch {
      setFeedback({ type: "error", message: "Falha ao recomputar times." });
    } finally {
      setRecomputingRatings(false);
    }
  };

  if (loading || !rarities || !ratingConfig) {
    return (
      <div className="p-12 text-center text-sm font-cinzel text-lol-gold-300 animate-pulse">
        Carregando parâmetros de balanceamento do banco de dados...
      </div>
    );
  }

  const currentWeights = rarities[difficulty];

  return (
    <div className="space-y-8">
      {/* Toast Feedback */}
      {feedback && (
        <div
          className={`p-4 rounded-lg border text-sm flex justify-between items-center ${
            feedback.type === "success"
              ? "bg-emerald-950/60 border-emerald-500/50 text-emerald-300"
              : "bg-red-950/60 border-red-500/50 text-red-300"
          }`}
        >
          <span>{feedback.message}</span>
          <button
            onClick={() => setFeedback(null)}
            className="text-xs uppercase font-bold tracking-wider opacity-70 hover:opacity-100 ml-4 cursor-pointer"
          >
            Fechar
          </button>
        </div>
      )}

      {/* Bloco 1: Curva de Raridade do Draft */}
      <div className="bg-lol-stone-900/80 border border-lol-gold-500/30 rounded-lg p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-lol-gold-500/20 pb-4">
          <div>
            <h2 className="text-xl font-cinzel font-bold text-lol-gold-100">
              Curva de Raridade do Draft (6 Faixas de Elo)
            </h2>
            <p className="text-xs text-lol-stone-300 mt-0.5">
              Pesos relativos persistidos na tabela <code className="text-lol-gold-400">draft_rarity_configs</code>
            </p>
          </div>

          {/* Alternador de Dificuldade */}
          <div className="flex gap-1.5 p-1 bg-lol-stone-950 border border-lol-stone-700 rounded-lg">
            <button
              onClick={() => setDifficulty("normal")}
              className={`px-4 py-1.5 rounded text-xs font-cinzel font-bold tracking-wider transition-all cursor-pointer ${
                difficulty === "normal"
                  ? "bg-lol-gold-500 text-lol-stone-950 shadow-[0_0_10px_rgba(200,170,110,0.3)]"
                  : "text-lol-stone-400 hover:text-lol-gold-200"
              }`}
            >
              Normal
            </button>
            <button
              onClick={() => setDifficulty("challenger")}
              className={`px-4 py-1.5 rounded text-xs font-cinzel font-bold tracking-wider transition-all cursor-pointer ${
                difficulty === "challenger"
                  ? "bg-lol-gold-500 text-lol-stone-950 shadow-[0_0_10px_rgba(200,170,110,0.3)]"
                  : "text-lol-stone-400 hover:text-lol-gold-200"
              }`}
            >
              Desafiante (Blind)
            </button>
          </div>
        </div>

        {/* Grade dos 6 Tiers */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {/* Horrível */}
          <div className="p-3 bg-lol-stone-950/70 border border-stone-700 rounded-lg text-center space-y-1">
            <div className="text-xs font-cinzel font-bold text-stone-400 uppercase">Horrível</div>
            <div className="text-[10px] text-stone-500">0.0 - 39.9 OVR</div>
            <input
              type="number"
              step="0.5"
              min="0"
              value={currentWeights.weight_horrivel}
              onChange={(e) => handleWeightChange("weight_horrivel", parseFloat(e.target.value) || 0)}
              className="w-full text-center px-2 py-1 bg-lol-stone-900 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold text-sm"
            />
          </div>

          {/* Ruim */}
          <div className="p-3 bg-lol-stone-950/70 border border-amber-800/40 rounded-lg text-center space-y-1">
            <div className="text-xs font-cinzel font-bold text-amber-600 uppercase">Ruim</div>
            <div className="text-[10px] text-stone-500">40.0 - 59.9 OVR</div>
            <input
              type="number"
              step="0.5"
              min="0"
              value={currentWeights.weight_ruim}
              onChange={(e) => handleWeightChange("weight_ruim", parseFloat(e.target.value) || 0)}
              className="w-full text-center px-2 py-1 bg-lol-stone-900 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold text-sm"
            />
          </div>

          {/* Mediano */}
          <div className="p-3 bg-lol-stone-950/70 border border-emerald-800/40 rounded-lg text-center space-y-1">
            <div className="text-xs font-cinzel font-bold text-emerald-400 uppercase">Mediano</div>
            <div className="text-[10px] text-stone-500">60.0 - 69.9 OVR</div>
            <input
              type="number"
              step="0.5"
              min="0"
              value={currentWeights.weight_mediano}
              onChange={(e) => handleWeightChange("weight_mediano", parseFloat(e.target.value) || 0)}
              className="w-full text-center px-2 py-1 bg-lol-stone-900 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold text-sm"
            />
          </div>

          {/* Bom */}
          <div className="p-3 bg-lol-stone-950/70 border border-purple-800/40 rounded-lg text-center space-y-1">
            <div className="text-xs font-cinzel font-bold text-purple-400 uppercase">Bom</div>
            <div className="text-[10px] text-stone-500">70.0 - 79.9 OVR</div>
            <input
              type="number"
              step="0.5"
              min="0"
              value={currentWeights.weight_bom}
              onChange={(e) => handleWeightChange("weight_bom", parseFloat(e.target.value) || 0)}
              className="w-full text-center px-2 py-1 bg-lol-stone-900 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold text-sm"
            />
          </div>

          {/* Muito Bom */}
          <div className="p-3 bg-lol-stone-950/70 border border-rose-800/40 rounded-lg text-center space-y-1">
            <div className="text-xs font-cinzel font-bold text-rose-400 uppercase">Muito Bom</div>
            <div className="text-[10px] text-stone-500">80.0 - 89.9 OVR</div>
            <input
              type="number"
              step="0.5"
              min="0"
              value={currentWeights.weight_muito_bom}
              onChange={(e) => handleWeightChange("weight_muito_bom", parseFloat(e.target.value) || 0)}
              className="w-full text-center px-2 py-1 bg-lol-stone-900 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold text-sm"
            />
          </div>

          {/* Lendário */}
          <div className="p-3 bg-lol-stone-950/70 border border-amber-500/40 rounded-lg text-center space-y-1">
            <div className="text-xs font-cinzel font-bold text-amber-300 uppercase">Lendário</div>
            <div className="text-[10px] text-stone-500">90.0 - 100.0 OVR</div>
            <input
              type="number"
              step="0.5"
              min="0"
              value={currentWeights.weight_lendario}
              onChange={(e) => handleWeightChange("weight_lendario", parseFloat(e.target.value) || 0)}
              className="w-full text-center px-2 py-1 bg-lol-stone-900 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold text-sm"
            />
          </div>
        </div>

        {/* Visualizador de Probabilidade em Tempo Real */}
        <DistributionBar weights={currentWeights} />
      </div>

      {/* Bloco 2: Constantes do Rating V2 e Operações de Cache */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Constantes do Rating V2 */}
        <div className="bg-lol-stone-900/80 border border-lol-gold-500/30 rounded-lg p-6 space-y-4">
          <h3 className="text-lg font-cinzel font-bold text-lol-gold-100 border-b border-lol-gold-500/20 pb-2">
            Parâmetros do Motor Rating V2
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block text-lol-stone-400 mb-1">Âncora Central (OVR):</label>
              <input
                type="number"
                step="0.5"
                value={ratingConfig.anchor_ovr}
                onChange={(e) => handleRatingChange("anchor_ovr", parseFloat(e.target.value) || 0)}
                className="w-full px-2.5 py-1.5 bg-lol-stone-950 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold"
              />
            </div>
            <div>
              <label className="block text-lol-stone-400 mb-1">Escala de Dispersão:</label>
              <input
                type="number"
                step="1"
                value={ratingConfig.spread_scale}
                onChange={(e) => handleRatingChange("spread_scale", parseFloat(e.target.value) || 0)}
                className="w-full px-2.5 py-1.5 bg-lol-stone-950 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold"
              />
            </div>
            <div>
              <label className="block text-lol-stone-400 mb-1">Multiplicador LCK:</label>
              <input
                type="number"
                step="0.01"
                value={ratingConfig.lck_multiplier}
                onChange={(e) => handleRatingChange("lck_multiplier", parseFloat(e.target.value) || 0)}
                className="w-full px-2.5 py-1.5 bg-lol-stone-950 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold"
              />
            </div>
            <div>
              <label className="block text-lol-stone-400 mb-1">Multiplicador LPL:</label>
              <input
                type="number"
                step="0.01"
                value={ratingConfig.lpl_multiplier}
                onChange={(e) => handleRatingChange("lpl_multiplier", parseFloat(e.target.value) || 0)}
                className="w-full px-2.5 py-1.5 bg-lol-stone-950 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold"
              />
            </div>
            <div>
              <label className="block text-lol-stone-400 mb-1">Multiplicador LEC / LCS:</label>
              <input
                type="number"
                step="0.01"
                value={ratingConfig.lec_multiplier}
                onChange={(e) => {
                  const v = parseFloat(e.target.value) || 0;
                  handleRatingChange("lec_multiplier", v);
                  handleRatingChange("lcs_multiplier", v);
                }}
                className="w-full px-2.5 py-1.5 bg-lol-stone-950 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold"
              />
            </div>
            <div>
              <label className="block text-lol-stone-400 mb-1">Bônus Máximo de Títulos:</label>
              <input
                type="number"
                step="0.1"
                value={ratingConfig.max_accolade_bonus}
                onChange={(e) => handleRatingChange("max_accolade_bonus", parseFloat(e.target.value) || 0)}
                className="w-full px-2.5 py-1.5 bg-lol-stone-950 border border-stone-700 rounded text-lol-gold-100 font-mono font-bold"
              />
            </div>
          </div>
        </div>

        {/* Ações de Recomputação e Caches */}
        <div className="bg-lol-stone-900/80 border border-lol-gold-500/30 rounded-lg p-6 flex flex-col justify-between space-y-4">
          <div className="space-y-3">
            <h3 className="text-lg font-cinzel font-bold text-lol-gold-100 border-b border-lol-gold-500/20 pb-2">
              Sincronização de Caches no Banco
            </h3>
            <p className="text-xs text-lol-stone-300">
              Após alterar parâmetros de rating, dispare a recomputação rápida dos registros cacheados no PostgreSQL:
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
              <button
                onClick={handleRecomputeCards}
                disabled={recomputingCards}
                className="p-3 rounded border border-lol-gold-500/30 bg-lol-stone-950 hover:border-lol-gold-400 text-left transition-all disabled:opacity-50 cursor-pointer"
              >
                <div className="text-xs font-cinzel font-bold text-lol-gold-200 flex items-center gap-1.5">
                  <span>🔄</span> {recomputingCards ? "Recomputando..." : "Recomputar Cartas"}
                </div>
                <div className="text-[10px] text-lol-stone-400 mt-1">
                  750 cartas no banco (~1.5s)
                </div>
              </button>

              <button
                onClick={handleRecomputeRatings}
                disabled={recomputingRatings}
                className="p-3 rounded border border-lol-gold-500/30 bg-lol-stone-950 hover:border-lol-gold-400 text-left transition-all disabled:opacity-50 cursor-pointer"
              >
                <div className="text-xs font-cinzel font-bold text-lol-gold-200 flex items-center gap-1.5">
                  <span>🔄</span> {recomputingRatings ? "Recomputando..." : "Recomputar Times"}
                </div>
                <div className="text-[10px] text-lol-stone-400 mt-1">
                  150 times no banco (~0.5s)
                </div>
              </button>
            </div>
          </div>

          {/* Botões de Ação Final */}
          <div className="flex justify-end gap-3 pt-4 border-t border-lol-gold-500/20">
            <button
              onClick={handleReset}
              disabled={saving}
              className="px-4 py-2 rounded border border-stone-700 bg-lol-stone-950 text-xs font-cinzel font-bold text-stone-400 hover:text-lol-gold-200 transition-colors cursor-pointer"
            >
              Restaurar Padrões
            </button>
            <button
              onClick={handleSave}
              disabled={saving}
              className="px-6 py-2 rounded bg-gradient-to-b from-lol-gold-500 to-lol-gold-600 text-lol-stone-950 text-xs font-cinzel font-bold tracking-wider hover:brightness-110 shadow-[0_0_15px_rgba(200,170,110,0.3)] transition-all cursor-pointer disabled:opacity-50"
            >
              {saving ? "Salvando..." : "Salvar Alterações"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
