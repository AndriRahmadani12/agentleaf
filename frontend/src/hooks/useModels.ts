"use client";

import { useCallback, useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { ModelCatalog, ModelProvider, ModelProviderDraft } from "@/lib/types";

export function useModels() {
  const [providers, setProviders] = useState<ModelProvider[] | null>(null);
  const [catalog, setCatalog] = useState<ModelCatalog | null>(null);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    const [allProviders, models] = await Promise.all([api.listModelProviders(), api.listModels()]);
    setProviders(allProviders);
    setCatalog(models);
  }, []);

  useEffect(() => {
    reload().catch((err: Error) => setError(err.message));
  }, [reload]);

  const connect = useCallback(
    async (draft: ModelProviderDraft) => {
      const provider = await api.createModelProvider(draft);
      await reload();
      return provider;
    },
    [reload],
  );
  const disconnect = useCallback((id: string) => api.deleteModelProvider(id).then(reload), [reload]);
  const addModel = useCallback((id: string, model: string) => api.addModel(id, model).then(reload), [reload]);
  const removeModel = useCallback((id: string, model: string) => api.removeModel(id, model).then(reload), [reload]);
  const setDefault = useCallback((ref: string | null) => api.setDefaultModel(ref).then(reload), [reload]);

  return { providers, catalog, error, connect, disconnect, addModel, removeModel, setDefault };
}
