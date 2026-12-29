"use client";

import { useCallback, useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { McpServer, McpServerDraft, ToolInfo } from "@/lib/types";

export function useCatalog() {
  const [tools, setTools] = useState<ToolInfo[] | null>(null);
  const [servers, setServers] = useState<McpServer[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.listTools(), api.listMcpServers()]).then(
      ([allTools, allServers]) => {
        setTools(allTools.filter((t) => !t.server));
        setServers(allServers);
      },
      (err: Error) => setError(err.message),
    );
  }, []);

  const put = useCallback((server: McpServer) => {
    setServers((all) =>
      [...(all ?? []).filter((s) => s.id !== server.id), server].sort((a, b) => a.name.localeCompare(b.name)),
    );
  }, []);

  const add = useCallback(async (draft: McpServerDraft) => put(await api.createMcpServer(draft)), [put]);
  const refresh = useCallback(async (id: string) => put(await api.refreshMcpServer(id)), [put]);
  const remove = useCallback(async (id: string) => {
    await api.deleteMcpServer(id);
    setServers((all) => (all ?? []).filter((s) => s.id !== id));
  }, []);

  return { tools, servers, error, add, refresh, remove };
}
