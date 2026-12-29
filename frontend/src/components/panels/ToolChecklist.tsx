import type { ToolInfo } from "@/lib/types";

interface ToolChecklistProps {
  catalog: ToolInfo[];
  selected: string[];
  onToggle: (tool: string, on: boolean) => void;
}

export function ToolChecklist({ catalog, selected, onToggle }: ToolChecklistProps) {
  return (
    <fieldset className="field fieldset">
      <span>Tools it can use</span>
      {catalog.map((tool) => (
        <label key={tool.name} className="check">
          <input
            type="checkbox"
            checked={selected.includes(tool.name)}
            onChange={(e) => onToggle(tool.name, e.target.checked)}
          />
          <span>
            {tool.name}
            <small>{tool.description}</small>
          </span>
        </label>
      ))}
    </fieldset>
  );
}
