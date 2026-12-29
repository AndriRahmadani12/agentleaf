"use client";

import { ReactFlowProvider, type Edge } from "@xyflow/react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

import { FlowCanvas } from "@/components/canvas/FlowCanvas";
import { Inspector } from "@/components/panels/Inspector";
import { RevisePanel } from "@/components/panels/RevisePanel";
import { RunView } from "@/components/RunView";
import { Tabs } from "@/components/Tabs";
import { ThemeToggle } from "@/components/ThemeToggle";
import { useAgentDraft, type SaveState } from "@/hooks/useAgentDraft";
import { useAgentRun } from "@/hooks/useAgentRun";
import { activityFrom, buildGraph, tidyLayout, type Measured } from "@/lib/graph";
import {
  MAIN_ID,
  addSubagent,
  agentKeyOf,
  assignTool,
  removeSubagent,
  removeToolEverywhere,
  renameLayoutKey,
  slugify,
  subId,
  toolId,
  unassignTool,
  withoutLayoutKey,
} from "@/lib/spec";
import type { Layout } from "@/lib/types";
import { tokensByAgent } from "@/lib/usage";

type Tab = "edit" | "revise";

const TABS: { id: Tab; label: string }[] = [
  { id: "edit", label: "Details" },
  { id: "revise", label: "Ask for changes" },
];

const SAVE_STATUS: Record<SaveState, { word: string; tone: string }> = {
  saved: { word: "Saved", tone: "ok" },
  dirty: { word: "Unsaved changes", tone: "warn" },
  saving: { word: "Saving", tone: "busy" },
};

export function Workspace({ id }: { id: string }) {
  return (
    <ReactFlowProvider>
      <WorkspaceInner id={id} />
    </ReactFlowProvider>
  );
}

