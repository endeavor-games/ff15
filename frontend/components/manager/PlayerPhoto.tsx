"use client";

import { useState, type CSSProperties } from "react";
import { ANONYMOUS, photoFor } from "@/lib/photos";

interface PlayerPhotoProps {
  handle: string;
  /** Cor da luz atrás do jogador sem foto. */
  glow: string;
  shape: "card" | "round";
  className?: string;
}

/** Posição da imagem, em %, para o rosto cair em `target` sem deixar borda vazia. */
const place = (face: number, size: number, target: number) =>
  Math.min(0, Math.max(100 - size, target - face * size));

export function PlayerPhoto({ handle, glow, shape, className }: PlayerPhotoProps) {
  // Foto que não carrega vira a do jogador anônimo.
  const [broken, setBroken] = useState(false);
  const photo = broken ? ANONYMOUS : photoFor(handle);
  const anonymous = photo === ANONYMOUS;
  // Na carta o rosto fica à direita, longe da nota; no círculo do mapa, no centro.
  const [height, width, x, y] =
    shape === "card"
      ? [photo.zoom * 100, photo.zoom * 150 * photo.ratio, 62, anonymous ? 36 : 33]
      : [photo.zoom * 190, photo.zoom * 190 * photo.ratio, 50, 50];
  const layer = (background: string): CSSProperties => ({
    position: "absolute",
    inset: 0,
    mixBlendMode: "multiply",
    background,
  });

  return (
    <span className={className} style={{ overflow: "hidden", isolation: "isolate", background: "#060d16" }}>
      {/* eslint-disable-next-line @next/next/no-img-element -- já em WebP e cortada por porcentagem */}
      <img
        src={photo.src}
        alt=""
        onError={() => setBroken(true)}
        style={{
          position: "absolute",
          maxWidth: "none",
          width: `${width}%`,
          height: `${height}%`,
          left: `${place(photo.x, width, x)}%`,
          top: `${place(photo.y, height, y)}%`,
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
