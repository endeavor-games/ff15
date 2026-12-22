import { countryCode, FLAGS } from "@/lib/flags";

/** Só a imagem: quem usa diz o país em texto quando ele importa. */
export function Flag({ country, className }: { country?: string | null; className?: string }) {
  const code = countryCode(country);
  if (!code) return null;
  if (!Object.hasOwn(FLAGS, code)) return <span className={className}>{code}</span>;
  // eslint-disable-next-line @next/next/no-img-element -- SVG pequeno, sem ganho em otimizar
  return <img src={`/flags/${code.toLowerCase()}.svg`} alt="" className={className} />;
}
