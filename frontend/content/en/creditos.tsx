import { sourceLink } from "@/components/TextPage";

export const title = "Image credits";

export default function Credits() {
  return (
    <>
      <p>
        The player photos and team logos come from Leaguepedia (lol.fandom.com) and were only resized and cropped. For
        most photos, the source page doesn&apos;t name the author; the others belong to Riot Games. The logos are
        trademarks of the teams. Almost none of the images has a free license: the license of each file is shown next to
        it, as stated on its source page. FF15 isn&apos;t endorsed by Riot Games or by Leaguepedia.
      </p>
      <p>
        The photo for players without one comes from Wikimedia Commons and also takes on the color of the tier.
      </p>
      <p>
        The flags are from the{" "}
        <a href="https://github.com/lipis/flag-icons" className={sourceLink}>
          flag-icons
        </a>{" "}
        project, by Panayiotis Lipiridis, under the{" "}
        <a href="https://github.com/lipis/flag-icons/blob/main/LICENSE" className={sourceLink}>
          MIT license
        </a>
        .
      </p>
    </>
  );
}
