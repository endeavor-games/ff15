"use client";

import { useEffectsOn } from "@/components/useEffectsOn";

export default function EffectsToggle() {
  const [on, set] = useEffectsOn();
  return (
    <button type="button" className="text-link" onClick={() => set(!on)}>
      {on ? "Reduzir efeitos" : "Ligar efeitos"}
    </button>
  );
}
