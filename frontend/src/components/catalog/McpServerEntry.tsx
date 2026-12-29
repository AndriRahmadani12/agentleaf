"use client";

import { useState } from "react";

import type { McpServer } from "@/lib/types";

import { ToolList } from "./ToolList";

interface McpServerEntryProps {
  server: McpServer;
  onRefresh: (id: string) => Promise<void>;
  onRemove: (id: string) => Promise<void>;
}

export function McpServerEntry({ server, onRefresh, onRemove }: McpServerEntryProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(action: (id: string) => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await action(server.id);
    } catch (err) {
      setError((err as Error).message);
    }
    setBusy(false);
  }

  function remove() {
    if (window.confirm(`Remove ${server.name}? Agents that use its tools cannot run until you take those tools out.`))
      run(onRemove);
  }

  return (
    <article className="mcp-server">
      <div className="mcp-server-head">
        <h3>{server.name}</h3>
        <div className="panel-actions">
          {busy && <span className="status busy">Working</span>}
          <button className="link-button" type="button" disabled={busy} onClick={() => run(onRefresh)}>
            Refresh tools
          </button>
          <button className="link-button" type="button" disabled={busy} onClick={remove}>
            Remove
          </button>
        </div>
      </div>
      <p className="agent-meta">
        <span className="mcp-url">{server.url}</span>
        {server.has_token && <span>Uses an access token</span>}
      </p>
      {error && <p className="error">{error}</p>}
      <details>
        <summary>
          {server.tools.length} {server.tools.length === 1 ? "tool" : "tools"}
        </summary>
        <ToolList tools={server.tools} />
      </details>
    </article>
  );
}
