import { textRoute } from "@/components/TextPage";
import * as en from "@/content/en/privacidade";
import * as pt from "@/content/pt/privacidade";

const { generateMetadata, Page } = textRoute({ pt, en });

export { generateMetadata, Page as default };
