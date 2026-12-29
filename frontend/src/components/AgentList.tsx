"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { AgentSummary } from "@/lib/types";

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });

const count = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

export function AgentList() {
  const [agents, setAgents] = useState<AgentSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listAgents().then(setAgents, (err: Error) => setError(err.message));
  }, []);

  return (
    <section className="shelf" aria-labelledby="shelf-title">
      <div className="shelf-head">
        <h2 id="shelf-title">Your agents</h2>
        {agents && agents.length > 0 && <span className="num hint">{agents.length}</span>}
      </div>
      {error && <p className="error shelf-note">{error}</p>}
      {!error && !agents && <span className="status busy shelf-note">Loading agents</span>}
      {agents?.length === 0 && (
        <p className="shelf-note hint">Agents you draft show up here, ready to open, edit and run.</p>
      )}
      {agents && agents.length > 0 && (
        <ul>
          {agents.map((agent) => (
            <li key={agent.id} className="agent-row">
              <Link href={`/agents/${agent.id}`}>
                <h3>{agent.name}</h3>
                {agent.description && <p>{agent.description}</p>}
                <span className="agent-meta">
                  <span>{count(agent.subagent_count, "subagent")}</span>
                  <span>{count(agent.tool_count, "tool")}</span>
                  <time className="num" dateTime={agent.updated_at}>
                    Edited {dateFormat.format(new Date(agent.updated_at))}
                  </time>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
