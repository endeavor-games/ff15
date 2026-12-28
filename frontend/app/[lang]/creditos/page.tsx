import type { Metadata } from "next";
import { TextPage } from "@/components/TextPage";
import { LOGOS } from "@/lib/logos";
import { ANONYMOUS, PHOTOS } from "@/lib/photos";

export const metadata: Metadata = { title: "Créditos das imagens | FF15" };

const link = "underline decoration-lol-gold-500 underline-offset-4 hover:text-lol-gold-100";

interface Credit {
  name: string;
  author: string;
  license: string;
  licenseUrl: string;
  source: string;
}

function CreditList({ title, items }: { title: string; items: Credit[] }) {
  return (
    <>
      <h2 className="mt-10">{title}</h2>
      <ul className="mt-4">
        {items.map((c) => (
          <li key={c.source} className="border-t border-lol-gold-500/40 py-4">
            <h3 className="font-semibold text-lol-gold-100">{c.name}</h3>
            <p className="!mt-1">
              {c.author},{" "}
              <a href={c.licenseUrl} className={link}>
                {c.license}
              </a>
              .{" "}
              <a href={c.source} className={link}>
                Ver original
              </a>
            </p>
          </li>
        ))}
      </ul>
    </>
  );
}

export default function CreditosPage() {
  const photos = Object.values(PHOTOS).map(({ credit: { player, ...c } }) => ({ name: player, ...c }));
  const logos = Object.values(LOGOS).map(({ credit: { team, ...c } }) => ({ name: team, ...c }));
  const { player, ...anonymous } = ANONYMOUS.credit;
  return (
    <TextPage title="Créditos das imagens">
      <p>
        As fotos dos jogadores e os logos dos times vêm do Leaguepedia (lol.fandom.com) e foram apenas reduzidas e
        recortadas. A maior parte é da Riot Games e não tem licença livre: a licença de cada arquivo está ao lado dele,
        como a página de origem informa. O FF15 não é endossado pela Riot Games nem pelo Leaguepedia.
      </p>
      <p>
        A foto do jogador sem foto vem do Wikimedia Commons e também recebe a cor do elo.
      </p>
      <p>
        As bandeiras são do projeto{" "}
        <a href="https://github.com/lipis/flag-icons" className={link}>
          flag-icons
        </a>
        , de Panayiotis Lipiridis, sob a{" "}
        <a href="https://github.com/lipis/flag-icons/blob/main/LICENSE" className={link}>
          licença MIT
        </a>
        .
      </p>
      <CreditList title="Jogadores" items={[...photos, { name: player, ...anonymous }]} />
      <CreditList title="Times" items={logos} />
    </TextPage>
  );
}
