/** Desenho em canvas da partida ao vivo: tropas, torres caídas, poços e efeitos. */
import {
  BARON, DRAGON as DRAGON_POINT, INHIBITORS, LANE_PATHS, NEXUS_TOWERS, RIVER as RIVER_PATH, TOWERS, type Point,
} from "@/lib/arena";
import type { Script, SideId } from "@/lib/live";
import { BARON_COLOR, COLOR, DRAGON_COLOR, goldAt, type Scene } from "@/lib/scene";

/** Ponto a uma fração `f` do caminho. */
function along(path: Point[], f: number): Point {
  const lengths = path.slice(1).map((p, i) => Math.hypot(p[0] - path[i][0], p[1] - path[i][1]));
  let left = f * lengths.reduce((a, b) => a + b, 0);
  for (let i = 0; i < lengths.length; i++) {
    if (left <= lengths[i]) {
      const k = left / lengths[i];
      return [path[i][0] + (path[i + 1][0] - path[i][0]) * k, path[i][1] + (path[i + 1][1] - path[i][1]) * k];
    }
    left -= lengths[i];
  }
  return path.at(-1)!;
}

export function drawMap(ctx: CanvasRenderingContext2D, size: number, scene: Scene, t: number, ended: boolean) {
  const u = size / 100;
  ctx.clearRect(0, 0, size, size);
  ctx.lineCap = "round";

  // Estrutura caída: uma sombra por cima do desenho do mapa.
  const shade = ([x, y]: Point, rx: number, ry: number) => {
    ctx.globalAlpha = 0.86;
    ctx.fillStyle = "#050d15";
    ctx.beginPath();
    ctx.ellipse(x * u, y * u, rx * u, ry * u, 0, 0, Math.PI * 2);
    ctx.fill();
  };
  for (const side of ["a", "b"] as const) {
    for (const [lane, towers] of Object.entries({ ...TOWERS[side], base: NEXUS_TOWERS[side] }))
      towers.forEach((p, n) => scene.fallen.has(`${side}-${lane}-${n}`) && shade(p, 2.2, 3.3));
    for (const [lane, p] of Object.entries(INHIBITORS[side])) if (scene.inhibitors.has(`${side}-${lane}`)) shade(p, 2.6, 2.6);
  }

  if (scene.effects && !ended) {
    // Tropas: ondas dos dois lados que se encontram onde a vantagem as deixa.
    const meet = 0.5 + Math.max(-0.13, Math.min(0.13, scene.gold / 42000));
    LANE_PATHS.forEach((path, lane) => {
      for (const side of ["a", "b"] as SideId[])
        for (let wave = 0; wave < 2; wave++)
          for (let i = 0; i < 4; i++) {
            const run = ((t * 0.075 + wave * 0.5 + lane * 0.13) % 1) * 1.25 - i * 0.018;
            if (run < 0) continue;
            const reach = Math.min(run, 1);
            const f = side === "a" ? reach * meet - 0.012 - i * 0.012 * +(run > 1) : 1 - reach * (1 - meet) + 0.012 + i * 0.012 * +(run > 1);
            const [x, y] = along(path, Math.max(0, Math.min(1, f)));
            ctx.globalAlpha = run > 1 ? 0.75 : 0.9;
            ctx.fillStyle = COLOR[side];
            ctx.beginPath();
            ctx.arc(x * u, y * u, 0.55 * u, 0, Math.PI * 2);
            ctx.fill();
          }
    });

    // Correnteza do rio.
    for (let i = 0; i < 16; i++) {
      const f = (t * 0.045 + i / 16) % 1;
      const d = ((i % 4) - 1.5) * 1.9;
      const [x, y] = along(RIVER_PATH, f);
      const [x2, y2] = along(RIVER_PATH, Math.min(1, f + 0.022));
      ctx.globalAlpha = 0.34 * Math.sin(f * Math.PI);
      ctx.strokeStyle = "#bff0ff";
      ctx.lineWidth = 0.32 * u;
      ctx.beginPath();
      ctx.moveTo((x + d) * u, (y - d) * u);
      ctx.lineTo((x2 + d) * u, (y2 - d) * u);
      ctx.stroke();
    }
  }

  if (scene.pit) {
    const [x, y] = scene.pit === "baron" ? BARON : DRAGON_POINT;
    const color = scene.pit === "baron" ? BARON_COLOR : DRAGON_COLOR;
    const pulse = (t * 1.6) % 1;
    ctx.strokeStyle = color;
    ctx.lineWidth = 0.5 * u;
    if (scene.effects) {
      ctx.globalAlpha = 1 - pulse;
      ctx.beginPath();
      ctx.arc(x * u, y * u, (3 + pulse * 5) * u, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.globalAlpha = 0.9;
    ctx.fillStyle = "#010a13";
    ctx.beginPath();
    ctx.arc(x * u, y * u, 3.2 * u, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }

  for (const b of scene.bolts) {
    const mx = (b.from.x + b.to.x) / 2 + (b.from.y - b.to.y) * 0.12;
    const my = (b.from.y + b.to.y) / 2 + (b.to.x - b.from.x) * 0.12;
    ctx.globalAlpha = Math.min(1, b.life * 7);
    ctx.strokeStyle = COLOR[b.side];
    ctx.lineWidth = b.width * 0.16 * u;
    ctx.beginPath();
    ctx.moveTo(b.from.x * u, b.from.y * u);
    ctx.quadraticCurveTo(mx * u, my * u, b.to.x * u, b.to.y * u);
    ctx.stroke();
    ctx.strokeStyle = "#fff";
    ctx.lineWidth *= 0.35;
    ctx.stroke();
  }
  for (const r of scene.rings) {
    ctx.globalAlpha = (1 - r.age) ** 1.5;
    ctx.strokeStyle = r.color;
    ctx.lineWidth = (1 - r.age) * 1.3 * u;
    ctx.beginPath();
    ctx.arc(r.x * u, r.y * u, r.radius * (1 - (1 - r.age) ** 3) * u, 0, Math.PI * 2);
    ctx.stroke();
  }
  for (const s of scene.sparks) {
    const w = 0.28 + s.life * 0.35;
    ctx.globalAlpha = Math.min(1, s.life * 2);
    ctx.fillStyle = s.color;
    ctx.fillRect((s.x - w / 2) * u, (s.y - w / 2) * u, w * u, w * u);
  }
  ctx.globalAlpha = 1;
}

/** Curva de ouro de 0 até `t`: azul acima do meio, vermelho abaixo. */
export function drawGold(ctx: CanvasRenderingContext2D, w: number, h: number, script: Script, t: number, dpr: number) {
  ctx.clearRect(0, 0, w, h);
  const points: Point[] = [];
  for (let s = 0; s <= t; s += 0.1) points.push([s, goldAt(script, s)]);
  points.push([t, goldAt(script, t)]);
  const top = Math.max(3000, ...points.map((p) => Math.abs(p[1]))) * 1.15;
  const X = (s: number) => (s / script.duration) * w;
  const Y = (g: number) => h / 2 - (g / top) * (h / 2);
  (["a", "b"] as const).forEach((side, i) => {
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, i ? h / 2 : 0, w, h / 2);
    ctx.clip();
    ctx.beginPath();
    ctx.moveTo(0, h / 2);
    points.forEach(([s, g]) => ctx.lineTo(X(s), Y(g)));
    ctx.lineTo(X(t), h / 2);
    ctx.closePath();
    ctx.fillStyle = `${COLOR[side]}40`;
    ctx.fill();
    ctx.beginPath();
    points.forEach(([s, g], j) => (j ? ctx.lineTo(X(s), Y(g)) : ctx.moveTo(X(s), Y(g))));
    ctx.strokeStyle = COLOR[side];
    ctx.lineWidth = 2 * dpr;
    ctx.stroke();
    ctx.restore();
  });
  ctx.fillStyle = "#785a28";
  ctx.fillRect(0, h / 2, w, 1);
}
