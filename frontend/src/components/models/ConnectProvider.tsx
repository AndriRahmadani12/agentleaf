"use client";

import { useState } from "react";

import { Modal } from "@/components/Modal";
import type { ProviderPreset } from "@/lib/providerPresets";
import type { ModelProviderDraft } from "@/lib/types";

const KINDS: { id: ModelProviderDraft["kind"]; label: string }[] = [
  { id: "openai", label: "OpenAI, or a service compatible with it" },
  { id: "azure", label: "Azure OpenAI" },
  { id: "anthropic", label: "Anthropic" },
  { id: "google", label: "Google Gemini" },
];

const URL_EXAMPLE = {
  openai: "https://example.com/v1",
  azure: "https://my-resource.openai.azure.com",
  anthropic: "https://api.anthropic.com",
  google: "",
};

interface ConnectProviderProps {
  /** Left out for a provider the user describes. */
  preset?: ProviderPreset;
  onConnect: (draft: ModelProviderDraft) => Promise<void>;
  onClose: () => void;
}

export function ConnectProvider({ preset, onConnect, onClose }: ConnectProviderProps) {
  const [draft, setDraft] = useState({ name: preset?.name ?? "", url: preset?.base_url ?? "", key: "", version: "" });
  const [kind, setKind] = useState(preset?.kind ?? "openai");
  const [connecting, setConnecting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const needsKey = preset ? Boolean(preset.keyUrl) : kind !== "openai";
  const asksKey = !preset || needsKey;
  const asksUrl = preset ? preset.asksUrl : kind !== "google";

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setConnecting(true);
    setError(null);
    try {
      await onConnect({
        name: draft.name,
        kind,
        base_url: (kind !== "google" && draft.url.trim()) || undefined,
        api_version: (kind === "azure" && draft.version.trim()) || undefined,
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
        {!preset && (
          <label className="field">
            <span>Works like</span>
            <select
              className="select"
              value={kind}
              onChange={(e) => setKind(e.target.value as ModelProviderDraft["kind"])}
            >
              {KINDS.map((k) => (
                <option key={k.id} value={k.id}>
                  {k.label}
                </option>
              ))}
            </select>
          </label>
        )}
        {!preset && (
          <label className="field">
            <span>Name</span>
            <input {...field("name")} placeholder="company-llm" required />
          </label>
        )}
        {asksUrl && (
          <label className="field">
            <span>{kind === "anthropic" ? "URL, empty for Anthropic itself" : "URL"}</span>
            <input {...field("url")} type="url" placeholder={URL_EXAMPLE[kind]} required={kind !== "anthropic"} />
          </label>
        )}
        {kind === "azure" && (
          <label className="field">
            <span>API version, empty for the current one</span>
            <input {...field("version")} placeholder="2024-10-21" />
          </label>
        )}
        {asksKey && (
          <label className="field">
            <span>{needsKey ? "API key" : "API key, if it asks for one"}</span>
            <input {...field("key")} type="password" autoComplete="off" required={needsKey} />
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
