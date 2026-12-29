import { textRoute } from "@/components/TextPage";
import * as en from "@/content/en/sobre";
import * as pt from "@/content/pt/sobre";

const { generateMetadata, Page } = textRoute({ pt, en });

export { generateMetadata, Page as default };
