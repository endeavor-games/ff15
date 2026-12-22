"use client";

import { useCallback, useSyncExternalStore } from "react";
import { EFFECTS_EVENT, readEffects, saveEffects } from "@/lib/effects";

const read = () => readEffects(window.localStorage, matchMedia("(prefers-reduced-motion: reduce)").matches);

function subscribe(onChange: () => void) {
  window.addEventListener(EFFECTS_EVENT, onChange);
  window.addEventListener("storage", onChange);
  return () => {
    window.removeEventListener(EFFECTS_EVENT, onChange);
    window.removeEventListener("storage", onChange);
  };
}

/**
 * Chave "Reduzir efeitos" do site inteiro: lê, grava e acompanha as outras telas e abas.
 * No servidor e na hidratação vale false: animação de montagem não roda contra a escolha
 * da pessoa; só depois de ler o valor real é que `on` pode virar true.
 */
export function useEffectsOn(): [boolean, (on: boolean) => void] {
  const on = useSyncExternalStore(subscribe, read, () => false);
  const set = useCallback((value: boolean) => saveEffects(window.localStorage, value), []);
  return [on, set];
}
