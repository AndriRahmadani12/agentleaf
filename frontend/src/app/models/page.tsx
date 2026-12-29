import type { Metadata } from "next";

import { ModelsView } from "@/components/models/ModelsView";
import { SiteHeader } from "@/components/SiteHeader";

export const metadata: Metadata = { title: "Models, agentleaf" };

export default function ModelsPage() {
  return (
    <>
      <SiteHeader />
      <main className="catalog frame">
        <ModelsView />
      </main>
    </>
  );
}
