"use client";

import { useState } from "react";

import type { ModelCatalog } from "@/lib/types";

import { ModelOptions } from "./ModelOptions";

interface DefaultModelProps {
  catalog: ModelCatalog;
  onChange: (ref: string | null) => Promise<void>;
}

export function DefaultModel({ catalog, onChange }: DefaultModelProps) {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function change(ref: string) {
    setSaving(true);
    setError(null);
    try {
      await onChange(ref || null);
    } catch (err) {
      setError((err as Error).message);
    }
    setSaving(false);
  }

  return (
    <section className="default-model">
      <div>
        <h2 id="default-model">Default model</h2>
        <p className="hint" id="default-model-hint">
          Drafts new agents, and runs every agent that has no model of its own.
        </p>
      </div>
      <div className="field">
        <select
          className="select"
          aria-labelledby="default-model"
          aria-describedby="default-model-hint"
          value={catalog.default_ref ?? ""}
          disabled={saving}
          onChange={(e) => change(e.target.value)}
        >
          {catalog.env_model ? (
            <option value="">{catalog.env_model}, from the server settings</option>
          ) : (
            <option value="" disabled>
              {catalog.models.length ? "Pick a model" : "No models yet"}
            </option>
          )}
          <ModelOptions models={catalog.models} />
        </select>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </div>
    </section>
  );
}
