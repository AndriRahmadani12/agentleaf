"use client";

import { useState } from "react";

import { Modal } from "@/components/Modal";
import type { ModelProvider } from "@/lib/types";

import { ModelPicker } from "./ModelPicker";

interface ProviderDrawerProps {
  provider: ModelProvider;
  onAddModel: (id: string, model: string) => Promise<void>;
  onRemoveModel: (id: string, model: string) => Promise<void>;
  onDisconnect: (id: string) => Promise<void>;
  onClose: () => void;
}

export function ProviderDrawer({ provider, onAddModel, onRemoveModel, onDisconnect, onClose }: ProviderDrawerProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(question: string, action: () => Promise<void>) {
    if (!window.confirm(`${question} Agents that use it cannot run until you pick another model for them.`)) return;
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError((err as Error).message);
    }
    setBusy(false);
  }

  return (
    <Modal title={provider.name} drawer onClose={onClose}>
      <div className="modal-body">
        <p className="agent-meta">
          {provider.base_url && <span className="mcp-url">{provider.base_url}</span>}
          {provider.api_version && <span>API version {provider.api_version}</span>}
          <span>{provider.has_key ? "Uses an API key" : "No API key"}</span>
        </p>
        <div className="panel-actions">
          <button
            className="button danger"
            type="button"
            disabled={busy}
            onClick={() => run(`Disconnect ${provider.name}?`, () => onDisconnect(provider.id))}
          >
            Disconnect
          </button>
          {busy && <span className="status busy">Working</span>}
        </div>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <section className="tool-group">
          <h3>Ready to use</h3>
          {provider.models.length === 0 && <p className="hint">Nothing yet. Add a model below.</p>}
          <ul className="model-rows">
            {provider.models.map((model) => (
              <li key={model}>
                <span>{model}</span>
                <button
                  className="link-button"
                  type="button"
                  disabled={busy}
                  aria-label={`Remove ${model}`}
                  onClick={() => run(`Remove ${model}?`, () => onRemoveModel(provider.id, model))}
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
        </section>
        <ModelPicker provider={provider} onAdd={(model) => onAddModel(provider.id, model)} />
      </div>
    </Modal>
  );
}
