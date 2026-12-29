"use client";

import { useState } from "react";

import { MCP_SUGGESTIONS } from "@/lib/mcpSuggestions";
import type { McpServerDraft } from "@/lib/types";

const EMPTY = { name: "", url: "", token: "" };

interface AddMcpServerProps {
  /** URLs already in the catalog, their suggestions are hidden. */
  taken: string[];
  onAdd: (draft: McpServerDraft) => Promise<void>;
}

export function AddMcpServer({ taken, onAdd }: AddMcpServerProps) {
  const [draft, setDraft] = useState(EMPTY);
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const suggestions = MCP_SUGGESTIONS.filter((s) => !taken.includes(s.url));

  async function add(server: McpServerDraft): Promise<boolean> {
    setAdding(true);
    setError(null);
    try {
      await onAdd(server);
      return true;
    } catch (err) {
      setError((err as Error).message);
      return false;
    } finally {
      setAdding(false);
    }
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (await add({ name: draft.name, url: draft.url.trim(), token: draft.token || undefined })) setDraft(EMPTY);
  }

  const field = (key: keyof typeof EMPTY) => ({
    className: "input",
    value: draft[key],
    onChange: (e: React.ChangeEvent<HTMLInputElement>) => setDraft((d) => ({ ...d, [key]: e.target.value })),
  });

  return (
    <aside className="shelf" aria-labelledby="add-title">
      <div className="shelf-head">
        <h2 id="add-title">Add an MCP server</h2>
      </div>
      <form className="add-server" onSubmit={submit}>
        <label className="field">
          <span>Name</span>
          <input {...field("name")} placeholder="company-docs" required />
        </label>
        <label className="field">
          <span>URL</span>
          <input {...field("url")} type="url" placeholder="https://example.com/mcp" required />
        </label>
        <label className="field">
          <span>Access token, if the server asks for one</span>
          <input {...field("token")} type="password" autoComplete="off" />
        </label>
        <div className="panel-actions">
          <button className="button" type="submit" disabled={adding}>
            Add server
          </button>
          {adding && <span className="status busy">Connecting</span>}
        </div>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </form>
      {suggestions.length > 0 && (
        <ul className="suggestions" aria-label="Servers to try">
          {suggestions.map((s) => (
            <li key={s.url}>
              <div>
                <h3>{s.title}</h3>
                <p>{s.text}</p>
              </div>
              <button
                className="button quiet"
                type="button"
                disabled={adding}
                aria-label={`Add ${s.title}`}
                onClick={() => add({ name: s.name, url: s.url })}
              >
                Add
              </button>
            </li>
          ))}
        </ul>
      )}
    </aside>
  );
}
