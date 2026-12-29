"use client";

import Link from "next/link";
import { useState } from "react";

import { Modal } from "@/components/Modal";
import { profileOf } from "@/lib/toolProfiles";
import { groupTools, toolLabel } from "@/lib/tools";
import type { ToolInfo } from "@/lib/types";

interface ToolPickerProps {
  title: string;
  catalog: ToolInfo[];
  selected: string[];
  onToggle: (tool: string, on: boolean) => void;
  onClose: () => void;
}

export function ToolPicker({ title, catalog, selected, onToggle, onClose }: ToolPickerProps) {
  const [query, setQuery] = useState("");
  const [initial] = useState(selected);

  const needle = query.trim().toLowerCase();
  const matches = catalog.filter((t) => `${t.name} ${profileOf(t).text}`.toLowerCase().includes(needle));

  return (
    <Modal title={title} drawer onClose={onClose}>
      <div className="modal-body">
        <input
          className="input"
          type="search"
          aria-label="Search tools"
          placeholder="Search tools"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        {matches.length === 0 && <p className="hint">No tool matches. Try another word.</p>}
        {groupTools(matches).map((group) => {
          const used = group.tools.filter((t) => selected.includes(t.name)).length;
          const open = needle !== "" || !group.tools[0].server || group.tools.some((t) => initial.includes(t.name));
          return (
            // a new key applies the default again when a search starts or ends
            <details key={`${group.title} ${needle !== ""}`} className="tool-drawer" open={open}>
              <summary>
                <h3>{group.title}</h3>
                <span className="hint num">
                  {used > 0 ? `${used} of ${group.tools.length} in use` : `${group.tools.length} available`}
                </span>
              </summary>
              {group.tools.map((tool) => (
                <label key={tool.name} className="check">
                  <input
                    type="checkbox"
                    checked={selected.includes(tool.name)}
                    onChange={(e) => onToggle(tool.name, e.target.checked)}
                  />
                  <span>
                    {toolLabel(tool.name)}
                    <small className="clamp">{profileOf(tool).text}</small>
                  </span>
                </label>
              ))}
            </details>
          );
        })}
        <p className="hint">
          Connect more servers in the <Link href="/catalog">catalog</Link>.
        </p>
      </div>
    </Modal>
  );
}
