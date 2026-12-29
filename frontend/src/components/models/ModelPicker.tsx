"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { ModelProvider } from "@/lib/types";

// a provider can offer hundreds, searching is faster than scrolling
const SHOWN = 40;

interface ModelPickerProps {
  provider: ModelProvider;
  onAdd: (model: string) => Promise<void>;
}

export function ModelPicker({ provider, onAdd }: ModelPickerProps) {
  const [offered, setOffered] = useState<string[] | null>(null);
  const [query, setQuery] = useState("");
  const [trying, setTrying] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refused, setRefused] = useState<{ model: string; reason: string } | null>(null);

  useEffect(() => {
    api.listOfferedModels(provider.id).then(setOffered, (err: Error) => {
      setOffered([]);
      setError(err.message);
    });
  }, [provider.id]);

  async function add(model: string) {
    setTrying(model);
    setRefused(null);
    try {
      await onAdd(model);
    } catch (err) {
      setRefused({ model, reason: (err as Error).message });
    }
    setTrying(null);
  }

  const typed = query.trim();
  const available = (offered ?? []).filter((m) => !provider.models.includes(m));
  const matches = available.filter((m) => m.toLowerCase().includes(typed.toLowerCase()));
  const hidden = matches.length - SHOWN;
  const canAddTyped = typed && !available.includes(typed) && !provider.models.includes(typed);

  const row = (model: string) => (
    <li key={model}>
      <span>{model}</span>
      {trying === model ? (
        <span className="status busy">Trying it out</span>
      ) : (
        <button
          className="link-button"
          type="button"
          disabled={trying !== null}
          aria-label={`Add ${model}`}
          onClick={() => add(model)}
        >
          Add
        </button>
      )}
      {refused?.model === model && (
        <p className="error" role="alert">
          {refused.reason}
        </p>
      )}
    </li>
  );

  return (
    <section className="tool-group">
      <h3>Add a model</h3>
      <input
        className="input"
        type="search"
        aria-label="Search models, or type a model ID"
        placeholder="Search, or type a model ID"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!offered && <span className="status busy">Asking what it offers</span>}
      {offered?.length === 0 && !typed && (
        <p className="hint">This provider did not send a list. Type the ID of the model you want.</p>
      )}
      <ul className="model-rows">
        {matches.slice(0, SHOWN).map(row)}
        {offered && canAddTyped && row(typed)}
      </ul>
      {hidden > 0 && <p className="hint">{hidden} more, search to narrow them down.</p>}
    </section>
  );
}
