"use client";

import { useState } from "react";

import { Folder } from "@/components/catalog/Folder";
import { useModels } from "@/hooks/useModels";
import { PROVIDER_PRESETS, isConnected, type ProviderPreset } from "@/lib/providerPresets";
import type { ModelProviderDraft } from "@/lib/types";

import { ConnectProvider } from "./ConnectProvider";
import { DefaultModel } from "./DefaultModel";
import { PresetFolder } from "./PresetFolder";
import { ProviderDrawer } from "./ProviderDrawer";

export function ModelsView() {
  const { providers, catalog, error, connect, disconnect, addModel, removeModel, setDefault } = useModels();
  const [connecting, setConnecting] = useState<{ preset?: ProviderPreset } | null>(null);
  const [openId, setOpenId] = useState<string | null>(null);

  async function connectAndOpen(draft: ModelProviderDraft) {
    const provider = await connect(draft);
    setConnecting(null);
    setOpenId(provider.id);
  }

  const presets = providers ? PROVIDER_PRESETS.filter((p) => !isConnected(p, providers)) : [];
  const open = providers?.find((p) => p.id === openId);

  return (
    <>
      <header className="catalog-head">
        <div>
          <h1>Models</h1>
          <p>Connect a provider, then pick the models your agents can use.</p>
        </div>
        <button className="button" type="button" onClick={() => setConnecting({})} disabled={!providers}>
          Connect another provider
        </button>
      </header>

      {error && <p className="error">{error}</p>}
      {!error && !providers && <span className="status busy">Loading the models</span>}

      {catalog && <DefaultModel catalog={catalog} onChange={setDefault} />}
      {providers && (
        <section className="catalog-section" aria-labelledby="providers-title">
          <h2 id="providers-title">Providers</h2>
          <ul className="folders">
            {providers.map((p) => (
              <Folder
                key={p.id}
                name={p.name}
                slips={p.models}
                slipsLabel="Models"
                emptyText="No models picked yet"
                url={p.base_url}
                onOpen={() => setOpenId(p.id)}
              />
            ))}
            {presets.map((preset) => (
              <PresetFolder key={preset.name} preset={preset} onConnect={() => setConnecting({ preset })} />
            ))}
          </ul>
        </section>
      )}

      {connecting && (
        <ConnectProvider preset={connecting.preset} onConnect={connectAndOpen} onClose={() => setConnecting(null)} />
      )}
      {open && (
        <ProviderDrawer
          provider={open}
          onAddModel={addModel}
          onRemoveModel={removeModel}
          onDisconnect={disconnect}
          onClose={() => setOpenId(null)}
        />
      )}
    </>
  );
}
