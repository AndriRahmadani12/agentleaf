"use client";

import { useState } from "react";

import { DocumentsPanel } from "@/components/panels/DocumentsPanel";
import { RunNotebook } from "@/components/panels/RunNotebook";
import { Tabs } from "@/components/Tabs";
import type { AgentRun } from "@/hooks/useAgentRun";
import type { AgentSpec } from "@/lib/types";

type Tab = "flow" | "documents";

const TABS: { id: Tab; label: string }[] = [
  { id: "flow", label: "Flow" },
  { id: "documents", label: "Documents" },
];

interface RunViewProps {
  agentId: string;
  spec: AgentSpec;
  run: AgentRun;
  unsaved: boolean;
  error: string | null;
  /** Saves pending edits, resolves to false when that fails. */
  onBeforeRun: () => Promise<boolean>;
  /** The canvas that lights up while the agent works. */
  flow: React.ReactNode;
}

export function RunView({ agentId, spec, run, unsaved, error, onBeforeRun, flow }: RunViewProps) {
  const [tab, setTab] = useState<Tab>("flow");
  const [openDocumentId, setOpenDocumentId] = useState<string | null>(null);
  const savedDocuments = run.turns.flatMap((t) => t.events).filter((e) => e.type === "document").length;

  return (
    <div className="workspace-body running">
      <RunNotebook
        mainName={spec.name}
        description={spec.description}
        turns={run.turns}
        running={run.running}
        unsaved={unsaved}
        error={error}
        onRun={(message) => run.start(message, onBeforeRun)}
        onStop={run.stop}
        onReset={run.reset}
        onOpenDocument={(documentId) => {
          setOpenDocumentId(documentId);
          setTab("documents");
        }}
      />
      <aside className="side">
        <Tabs tabs={TABS} current={tab} onChange={setTab} />
        {tab === "flow" ? (
          <div className="canvas" role="tabpanel">
            {flow}
          </div>
        ) : (
          <div className="panel" role="tabpanel">
            <DocumentsPanel
              agentId={agentId}
              mainName={spec.name}
              refreshKey={savedDocuments}
              openId={openDocumentId}
              onOpen={setOpenDocumentId}
            />
          </div>
        )}
      </aside>
    </div>
  );
}
