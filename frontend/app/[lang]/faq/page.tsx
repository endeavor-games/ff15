import { textRoute } from "@/components/TextPage";
import * as en from "@/content/en/faq";
import * as pt from "@/content/pt/faq";

const { generateMetadata, Page } = textRoute({ pt, en });

export { generateMetadata, Page as default };
