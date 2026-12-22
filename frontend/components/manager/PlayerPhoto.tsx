"use client";

import { useState, type CSSProperties } from "react";
import { ANONYMOUS, photoBox, photoFor } from "@/lib/photos";

interface PlayerPhotoProps {
  handle: string;
  /** Cor da luz atrás do jogador sem foto. */
  glow: string;
  shape: "card" | "round";
  className?: string;
}

export function PlayerPhoto({ handle, glow, shape, className }: PlayerPhotoProps) {
  // Foto que não carrega vira a do jogador anônimo.
  const [broken, setBroken] = useState(false);
  const photo = broken ? ANONYMOUS : photoFor(handle);
  const anonymous = photo === ANONYMOUS;
  // Na carta o rosto fica à direita, longe da nota; no círculo do mapa, no centro.
  const [zoom, x, y] = shape === "card" ? [100, 62, anonymous ? 36 : 33] : [190, 50, 50];
  const layer = (background: string): CSSProperties => ({
    position: "absolute",
    inset: 0,
    mixBlendMode: "multiply",
    background,
  });

  return (
    <span className={className} style={{ overflow: "hidden", isolation: "isolate", containerType: "size", background: "#060d16" }}>
      {/* eslint-disable-next-line @next/next/no-img-element -- já em WebP e cortada por porcentagem */}
      <img
        src={photo.src}
        alt=""
        onError={() => setBroken(true)}
        style={{
          position: "absolute",
          maxWidth: "none",
          ...photoBox(photo, zoom, x, y),
        }}
      />
      {anonymous && shape === "round" && <i style={layer(glow)} />}
      {anonymous && shape === "card" && (
        <>
          <i style={layer(`radial-gradient(ellipse 62% 46% at ${x + 4}% 44%, ${glow} 40%, #05080d 115%)`)} />
          <i style={layer(`linear-gradient(90deg, #0b1017 ${x - 34}%, #fff ${x + 6}%)`)} />
        </>
      )}
    </span>
  );
}
