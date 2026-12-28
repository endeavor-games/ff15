"use client";

import { useT } from "@/components/I18n";
import { useEffectsOn } from "@/components/useEffectsOn";

export default function EffectsToggle() {
  const t = useT();
  const [on, set] = useEffectsOn();
  return (
    <button type="button" className="text-link" onClick={() => set(!on)}>
      {on ? t.common.reduceEffects : t.common.enableEffects}
    </button>
  );
}
