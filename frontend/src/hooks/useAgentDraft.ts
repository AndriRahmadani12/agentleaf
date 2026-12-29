"use client";

import { useCallback, useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { AgentRead, AgentSpec, Layout, ModelCatalog, ToolInfo } from "@/lib/types";

export type SaveState = "saved" | "dirty" | "saving";

export function useAgentDraft(id: string) {
  const [agent, setAgent] = useState<AgentRead | null>(null);
  const [spec, setSpecState] = useState<AgentSpec | null>(null);
  const [layout, setLayoutState] = useState<Layout>({});
  const [catalog, setCatalog] = useState<ToolInfo[]>([]);
  const [models, setModels] = useState<ModelCatalog>({ default_ref: null, env_model: null, models: [] });
  const [saveState, setSaveState] = useState<SaveState>("saved");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const adopt = useCallback((next: AgentRead) => {
    setAgent(next);
    setSpecState(next.spec);
    setLayoutState(next.layout);
    setSaveState("saved");
  }, []);

  useEffect(() => {
    Promise.all([api.getAgent(id), api.listTools(), api.listModels()]).then(
      ([loaded, tools, allModels]) => {
        adopt(loaded);
        setCatalog(tools);
        setModels(allModels);
      },
      (err: Error) => setError(err.message),
    );
  }, [id, adopt]);

  const setSpec = useCallback((update: (current: AgentSpec) => AgentSpec) => {
    setSpecState((current) => (current ? update(current) : current));
    setSaveState("dirty");
  }, []);

  const setLayout = useCallback((update: (current: Layout) => Layout) => {
    setLayoutState(update);
    setSaveState("dirty");
  }, []);

  /** `positions` should hold every node on the canvas so auto placed nodes keep their spot. */
  const save = useCallback(
    async (positions: Layout): Promise<boolean> => {
      if (!spec) return false;
      setSaveState("saving");
      setError(null);
      try {
        adopt(await api.updateAgent(id, spec, positions));
        return true;
      } catch (err) {
        setError((err as Error).message);
        setSaveState("dirty");
        return false;
      }
    },
    [id, spec, adopt],
  );

  const revise = useCallback(
    async (prompt: string, positions: Layout): Promise<boolean> => {
      if (saveState !== "saved" && !(await save(positions))) return false;
      setBusy(true);
      setError(null);
      try {
        adopt(await api.reviseAgent(id, prompt));
        return true;
      } catch (err) {
        setError((err as Error).message);
        return false;
      } finally {
        setBusy(false);
      }
    },
    [id, saveState, save, adopt],
  );

  const remove = useCallback(async () => {
    await api.deleteAgent(id);
  }, [id]);

  return {
    agent,
    spec,
    layout,
    catalog,
    models,
    saveState,
    busy,
    error,
    setError,
    setSpec,
    setLayout,
    save,
    revise,
    remove,
  };
}

export type AgentDraft = ReturnType<typeof useAgentDraft>;
