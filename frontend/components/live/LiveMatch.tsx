"use client";

import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { Button } from "@/components/Button";
import { useT } from "@/components/I18n";
import { PlayerPhoto } from "@/components/manager/PlayerPhoto";
import { MAP_SRC } from "@/lib/arena";
import EffectsToggle from "@/components/EffectsToggle";
import { useEffectsOn } from "@/components/useEffectsOn";
import type { Dict } from "@/lib/i18n";
import { ROLES, buildScript, other, scoreAt, type LiveView, type Score, type SideId } from "@/lib/live";
import { createScene, stepScene, type Announcement, type Scene } from "@/lib/scene";
import { drawGold, drawMap } from "./draw";
import styles from "./LiveMatch.module.css";

interface LiveMatchProps {
  live: LiveView;
  /** "Ver resultado", Esc e o fim do último jogo. */
  onFinish: () => void;
}

const FAST = 2.5;
/** Quadro mais longo que conta: aparelho lento pula quadros sem atrasar o jogo; uma trava maior não conta. */
const LONGEST_FRAME = 0.5;
const TONE: Record<SideId, string> = { a: "#8fe0f2", b: "#f08a80" };
const LOG_TONE: Record<SideId, string> = { a: "#3fc1e0", b: "#e8574f" };

const clock = (minute: number) => {
  const s = Math.floor(minute * 60);
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
};

function bannerText(a: Announcement, live: LiveView, t: Dict): [string, string] {
  const name = live.names[a.side];
  const e = a.beat.event;
  const handle = (side: SideId, role: string) => live.lineups[side].find((p) => p.role === role)?.handle ?? role;
  switch (a.kind) {
    case "firstKill":
      return [t.live.firstBlood, t.live.kill(handle(e.kills[0].side, e.kills[0].killer), handle(other(e.kills[0].side), e.kills[0].victim))];
    case "dragon":
      return [t.live.dragonSlain, name];
    case "baron":
      return e.stolen ? [t.live.baronStolen, t.live.baronStolenText(name)] : [t.live.baronSlain, t.live.baronSlainText(name)];
    case "ace":
      return [t.live.ace, t.live.aceText(name)];
    default:
      return ["", ""];
  }
}

