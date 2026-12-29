import type { Metadata } from "next";

import { CatalogView } from "@/components/catalog/CatalogView";
import { SiteHeader } from "@/components/SiteHeader";

export const metadata: Metadata = { title: "Catalog, Deepagents builder" };

export default function CatalogPage() {
  return (
    <>
      <SiteHeader />
      <main className="home frame">
        <CatalogView />
      </main>
    </>
  );
}
