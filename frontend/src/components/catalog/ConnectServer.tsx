"use client";

import { useState } from "react";

import { Modal } from "@/components/Modal";
import type { McpSuggestion } from "@/lib/mcpSuggestions";
import type { McpServerDraft } from "@/lib/types";

interface ConnectServerProps {
  /** A known server that only needs a token, left out for one the user describes. */
  suggestion?: McpSuggestion;
  onAdd: (draft: McpServerDraft) => Promise<void>;
  onClose: () => void;
}

export function ConnectServer({ suggestion, onAdd, onClose }: ConnectServerProps) {
  const [draft, setDraft] = useState({ name: suggestion?.name ?? "", url: suggestion?.url ?? "", token: "" });
  const [connecting, setConnecting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setConnecting(true);
    setError(null);
    try {
      await onAdd({ name: draft.name, url: draft.url.trim(), token: draft.token || undefined });
      onClose();
    } catch (err) {
      setError((err as Error).message);
      setConnecting(false);
    }
  }

  const field = (key: keyof typeof draft) => ({
    className: "input",
    value: draft[key],
    onChange: (e: React.ChangeEvent<HTMLInputElement>) => setDraft((d) => ({ ...d, [key]: e.target.value })),
  });

  return (
    <Modal title={suggestion ? `Connect ${suggestion.title}` : "Connect an MCP server"} onClose={onClose}>
      <form className="modal-body" onSubmit={submit}>
        <p className="hint">Its tools become available to every agent.</p>
        {!suggestion && (
          <>
            <label className="field">
              <span>Name</span>
              <input {...field("name")} placeholder="company-docs" required />
            </label>
            <label className="field">
              <span>URL</span>
              <input {...field("url")} type="url" placeholder="https://example.com/mcp" required />
            </label>
          </>
        )}
        <label className="field">
          <span>{suggestion ? "Access token" : "Access token, if the server asks for one"}</span>
          <input {...field("token")} type="password" autoComplete="off" required={Boolean(suggestion)} />
        </label>
        {suggestion && (
          <p className="hint">
            <a href={suggestion.tokenUrl} target="_blank" rel="noreferrer">
              Get a token from {suggestion.title}
            </a>
          </p>
        )}
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <div className="panel-actions">
          <button className="button" type="submit" disabled={connecting}>
            Connect
          </button>
          {connecting && <span className="status busy">Connecting</span>}
        </div>
      </form>
    </Modal>
  );
}
