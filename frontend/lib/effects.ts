/**
 * Efeitos da partida ao vivo. A primeira visita segue o sistema; depois vale a
 * escolha da pessoa, porque quem desligou as animações do Windows ainda pode
 * querer as do FF15.
 */
const KEY = "ff15_effects";
export const EFFECTS_EVENT = "ff15-effects";

type Storage = Pick<globalThis.Storage, "getItem" | "setItem">;

export function readEffects(storage: Storage | null, prefersReduced: boolean): boolean {
  try {
    const saved = storage?.getItem(KEY);
    if (saved === "on" || saved === "off") return saved === "on";
  } catch {
    // Armazenamento bloqueado: vale a preferência do sistema.
  }
  return !prefersReduced;
}

export function saveEffects(storage: Storage | null, on: boolean): void {
  try {
    storage?.setItem(KEY, on ? "on" : "off");
  } catch {
    // Sem armazenamento, a escolha vale até fechar a página.
  }
  if (typeof window !== "undefined") window.dispatchEvent(new Event(EFFECTS_EVENT));
}
