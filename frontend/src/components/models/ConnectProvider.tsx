"use client";

import { useState } from "react";

import { Modal } from "@/components/Modal";
import type { ProviderPreset } from "@/lib/providerPresets";
import type { ModelProviderDraft } from "@/lib/types";

interface ConnectProviderProps {
  /** Left out for a provider the user describes. */
  preset?: ProviderPreset;
  onConnect: (draft: ModelProviderDraft) => Promise<void>;
  onClose: () => void;
}

export function ConnectProvider({ preset, onConnect, onClose }: ConnectProviderProps) {
  const [draft, setDraft] = useState({ name: preset?.name ?? "", url: preset?.base_url ?? "", key: "" });
  const [connecting, setConnecting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const local = preset && !preset.keyUrl;

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setConnecting(true);
    setError(null);
    try {
      await onConnect({
        name: draft.name,
        kind: preset?.kind ?? "openai",
        base_url: draft.url.trim() || undefined,
        api_key: draft.key || undefined,
      });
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
    <Modal title={preset ? `Connect ${preset.title}` : "Connect another provider"} onClose={onClose}>
      <form className="modal-body" onSubmit={submit}>
        {!preset && <p className="hint">Any service that speaks the OpenAI protocol works.</p>}
        {!preset && (
          <label className="field">
            <span>Name</span>
            <input {...field("name")} placeholder="company-llm" required />
          </label>
        )}
        {(!preset || local) && (
          <label className="field">
            <span>URL</span>
            <input {...field("url")} type="url" placeholder="https://example.com/v1" required />
          </label>
        )}
        {!local && (
          <label className="field">
            <span>{preset ? "API key" : "API key, if it asks for one"}</span>
            <input {...field("key")} type="password" autoComplete="off" required={Boolean(preset)} />
          </label>
        )}
        {preset?.keyUrl && (
          <p className="hint">
            <a href={preset.keyUrl} target="_blank" rel="noreferrer">
              Get a key from {preset.title}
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
