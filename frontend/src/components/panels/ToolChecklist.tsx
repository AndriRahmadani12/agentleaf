import Link from "next/link";

import { groupTools, toolLabel } from "@/lib/tools";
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
      {groupTools(catalog).map((group) => (
        <div key={group.title} className="tool-group" role="group" aria-label={group.title}>
          <h3>{group.title}</h3>
          {group.tools.map((tool) => (
            <label key={tool.name} className="check">
              <input
                type="checkbox"
                checked={selected.includes(tool.name)}
                onChange={(e) => onToggle(tool.name, e.target.checked)}
              />
              <span>
                {toolLabel(tool.name)}
                <small className="clamp">{tool.description}</small>
              </span>
            </label>
          ))}
        </div>
      ))}
      <p className="hint">
        Add more tools in the <Link href="/catalog">catalog</Link>.
      </p>
    </fieldset>
  );
}