export function LiveMatch({ live, onFinish }: LiveMatchProps) {
  // `t` aqui já é o relógio da partida.
  const words = useT();
  const root = useRef<HTMLElement>(null);
  const [index, setIndex] = useState(0);
  const [ended, setEnded] = useState(false);
  const [paused, setPaused] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [effects] = useEffectsOn();
  const [score, setScore] = useState<Score | null>(null);
  const [banner, setBanner] = useState<Announcement | null>(null);

  const game = live.games[index];
  const script = useMemo(() => buildScript(game), [game]);
  const t = useRef(0);
  const scene = useRef<Scene | null>(null);
  const control = useRef({ paused, speed });
  control.current = { paused, speed };

  const camera = useRef<HTMLDivElement>(null);
  const fx = useRef<HTMLCanvasElement>(null);
  const chart = useRef<HTMLCanvasElement>(null);
  const flash = useRef<HTMLDivElement>(null);
  const time = useRef<HTMLDivElement>(null);
  const goldText = useRef<HTMLParagraphElement>(null);
  const fill = useRef<HTMLDivElement>(null);
  const dots = useRef(new Map<string, HTMLDivElement>());
  const rows = useRef(new Map<string, HTMLLIElement>());
  const next = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    // Sem rolar: o cabeçalho e o título da página ficam à vista.
    root.current?.focus({ preventScroll: true });
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.preventDefault();
      onFinish();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onFinish]);

  // Um laço por jogo; pausa e velocidade são lidas a cada quadro.
  useEffect(() => {
    t.current = 0;
    scene.current = createScene(script, effects);
    setEnded(false);
    setScore(scoreAt(script, 0, live, words));
    setBanner(null);
    let raf = 0;
    let last: number | null = null;
    let logged = -1;
    let shown: Announcement | null = null;
    const onVisibility = () => {
      last = null;
    };
    document.addEventListener("visibilitychange", onVisibility);

    const frame = (now: number) => {
      const s = scene.current!;
      const real = last === null ? 0 : Math.min(LONGEST_FRAME, (now - last) / 1000);
      last = now;
      const dt = control.current.paused || document.hidden ? 0 : real * control.current.speed;
      const target = Math.min(script.duration, t.current + dt);
      if (target > t.current) {
        stepScene(s, target, target - t.current);
        t.current = target;
      } else if (dt === 0 && real > 0) {
        // Parado: os efeitos terminam de sumir, mas nada avança.
        stepScene(s, t.current, 0);
      }
      paint(s);
      const sc = scoreAt(script, t.current, live, words);
      if (sc.log.length !== logged) {
        logged = sc.log.length;
        setScore(sc);
      }
      if (time.current) time.current.textContent = clock(sc.minute);
      if (s.announcement !== shown) {
        shown = s.announcement;
        setBanner(shown?.kind === "nexus" ? null : shown);
      }
      // No fim a cena para de mudar: o último quadro fica e o laço acaba.
      if (t.current >= script.duration) setEnded(true);
      else raf = requestAnimationFrame(frame);
    };

    const paint = (s: Scene) => {
      const { camera: c } = s;
      const z = c.zoom;
      const tx = Math.min(0, Math.max(100 - 100 * z, 50 - c.x * z));
      const ty = Math.min(0, Math.max(100 - 100 * z, 50 - c.y * z));
      if (camera.current) camera.current.style.transform = `translate(${tx}cqw, ${ty}cqw) scale(${z})`;
      for (const p of s.players) {
        const el = dots.current.get(`${p.side}-${p.role}`);
        if (!el) continue;
        el.style.transform = `translate(${p.x}cqw, ${p.y}cqw)`;
        el.classList.toggle(styles.dead, p.dead);
        el.classList.toggle(styles.fighting, p.fighting && !p.dead);
        el.classList.toggle(styles.hit, s.effects && p.hitAt > 0 && t.current - p.hitAt < 0.22);
        rows.current.get(`${p.side}-${p.role}`)?.classList.toggle(styles.out, p.dead);
      }
      if (flash.current) flash.current.style.opacity = String(s.flash * 0.8);
      const dpr = window.devicePixelRatio || 1;
      const map = fx.current;
      if (map) {
        const size = Math.round(map.clientWidth * dpr);
        if (map.width !== size) map.width = map.height = size;
        drawMap(map.getContext("2d")!, size, s, t.current, t.current >= script.duration);
      }
      const g = chart.current;
      if (g) {
        const [w, h] = [Math.round(g.clientWidth * dpr), Math.round(g.clientHeight * dpr)];
        if (g.width !== w || g.height !== h) [g.width, g.height] = [w, h];
        drawGold(g.getContext("2d")!, w, h, script, t.current, dpr);
      }
      const gold = s.gold;
      const k = Math.round(Math.abs(gold) / 100) / 10;
      if (goldText.current)
        goldText.current.textContent =
          k < 0.3
            ? words.live.even
            : words.live.goldAhead(live.names[gold > 0 ? "a" : "b"], k.toLocaleString(words.locale, { minimumFractionDigits: 1 }));
      if (fill.current) fill.current.style.width = `${50 + Math.max(-45, Math.min(45, gold / 220))}%`;
    };

    raf = requestAnimationFrame(frame);
    return () => {
      cancelAnimationFrame(raf);
      document.removeEventListener("visibilitychange", onVisibility);
    };
    // Efeitos mudam a cena em andamento, não reiniciam o jogo.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [script, live]);

  useEffect(() => {
    if (scene.current) scene.current.effects = effects;
  }, [effects]);

  useEffect(() => {
    if (ended) next.current?.focus();
  }, [ended]);

  const wins = (upTo: number) =>
    live.games.slice(0, upTo).reduce((w, g) => ({ ...w, [g.winner]: w[g.winner] + 1 }), { a: 0, b: 0 });
  const series = wins(index + (ended ? 1 : 0));
  const last = index === live.games.length - 1;

  const skip = () => {
    const s = scene.current;
    if (!s || t.current >= script.duration) return;
    stepScene(s, script.duration, script.duration - t.current);
    t.current = script.duration;
  };
  const nextGame = () => {
    if (last) return onFinish();
    setPaused(false);
    setIndex(index + 1);
  };

  const [title, subtitle] = banner ? bannerText(banner, live, words) : ["", ""];
  const low = banner && (banner.beat.event.place === "top" || banner.beat.event.kind === "baron");
  const winner = game.winner;
  const kda = (side: SideId) =>
    live.lineups[side].map((p) => {
      const s = score?.players[side][p.role] ?? { k: 0, d: 0, a: 0 };
      const id = `${side}-${p.role}`;
      return (
        <li
          key={p.role}
          ref={(el) => {
            if (el) rows.current.set(id, el);
            else rows.current.delete(id);
          }}
        >
          <PlayerPhoto handle={p.handle} glow={LOG_TONE[side]} shape="round" className={styles.photo} />
          <span>
            <b>{p.handle}</b>
            <small>{words.roles[p.role]}</small>
          </span>
          <span className={styles.kda}>
            {s.k}/{s.d}/{s.a}
          </span>
        </li>
      );
    });

  return (
    <section
      ref={root}
      tabIndex={-1}
      className={`${styles.live} ${effects ? "" : styles.calm}`}
      aria-label={words.live.label(live.names.a, live.names.b)}
    >
      <div>
        <div className={styles.board}>
          <div>
            <h2 className={styles.title}>{live.names.a}</h2>
            <p>
              {words.live.towers} <b>{score?.towers.a ?? 0}</b>, {words.live.dragons} <b>{score?.dragons.a ?? 0}</b>
            </p>
          </div>
          <div className={styles.middle}>
            <span key={`a${score?.kills.a}`} className={`${styles.kills} ${styles.blue} ${effects && score?.kills.a ? styles.bump : ""}`}>
              {score?.kills.a ?? 0}
            </span>
            <div>
              <div ref={time} className={styles.clock}>
                00:00
              </div>
              <div className={styles.series}>
                {words.live.game(game.number)}, {words.match.score(series.a, series.b)}
              </div>
            </div>
            <span key={`b${score?.kills.b}`} className={`${styles.kills} ${styles.red} ${effects && score?.kills.b ? styles.bump : ""}`}>
              {score?.kills.b ?? 0}
            </span>
          </div>
          <div>
            <h2 className={styles.title}>{live.names.b}</h2>
            <p>
              {words.live.towers} <b>{score?.towers.b ?? 0}</b>, {words.live.dragons} <b>{score?.dragons.b ?? 0}</b>
            </p>
          </div>
        </div>
        <div className={styles.bar} aria-hidden="true">
          <div ref={fill} className={styles.fill} />
        </div>

        <div className={styles.stage}>
          <section>
            <ul className={styles.team}>{kda("a")}</ul>
            <h3 className={styles.heading}>{words.live.goldLead}</h3>
            <p ref={goldText} className={styles.gold}>
              {words.live.even}
            </p>
            <canvas ref={chart} className={styles.chart} aria-hidden="true" />
          </section>

          <section className={styles.center}>
            <div className={styles.map} style={{ "--map": `url(${MAP_SRC})` } as CSSProperties}>
              <div ref={camera} className={styles.camera} aria-hidden="true">
                <div className={styles.ground} />
                <canvas ref={fx} className={styles.fx} />
                {(["a", "b"] as const).flatMap((side) =>
                  ROLES.map((role) => {
                    const p = live.lineups[side].find((x) => x.role === role)!;
                    return (
                      <div
                        key={`${side}-${role}`}
                        ref={(el) => {
                          if (el) dots.current.set(`${side}-${role}`, el);
                          else dots.current.delete(`${side}-${role}`);
                        }}
                        className={`${styles.player} ${side === "b" ? styles.sideB : ""}`}
                      >
                        <PlayerPhoto handle={p.handle} glow={LOG_TONE[side]} shape="round" className={styles.face} />
                        <span className={styles.name}>{p.handle}</span>
                      </div>
                    );
                  }),
                )}
              </div>
              {banner && (
                <div
                  key={banner.time}
                  className={`${styles.banner} ${low ? styles.low : ""}`}
                  style={{ "--tone": TONE[banner.side] } as CSSProperties}
                  aria-hidden="true"
                >
                  <strong>{title}</strong>
                  <span>{subtitle}</span>
                </div>
              )}
              <div ref={flash} className={styles.flash} style={{ opacity: 0 }} aria-hidden="true" />
              {ended && (
                <div className={styles.end}>
                  <h2 style={{ color: LOG_TONE[winner] }}>
                    {live.userIsA
                      ? winner === "a"
                        ? words.match.victory
                        : words.match.defeat
                      : words.match.won(live.names[winner])}
                  </h2>
                  <p>
                    {live.names.a} {words.match.score(series.a, series.b)} {live.names.b}
                  </p>
                  <div>
                    <Button ref={next} onClick={nextGame}>
                      {last ? words.live.seeResult : words.live.nextGame}
                    </Button>
                  </div>
                </div>
              )}
            </div>
            <div className={styles.controls}>
              {!ended && (
                <>
                  <button type="button" className="text-link" onClick={() => setPaused(!paused)}>
                    {paused ? words.live.resume : words.live.pause}
                  </button>
                  <button type="button" className="text-link" onClick={() => setSpeed(speed === 1 ? FAST : 1)}>
                    {speed === 1 ? words.live.speedUp : words.live.normalSpeed}
                  </button>
                  <button type="button" className="text-link" onClick={skip}>
                    {words.live.skip}
                  </button>
                </>
              )}
              <button type="button" className="text-link" onClick={onFinish}>
                {words.live.seeResult}
              </button>
              <EffectsToggle />
            </div>
          </section>

          <section>
            <ul className={styles.team}>{kda("b")}</ul>
            <h3 className={styles.heading}>{words.live.plays}</h3>
            <ol className={styles.log} aria-live="polite">
              {(score?.log ?? [])
                .slice(-8)
                .reverse()
                .map((l) => (
                  <li key={`${l.time}-${l.text}`} style={{ "--tone": LOG_TONE[l.side] } as CSSProperties}>
                    <time>{clock(l.minute)}</time>
                    {l.text}
                  </li>
                ))}
            </ol>
          </section>
        </div>
      </div>
    </section>
  );
}
