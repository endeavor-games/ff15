import { logoFor } from "@/lib/logos";

/** Logo do time na altura da letra, antes do nome. Enfeite: o nome vem ao lado. */
export function TeamLogo({ name }: { name: string }) {
  const logo = logoFor(name);
  if (!logo) return null;
  return (
    // eslint-disable-next-line @next/next/no-img-element -- já em WebP no tamanho de uso
    <img
      src={logo.src}
      alt=""
      className={`mr-[0.35em] inline-block h-[1.1em] w-auto align-[-0.2em] ${
        logo.dark ? "box-content rounded-sm bg-lol-gold-100 px-[0.15em] py-[0.05em]" : ""
      }`}
      style={{ aspectRatio: logo.ratio }}
    />
  );
}