function WorkspaceInner({ id }: { id: string }) {
  const router = useRouter();
  const search = useSearchParams();
  const running = search.get("mode") === "run";
  const draft = useAgentDraft(id);
  const run = useAgentRun(id, search.get("conversation"));
  const runHref = `/agents/${id}?mode=run${run.savedId ? `&conversation=${run.savedId}` : ""}`;
  const { spec, layout, catalog, setSpec, setLayout } = draft;
  const [selectedId, setSelectedId] = useState<string>(MAIN_ID);
  const [tab, setTab] = useState<Tab>("edit");
  const [newTools, setNewTools] = useState<string[]>([]);
  const [measured, setMeasured] = useState<Record<string, Measured>>({});

  useEffect(() => {
    if (running) window.history.replaceState(null, "", runHref);
  }, [running, runHref]);

  const active = useMemo(() => activityFrom(run.latest, run.running), [run.latest, run.running]);
  const tokens = useMemo(() => (running ? tokensByAgent(run.latest) : {}), [running, run.latest]);
  const graph = useMemo(
    () =>
      spec
        ? buildGraph({
            agentId: id,
            spec,
            layout,
            catalog,
            measured,
            selectedId: running ? "" : selectedId,
            active,
            tokens,
          })
        : null,
    [id, spec, layout, catalog, measured, running, selectedId, active, tokens],
  );

  const positions = useCallback(
    (): Layout => Object.fromEntries((graph?.nodes ?? []).map((n) => [n.id, n.position])),
    [graph],
  );

  const select = useCallback((nodeId: string | null) => {
    setSelectedId(nodeId ?? MAIN_ID);
    if (nodeId) setTab("edit");
  }, []);

  const removeNode = useCallback(
    (nodeId: string) => {
      if (nodeId.startsWith("tool:")) setSpec((s) => removeToolEverywhere(s, nodeId.slice(5)));
      if (nodeId.startsWith("sub:")) setSpec((s) => removeSubagent(s, nodeId.slice(4)));
      setLayout((l) => withoutLayoutKey(l, nodeId));
      setSelectedId((current) => (current === nodeId ? MAIN_ID : current));
    },
    [setSpec, setLayout],
  );

  const toggleTool = useCallback(
    (agentKey: string, tool: string, on: boolean) => {
      setSpec((s) => (on ? assignTool(s, agentKey, tool) : unassignTool(s, agentKey, tool)));
      if (on) setNewTools((all) => [...new Set([...all, tool])]);
    },
    [setSpec],
  );

  const renameSubagent = useCallback(
    (from: string, to: string): string | null => {
      const next = slugify(to);
      if (next === from) return null;
      if (!next) return "Use letters or digits in the name.";
      if (spec?.subagents.some((s) => s.name === next)) return `Another subagent is already called ${next}.`;
      setSpec((s) => ({ ...s, subagents: s.subagents.map((x) => (x.name === from ? { ...x, name: next } : x)) }));
      setLayout((l) => renameLayoutKey(l, subId(from), subId(next)));
      setSelectedId(subId(next));
      return null;
    },
    [spec, setSpec, setLayout],
  );

  const addSubagentNode = useCallback(() => {
    if (!spec) return;
    const { spec: next, name } = addSubagent(spec);
    const lastX = Math.max(-260, ...spec.subagents.map((s) => positions()[subId(s.name)]?.x ?? 0));
    setSpec(() => next);
    setLayout((l) => ({ ...l, [subId(name)]: { x: lastX + 280, y: 260 } }));
    select(subId(name));
  }, [spec, positions, setSpec, setLayout, select]);

  const addToolNode = useCallback(
    (name: string) => {
      const looseCount = Object.keys(layout).filter((k) => k.startsWith("tool:")).length;
      setLayout((l) => ({ ...l, [toolId(name)]: { x: -520, y: -40 + looseCount * 90 } }));
      select(toolId(name));
    },
    [layout, setLayout, select],
  );

  const removeEdge = useCallback(
    (edge: Edge) => {
      const agentKey = agentKeyOf(edge.target);
      if (agentKey) toggleTool(agentKey, edge.source.slice(5), false);
    },
    [toggleTool],
  );

  const connectTool = useCallback(
    (toolNodeId: string, agentNodeId: string) => {
      const agentKey = agentKeyOf(agentNodeId);
      if (!agentKey) return;
      toggleTool(agentKey, toolNodeId.slice(5), true);
      select(agentNodeId);
    },
    [toggleTool, select],
  );

  async function deleteAgent() {
    if (!window.confirm(`Delete ${spec?.name}? This cannot be undone.`)) return;
    await draft.remove();
    router.push("/");
  }

  if (draft.error && !spec) {
    return (
      <main className="home">
        <p className="error">{draft.error}</p>
        <Link href="/">Back to all agents</Link>
      </main>
    );
  }
  if (!spec || !graph) {
    return (
      <main className="home">
        <span className="status busy">Opening the agent</span>
      </main>
    );
  }

  const status = SAVE_STATUS[draft.saveState];
  const canvas = (
    <FlowCanvas
      readOnly={running}
      nodes={graph.nodes}
      edges={graph.edges}
      catalog={catalog}
      onMove={(nodeId, p) => setLayout((l) => ({ ...positions(), ...l, [nodeId]: p }))}
      onMeasure={(nodeId, size) => setMeasured((m) => ({ ...m, [nodeId]: size }))}
      onSelect={select}
      onRemoveNode={removeNode}
      onRemoveEdge={removeEdge}
      onConnectTool={connectTool}
      onAddSubagent={addSubagentNode}
      onAddTool={addToolNode}
      onTidy={() => setLayout((l) => tidyLayout(spec, l))}
    />
  );

  return (
    <div className="workspace">
      <header className="topbar">
        <Link href="/">All agents</Link>
        <Link href="/catalog">Catalog</Link>
        <Link href="/models">Models</Link>
        <Link href="/knowledge">Knowledge</Link>
        <h1>{spec.name}</h1>
        <nav className="modes" aria-label="Mode">
          <Link href={`/agents/${id}`} aria-current={running ? undefined : "page"}>
            Edit
          </Link>
          <Link href={runHref} aria-current={running ? "page" : undefined}>
            Run
          </Link>
        </nav>
        {!running && run.running && <span className="status busy">Running</span>}
        {!running && <span className={`status ${status.tone}`}>{status.word}</span>}
        <ThemeToggle />
        {!running && (
          <button
            className="button"
            type="button"
            disabled={draft.saveState !== "dirty"}
            onClick={() => draft.save(positions())}
          >
            Save
          </button>
        )}
      </header>
      {running ? (
        <RunView
          agentId={id}
          spec={spec}
          run={run}
          unsaved={draft.saveState === "dirty"}
          error={draft.error}
          onBeforeRun={() => (draft.saveState === "saved" ? Promise.resolve(true) : draft.save(positions()))}
          flow={canvas}
        />
      ) : (
        <div className="workspace-body">
          <div className="canvas">{canvas}</div>
          <aside className="side">
            <Tabs tabs={TABS} current={tab} onChange={setTab} />
            <div className="panel" role="tabpanel">
              {draft.error && <p className="error">{draft.error}</p>}
              {tab === "edit" && (
                <Inspector
                  spec={spec}
                  catalog={catalog}
                  models={draft.models}
                  selectedId={selectedId}
                  newTools={newTools}
                  onSpec={setSpec}
                  onToggleTool={toggleTool}
                  onRenameSubagent={renameSubagent}
                  onRemoveNode={removeNode}
                  onDeleteAgent={deleteAgent}
                />
              )}
              {tab === "revise" && (
                <RevisePanel
                  originalPrompt={draft.agent?.prompt ?? ""}
                  busy={draft.busy}
                  onRevise={(prompt) => draft.revise(prompt, positions())}
                />
              )}
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}
