import { ModelOptions } from "@/components/models/ModelOptions";
import type { ModelCatalog } from "@/lib/types";

interface ModelFieldProps {
  models: ModelCatalog;
  value: string | null;
  /** What happens when no model is picked. */
  fallback: string;
  onChange: (ref: string | null) => void;
}

export function ModelField({ models, value, fallback, onChange }: ModelFieldProps) {
  const gone = value !== null && !models.models.some((m) => m.ref === value);
  return (
    <label className="field">
      <span>Model</span>
      <select className="select" value={value ?? ""} onChange={(e) => onChange(e.target.value || null)}>
        <option value="">{fallback}</option>
        {gone && <option value={value}>{value}, not connected</option>}
        <ModelOptions models={models.models} />
      </select>
      {gone && <span className="error">This model is not connected anymore. Pick another one.</span>}
    </label>
  );
}
