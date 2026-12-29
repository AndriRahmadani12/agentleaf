"use client";

import { useState } from "react";

import { ToolIcon } from "@/components/catalog/ToolIcon";
import { toolLook } from "@/lib/toolProfiles";
import { toolList } from "@/lib/toolMention";
import { toolLabel, toolServer } from "@/lib/tools";
import type { ToolInfo } from "@/lib/types";

import { ToolPicker } from "./ToolPicker";

interface AgentToolsProps {
  /** Who gets the tools, shown as the title of the picker. */
  agent: string;
  catalog: ToolInfo[];
  selected: string[];
  /** Tools just added that the agent's instructions do not name yet. */
  unmentioned: string[];
  onMention: () => void;
  onToggle: (tool: string, on: boolean) => void;
}

export function AgentTools({ agent, catalog, selected, unmentioned, onMention, onToggle }: AgentToolsProps) {
  const [picking, setPicking] = useState(false);
  const known = new Set(catalog.map((t) => t.name));

  return (
    <section className="field" aria-label="Tools">
      <span>Tools</span>
      {selected.length === 0 && <p className="hint">None yet. This agent works with what it already knows.</p>}
      <ul className="agent-tools">
        {selected.map((name) => {
          const look = toolLook(name);
          return (
            <li key={name}>
              <span className={`tool-icon ${look.purpose}`}>
                <ToolIcon name={look.icon} size={18} />
              </span>
              <span className="agent-tool-name">
                {toolLabel(name)}
                {toolServer(name) && <small>From {toolServer(name)}</small>}
                {!known.has(name) && <small className="error">Not in the catalog anymore</small>}
              </span>
              <button
                className="link-button"
                type="button"
                aria-label={`Remove ${toolLabel(name)}`}
                onClick={() => onToggle(name, false)}
              >
                Remove
              </button>
            </li>
          );
        })}
      </ul>
      {unmentioned.length > 0 && (
        <div className="tool-mention" role="status">
          <p>Agents often skip a tool their instructions do not name. Tell this one to use {toolList(unmentioned)}?</p>
          <button className="button" type="button" onClick={onMention}>
            Add to instructions
          </button>
        </div>
      )}
      <div className="panel-actions">
        <button className="button quiet" type="button" onClick={() => setPicking(true)}>
          Add tools
        </button>
      </div>
      {picking && (
        <ToolPicker
          title={`Tools for ${agent}`}
          catalog={catalog}
          selected={selected}
          onToggle={onToggle}
          onClose={() => setPicking(false)}
        />
      )}
    </section>
  );
}
