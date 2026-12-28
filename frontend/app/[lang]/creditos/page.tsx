import { sourceLink, textRoute } from "@/components/TextPage";
import * as en from "@/content/en/creditos";
import * as pt from "@/content/pt/creditos";
import type { Dict } from "@/lib/i18n";
import { LOGOS } from "@/lib/logos";
import { ANONYMOUS, PHOTOS } from "@/lib/photos";

interface Credit {
  name: string;
  author: string;
  license: string;
  licenseUrl: string;
  source: string;
}

function CreditList({ title, items, t }: { title: string; items: Credit[]; t: Dict }) {
  const term = (text: string) => t.credits.terms[text] ?? text;
  return (
    <>
      <h2 className="mt-10">{title}</h2>
      <ul className="mt-4">
        {items.map((c) => (
          <li key={c.source} className="border-t border-lol-gold-500/40 py-4">
            <h3 className="font-semibold text-lol-gold-100">{c.name}</h3>
            <p className="!mt-1">
              {term(c.author)},{" "}
              <a href={c.licenseUrl} className={sourceLink}>
                {term(c.license)}
              </a>
              .{" "}
              <a href={c.source} className={sourceLink}>
                {t.credits.original}
              </a>
            </p>
          </li>
        ))}
      </ul>
    </>
  );
}

function CreditLists({ t }: { t: Dict }) {
  const photos = Object.values(PHOTOS).map(({ credit: { player, ...c } }) => ({ name: player, ...c }));
  const logos = Object.values(LOGOS).map(({ credit: { team, ...c } }) => ({ name: team, ...c }));
  const anonymous = { ...ANONYMOUS.credit, name: t.credits.noPhoto };
  return (
    <>
      <CreditList title={t.credits.players} items={[...photos, anonymous]} t={t} />
      <CreditList title={t.credits.teams} items={logos} t={t} />
    </>
  );
}

const { generateMetadata, Page } = textRoute({ pt, en }, CreditLists);

export { generateMetadata, Page as default };
