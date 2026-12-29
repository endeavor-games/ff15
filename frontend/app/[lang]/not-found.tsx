"use client";

import { useT } from "@/components/I18n";
import { TextPage } from "@/components/TextPage";

export default function NotFound() {
  const t = useT();
  return (
    <TextPage title={t.site.notFoundTitle}>
      <p>{t.site.notFoundText}</p>
    </TextPage>
  );
}
