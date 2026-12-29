import { textRoute } from "@/components/TextPage";
import * as en from "@/content/en/termos";
import * as pt from "@/content/pt/termos";

const { generateMetadata, Page } = textRoute({ pt, en });

export { generateMetadata, Page as default };
