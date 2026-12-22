"use client";

import { useCallback, useEffect, useState } from "react";
import { EFFECTS_EVENT, readEffects, saveEffects } from "@/lib/effects";

const read = () => readEffects(window.localStorage, matchMedia("(prefers-reduced-motion: reduce)").matches);

/** Chave "Reduzir efeitos" do site inteiro: lê, grava e acompanha as outras telas e abas. */
export function useEffectsOn(): [boolean, (on: boolean) => void] {
  const [on, setOn] = useState(true); // igual no servidor; a escolha real entra após montar
  useEffect(() => {
    const sync = () => setOn(read());
    sync();
    window.addEventListener(EFFECTS_EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(EFFECTS_EVENT, sync);
      window.removeEventListener("storage", sync);
    };
  }, []);
  const set = useCallback((value: boolean) => saveEffects(window.localStorage, value), []);
  return [on, set];
}
