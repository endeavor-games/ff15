import { countryCode, FLAGS } from "@/lib/flags";

/** Só o desenho: quem usa diz o país em texto quando ele importa. */
export function Flag({ country, className }: { country?: string | null; className?: string }) {
  const code = countryCode(country);
  if (!code) return null;
  if (!Object.hasOwn(FLAGS, code)) return <span className={className}>{code}</span>;
  return (
    <svg
      viewBox="0 0 30 20"
      aria-hidden="true"
      className={className}
      dangerouslySetInnerHTML={{ __html: FLAGS[code].svg }}
    />
  );
}
