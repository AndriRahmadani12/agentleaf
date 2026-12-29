"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";

import { api } from "@/lib/api";

const PROMPT_LIMIT = 4000;

const EXAMPLES = [
  "Research a company from public sources and write a one page brief with citations",
  "Answer questions about historical events using Wikipedia, and check every date with a second source",
  "Plan a training curriculum for new data analysts, with a reading list per week",
];

export function AgentComposer() {
  const router = useRouter();
  const field = useRef<HTMLTextAreaElement>(null);
  const [prompt, setPrompt] = useState("");
  const [drafting, setDrafting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function draft(event: React.FormEvent) {
    event.preventDefault();
    setDrafting(true);
    setError(null);
    try {
      const agent = await api.createAgent(prompt.trim());
      router.push(`/agents/${agent.id}`);
    } catch (err) {
      setError((err as Error).message);
      setDrafting(false);
    }
  }

  function pickExample(example: string) {
    setPrompt(example);
    field.current?.focus();
  }

  return (
    <form className="compose" onSubmit={draft}>
      <div className="compose-main">
        <label className="field">
          <span>What should the agent do?</span>
          <textarea
            ref={field}
            className="textarea prose"
            rows={6}
            maxLength={PROMPT_LIMIT}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Describe the job, the sources it may use, and what it should hand back"
            required
          />
        </label>
        <div className="compose-actions">
          <button className="button" type="submit" disabled={drafting || !prompt.trim()}>
            Draft agent
          </button>
          {drafting && <span className="status busy">Drafting the flow</span>}
          {error && <p className="error">{error}</p>}
        </div>
      </div>
      <div className="examples">
        <span className="hint">Or start from an example</span>
        <ul>
          {EXAMPLES.map((example) => (
            <li key={example}>
              <button type="button" className="example" onClick={() => pickExample(example)} disabled={drafting}>
                {example}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </form>
  );
}
