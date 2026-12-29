import type { ProviderPreset } from "@/lib/providerPresets";

export function PresetFolder({ preset, onConnect }: { preset: ProviderPreset; onConnect: () => void }) {
  return (
    <li className="folder empty">
      <h3 className="folder-tab">{preset.title}</h3>
      <div className="folder-body">
        <p>{preset.text}</p>
        <div className="folder-foot">
          <span className="status">Not connected</span>
          <button className="button quiet" type="button" aria-label={`Connect ${preset.title}`} onClick={onConnect}>
            Connect
          </button>
        </div>
      </div>
    </li>
  );
}
