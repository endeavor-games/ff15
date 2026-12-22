"use client";

import { useCallback, useSyncExternalStore } from "react";
import { EFFECTS_EVENT, readEffects, saveEffects } from "@/lib/effects";

// Escolha desta página: com o armazenamento bloqueado, só ela guarda o clique até fechar.
let memo: boolean | null = null;

const read = () => memo ?? readEffects(window.localStorage, matchMedia("(prefers-reduced-motion: reduce)").matches);

// Outra aba gravou: vale o que está salvo.
const fromOtherTab = (onChange: () => void) => () => {
  memo = null;
  onChange();
};

function subscribe(onChange: () => void) {
  const onStorage = fromOtherTab(onChange);
  window.addEventListener(EFFECTS_EVENT, onChange);
  window.addEventListener("storage", onStorage);
  return () => {
    window.removeEventListener(EFFECTS_EVENT, onChange);
    window.removeEventListener("storage", onStorage);
  };
}

/**
 * Chave "Reduzir efeitos" do site inteiro: lê, grava e acompanha as outras telas e abas.
 * No servidor e na hidratação vale false: animação de montagem não roda contra a escolha
 * da pessoa; só depois de ler o valor real é que `on` pode virar true.
 */
export function useEffectsOn(): [boolean, (on: boolean) => void] {
  const on = useSyncExternalStore(subscribe, read, () => false);
  const set = useCallback((value: boolean) => {
    memo = value;
    saveEffects(window.localStorage, value);
  }, []);
  return [on, set];
}
