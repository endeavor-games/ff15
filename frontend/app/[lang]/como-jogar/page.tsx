import { textRoute } from "@/components/TextPage";
import * as en from "@/content/en/como-jogar";
import * as pt from "@/content/pt/como-jogar";

const { generateMetadata, Page } = textRoute({ pt, en });

export { generateMetadata, Page as default };
