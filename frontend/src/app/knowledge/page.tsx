import type { Metadata } from "next";

import { SiteHeader } from "@/components/SiteHeader";

export const metadata: Metadata = { title: "Knowledge, agentleaf" };

export default function KnowledgePage() {
  return (
    <>
      <SiteHeader />
      <main className="catalog frame">
        <header className="catalog-head">
          <div>
            <h1>Knowledge</h1>
            <p>Your own documents in a vector store, for agents to search.</p>
          </div>
        </header>
        <p className="coming-soon">Coming soon</p>
      </main>
    </>
  );
}
