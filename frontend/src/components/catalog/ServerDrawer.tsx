"use client";

import { useState } from "react";

import { Modal } from "@/components/Modal";
import type { McpServer } from "@/lib/types";

import { ToolList } from "./ToolList";

interface ServerDrawerProps {
  server: McpServer;
  onRefresh: (id: string) => Promise<void>;
  onRemove: (id: string) => Promise<void>;
  onClose: () => void;
}

export function ServerDrawer({ server, onRefresh, onRemove, onClose }: ServerDrawerProps) {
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
    <Modal title={server.name} drawer onClose={onClose}>
      <div className="modal-body">
        <p className="agent-meta">
          <span className="mcp-url">{server.url}</span>
          {server.has_token && <span>Uses an access token</span>}
        </p>
        <div className="panel-actions">
          <button className="button quiet" type="button" disabled={busy} onClick={() => run(onRefresh)}>
            Refresh tools
          </button>
          <button className="button danger" type="button" disabled={busy} onClick={remove}>
            Remove
          </button>
          {busy && <span className="status busy">Working</span>}
        </div>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <ToolList tools={server.tools} />
      </div>
    </Modal>
  );
}
