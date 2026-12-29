"use client";

import { useState } from "react";

import type { McpSuggestion } from "@/lib/mcpSuggestions";
import type { McpServerDraft } from "@/lib/types";

interface SuggestionFolderProps {
  suggestion: McpSuggestion;
  onAdd: (draft: McpServerDraft) => Promise<void>;
  onAskToken: () => void;
}

export function SuggestionFolder({ suggestion, onAdd, onAskToken }: SuggestionFolderProps) {
  const [connecting, setConnecting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function connect() {
    setConnecting(true);
    setError(null);
    try {
      await onAdd({ name: suggestion.name, url: suggestion.url });
    } catch (err) {
      setError((err as Error).message);
      setConnecting(false);
    }
  }

  return (
    <li className="folder empty">
      <h3 className="folder-tab">{suggestion.title}</h3>
      <div className="folder-body">
        <p>{suggestion.text}</p>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <div className="folder-foot">
          <span className={`status${connecting ? " busy" : ""}`}>{connecting ? "Connecting" : "Not connected"}</span>
          <button
            className="button quiet"
            type="button"
            disabled={connecting}
            aria-label={`Connect ${suggestion.title}`}
            onClick={suggestion.tokenUrl ? onAskToken : connect}
          >
            Connect
          </button>
        </div>
      </div>
    </li>
  );
}
