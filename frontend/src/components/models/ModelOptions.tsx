import type { ModelInfo } from "@/lib/types";

export function ModelOptions({ models }: { models: ModelInfo[] }) {
  return [...new Set(models.map((m) => m.provider))].map((provider) => (
    <optgroup key={provider} label={provider}>
      {models
        .filter((m) => m.provider === provider)
        .map((m) => (
          <option key={m.ref} value={m.ref}>
            {m.model}
          </option>
        ))}
    </optgroup>
  ));
}
