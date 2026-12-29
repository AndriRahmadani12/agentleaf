"use client";

import { useState } from "react";

const PROMPT_LIMIT = 4000;

interface RevisePanelProps {
  originalPrompt: string;
  busy: boolean;
  onRevise: (prompt: string) => Promise<boolean>;
}

export function RevisePanel({ originalPrompt, busy, onRevise }: RevisePanelProps) {
  const [prompt, setPrompt] = useState("");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (await onRevise(prompt.trim())) setPrompt("");
  }

  return (
    <form className="run-form" onSubmit={submit}>
      <div className="panel-title">
        <h2>Change by asking</h2>
        <p>Describe the change and the flow is redrawn. Parts you do not mention stay as they are.</p>
      </div>
      <label className="field">
        <span>What should change?</span>
        <textarea
          className="textarea prose"
          rows={5}
          maxLength={PROMPT_LIMIT}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Add a subagent that checks every claim against its source page"
        />
      </label>
      <div className="panel-actions">
        <button className="button" type="submit" disabled={busy || !prompt.trim()}>
          Apply change
        </button>
        {busy && <span className="status busy">Redrawing the flow</span>}
      </div>
      <hr />
      <div className="field">
        <span>First drafted from</span>
        <p className="quote">{originalPrompt}</p>
      </div>
    </form>
  );
}
