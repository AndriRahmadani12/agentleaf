"use client";

import { useEffect, useState } from "react";

import { AgentCard } from "@/components/AgentCard";
import { api } from "@/lib/api";
import type { AgentSummary } from "@/lib/types";

const STEPS = [
  {
    title: "Describe",
    text: "Say what the agent should do. A main agent, its subagents and their tools are drafted for you.",
  },
  {
    title: "Shape",
    text: "Drag tools onto agents, rewrite instructions, or ask for a change in plain words.",
  },
  {
    title: "Run",
    text: "Every plan, delegation and tool call lands in the run notebook as it happens.",
  },
];

export function AgentList() {
  const [agents, setAgents] = useState<AgentSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listAgents().then(setAgents, (err: Error) => setError(err.message));
  }, []);

  if (agents?.length === 0) return <FirstSteps />;
  return (
    <section className="agents" aria-labelledby="agents-title">
      <div className="agents-head">
        <h2 id="agents-title">Your agents</h2>
        {agents && <span className="num hint">{agents.length}</span>}
      </div>
      {error && <p className="error">{error}</p>}
      {!error && !agents && <span className="status busy">Loading agents</span>}
      {agents && (
        <ul className="agent-cards">
          {agents.map((agent) => (
            <AgentCard key={agent.id} agent={agent} />
          ))}
        </ul>
      )}
    </section>
  );
}

function FirstSteps() {
  return (
    <section className="agents" aria-labelledby="steps-title">
      <h2 id="steps-title">How your first agent comes together</h2>
      <ol className="steps">
        {STEPS.map((step, i) => (
          <li key={step.title}>
            <span className="step-number num">{i + 1}</span>
            <div>
              <h3>{step.title}</h3>
              <p>{step.text}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
