import { sourceLink } from "@/components/TextPage";

export const title = "Créditos das imagens";

export default function Credits() {
  return (
    <>
      <p>
        As fotos dos jogadores e os logos dos times vêm do Leaguepedia (lol.fandom.com) e foram apenas reduzidas e
        recortadas. Na maioria das fotos, a página de origem não informa o autor; as outras são da Riot Games. Os logos
        são marcas dos times. Quase nenhuma imagem tem licença livre: a de cada arquivo está ao lado dele, como a página
        de origem informa. O FF15 não é endossado pela Riot Games nem pelo Leaguepedia.
      </p>
      <p>
        A foto do jogador sem foto vem do Wikimedia Commons e também recebe a cor do elo.
      </p>
      <p>
        As bandeiras são do projeto{" "}
        <a href="https://github.com/lipis/flag-icons" className={sourceLink}>
          flag-icons
        </a>
        , de Panayiotis Lipiridis, sob a{" "}
        <a href="https://github.com/lipis/flag-icons/blob/main/LICENSE" className={sourceLink}>
          licença MIT
        </a>
        .
      </p>
    </>
  );
}
