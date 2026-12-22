/** Cálculos de movimento das telas, sem React nem DOM (exceto `play`, que recebe o elemento). */

export const DEAL_STEP = 90;

/** Atraso de entrada da carta `index`: uma depois da outra. */
export const dealDelay = (index: number): number => index * DEAL_STEP;

/** Contagem de 0 até `value`, desacelerando no fim (ease-out cúbico). */
export function countUp(value: number, elapsedMs: number, durationMs = 600): number {
  if (elapsedMs <= 0) return 0;
  if (elapsedMs >= durationMs) return value;
  const rest = 1 - elapsedMs / durationMs;
  return Math.round(value * (1 - rest ** 3));
}

/** Quantas linhas cada id andou entre as duas ordens (positivo = desceu). Quem ficou parado não entra. */
export function shifts(before: string[], after: string[]): Record<string, number> {
  const out: Record<string, number> = {};
  after.forEach((id, i) => {
    const from = before.indexOf(id);
    if (from !== -1 && from !== i) out[id] = i - from;
  });
  return out;
}

/** Anima o elemento; sem efeitos (ou sem elemento) termina na hora, sem chamar `animate`. */
export async function play(
  el: Pick<Element, "animate"> | null,
  frames: Keyframe[],
  opts: KeyframeAnimationOptions,
  on: boolean,
): Promise<void> {
  if (!on || !el) return;
  try {
    await el.animate(frames, { fill: "both", ...opts }).finished;
  } catch {
    // Animação cancelada rejeita a promessa: não é erro.
  }
}
