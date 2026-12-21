import type { Metadata } from "next";
import { ANONYMOUS, PHOTOS } from "@/lib/photos";

export const metadata: Metadata = { title: "Créditos das fotos | FF15" };

const link = "underline decoration-lol-gold-500 underline-offset-4 hover:text-lol-gold-100";

export default function CreditosPage() {
  return (
    <div className="mx-auto w-full max-w-[70ch] px-[18px] py-10 text-[17px]">
      <h1 className="text-4xl font-bold text-lol-gold-100">Créditos das fotos</h1>
      <p className="mt-4">
        As fotos vêm do Wikimedia Commons e foram apenas recortadas e reduzidas. A do jogador sem foto também recebe
        a cor do elo.
      </p>
      <ul className="mt-8">
        {[...Object.values(PHOTOS), ANONYMOUS].map(({ src, credit }) => (
          <li key={src} className="border-t border-lol-gold-500/40 py-4">
            <h2 className="text-xl font-bold text-lol-gold-100">{credit.player}</h2>
            <p className="mt-1">
              Foto de {credit.author}, licença{" "}
              <a href={credit.licenseUrl} className={link}>
                {credit.license}
              </a>
              .{" "}
              <a href={credit.source} className={link}>
                Ver original
              </a>
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}
