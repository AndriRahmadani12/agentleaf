"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import { dateFormat } from "@/lib/format";
import type { ConversationSummary } from "@/lib/types";

interface HistoryPanelProps {
  agentId: string;
  currentId: string | null;
  running: boolean;
  onOpen: (id: string) => void;
  onDeleted: (id: string) => void;
}

export function HistoryPanel({ agentId, currentId, running, onOpen, onDeleted }: HistoryPanelProps) {
  const [conversations, setConversations] = useState<ConversationSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listConversations(agentId).then(setConversations, (err: Error) => setError(err.message));
  }, [agentId, currentId, running]);

  async function remove({ id, title }: ConversationSummary) {
    if (!window.confirm(`Delete "${title}"? Its documents stay.`)) return;
    try {
      await api.deleteConversation(id);
      setConversations((all) => all?.filter((c) => c.id !== id) ?? null);
      onDeleted(id);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <>
      <div className="panel-title">
        <h2>History</h2>
        <p>Open a conversation to read it again or carry on.</p>
      </div>
      {error && <p className="error">{error}</p>}
      {!error && !conversations && <span className="status busy">Loading conversations</span>}
      {conversations?.length === 0 && <p className="hint">Nothing here yet. Ask the agent something to begin.</p>}
      {conversations && conversations.length > 0 && (
        <ul className="doc-list">
          {conversations.map((conversation) => (
            <li key={conversation.id} className="history-item">
              <button
                type="button"
                className="doc-link"
                aria-current={conversation.id === currentId || undefined}
                disabled={running}
                onClick={() => onOpen(conversation.id)}
              >
                <span className="doc-link-title">{conversation.title}</span>
                <span className="agent-meta">
                  <time className="num" dateTime={conversation.updated_at}>
                    {dateFormat.format(new Date(conversation.updated_at))}
                  </time>
                  {conversation.id === currentId && <span className="status ok">Open now</span>}
                </span>
              </button>
              <button
                type="button"
                className="link-button"
                aria-label={`Delete ${conversation.title}`}
                disabled={running}
                onClick={() => remove(conversation)}
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
