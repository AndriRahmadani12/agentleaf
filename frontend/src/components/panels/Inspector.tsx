"use client";

import { useEffect, useRef, useState } from "react";

import { MAIN_ID, agentKeyOf, toolsOf } from "@/lib/spec";
import { mentionTools, unmentionedTools } from "@/lib/toolMention";
import { toolLabel } from "@/lib/tools";
import type { AgentSpec, ModelCatalog, SubAgentSpec, ToolInfo } from "@/lib/types";

import { AgentTools } from "./AgentTools";
import { ModelField } from "./ModelField";

const NAME_LIMIT = 120;

interface InspectorProps {
  spec: AgentSpec;
  catalog: ToolInfo[];
  models: ModelCatalog;
  selectedId: string;
  /** Tools given to any agent since the page opened. */
  newTools: string[];
  onSpec: (update: (spec: AgentSpec) => AgentSpec) => void;
  onToggleTool: (agentKey: string, tool: string, on: boolean) => void;
  onRenameSubagent: (from: string, to: string) => string | null;
  onRemoveNode: (id: string) => void;
  onDeleteAgent: () => void;
}

export function Inspector(props: InspectorProps) {
  const { selectedId } = props;
  if (selectedId.startsWith("tool:")) return <ToolInspector {...props} tool={selectedId.slice(5)} />;
  const key = agentKeyOf(selectedId);
  const subagent = props.spec.subagents.find((s) => s.name === key);
  if (subagent) return <SubagentInspector {...props} subagent={subagent} />;
  return <MainInspector {...props} />;
}

function useToolMention(
  agent: Pick<SubAgentSpec, "instructions" | "tools">,
  newTools: string[],
  onChange: (instructions: string) => void,
) {
  const field = useRef<HTMLTextAreaElement>(null);
  const unmentioned = unmentionedTools(
    agent.instructions,
    agent.tools.filter((t) => newTools.includes(t)),
  );
  function onMention() {
    onChange(mentionTools(agent.instructions, unmentioned));
    // after the new text has rendered, so the reader lands on it
    requestAnimationFrame(() => {
      field.current?.focus();
      field.current?.scrollTo(0, field.current.scrollHeight);
    });
  }
  return { field, unmentioned, onMention };
}

function MainInspector({ spec, catalog, models, newTools, onSpec, onToggleTool, onDeleteAgent }: InspectorProps) {
  const setInstructions = (instructions: string) => onSpec((s) => ({ ...s, instructions }));
  const { field, unmentioned, onMention } = useToolMention(spec, newTools, setInstructions);
  const defaultModel = models.default_ref ?? models.env_model;
  return (
    <>
      <div className="panel-title">
        <h2>Main agent</h2>
        <p>Receives the request, plans, and delegates to subagents.</p>
      </div>
      <label className="field">
        <span>Name</span>
        <input
          className="input"
          maxLength={NAME_LIMIT}
          value={spec.name}
          onChange={(e) => onSpec((s) => ({ ...s, name: e.target.value }))}
        />
      </label>
      <label className="field">
        <span>What it does</span>
        <textarea
          className="textarea"
          rows={3}
          value={spec.description}
          onChange={(e) => onSpec((s) => ({ ...s, description: e.target.value }))}
        />
      </label>
      <label className="field">
        <span>Instructions</span>
        <textarea
          className="textarea prose"
          rows={14}
          ref={field}
          value={spec.instructions}
          onChange={(e) => setInstructions(e.target.value)}
        />
      </label>
      <ModelField
        models={models}
        value={spec.model}
        fallback={defaultModel ? `Default, ${defaultModel}` : "Default model"}
        onChange={(model) => onSpec((s) => ({ ...s, model }))}
      />
      <label className="check">
        <input
          type="checkbox"
          checked={spec.planning}
          onChange={(e) => onSpec((s) => ({ ...s, planning: e.target.checked }))}
        />
        <span>
          Keep a todo list while working
          <small>The plan shows up in the run notebook as it changes.</small>
        </span>
      </label>
      <AgentTools
        agent={spec.name}
        catalog={catalog}
        selected={spec.tools}
        unmentioned={unmentioned}
        onMention={onMention}
        onToggle={(tool, on) => onToggleTool(MAIN_ID, tool, on)}
      />
      <hr />
      <div className="panel-actions">
        <button className="button danger" type="button" onClick={onDeleteAgent}>
          Delete agent
        </button>
      </div>
    </>
  );
}

function SubagentInspector({
  subagent,
  catalog,
  models,
  newTools,
  onSpec,
  onToggleTool,
  onRenameSubagent,
  onRemoveNode,
}: InspectorProps & { subagent: SubAgentSpec }) {
  const [name, setName] = useState(subagent.name);
  const [nameError, setNameError] = useState<string | null>(null);
  useEffect(() => {
    setName(subagent.name);
  }, [subagent.name]);

  const patch = (update: Partial<SubAgentSpec>) =>
    onSpec((s) => ({ ...s, subagents: s.subagents.map((x) => (x.name === subagent.name ? { ...x, ...update } : x)) }));
  const { field, unmentioned, onMention } = useToolMention(subagent, newTools, (instructions) =>
    patch({ instructions }),
  );

  function commitName() {
    const problem = onRenameSubagent(subagent.name, name);
    setNameError(problem);
    if (problem) setName(subagent.name);
  }

  return (
    <>
      <div className="panel-title">
        <h2>Subagent</h2>
        <p>Works on one delegated task in isolation and reports back.</p>
      </div>
      <label className="field">
        <span>Name</span>
        <input
          className="input"
          value={name}
          onChange={(e) => setName(e.target.value)}
          onBlur={commitName}
          onKeyDown={(e) => e.key === "Enter" && commitName()}
        />
        {nameError && <span className="error">{nameError}</span>}
      </label>
      <label className="field">
        <span>When to delegate here</span>
        <textarea
          className="textarea"
          rows={3}
          value={subagent.description}
          onChange={(e) => patch({ description: e.target.value })}
        />
      </label>
      <label className="field">
        <span>Instructions</span>
        <textarea
          className="textarea prose"
          rows={12}
          ref={field}
          value={subagent.instructions}
          onChange={(e) => patch({ instructions: e.target.value })}
        />
      </label>
      <ModelField
        models={models}
        value={subagent.model}
        fallback="Same as the main agent"
        onChange={(model) => patch({ model })}
      />
      <AgentTools
        agent={subagent.name}
        catalog={catalog}
        selected={subagent.tools}
        unmentioned={unmentioned}
        onMention={onMention}
        onToggle={(tool, on) => onToggleTool(subagent.name, tool, on)}
      />
      <hr />
      <div className="panel-actions">
        <button className="button danger" type="button" onClick={() => onRemoveNode(`sub:${subagent.name}`)}>
          Remove subagent
        </button>
      </div>
    </>
  );
}

function ToolInspector({ spec, catalog, tool, onToggleTool, onRemoveNode }: InspectorProps & { tool: string }) {
  const info = catalog.find((t) => t.name === tool);
  const agents = [{ key: MAIN_ID, label: spec.name }, ...spec.subagents.map((s) => ({ key: s.name, label: s.name }))];
  return (
    <>
      <div className="panel-title">
        <h2>{toolLabel(tool)}</h2>
        {info?.server && <p>From {info.server}</p>}
        <p>{info?.description ?? "This tool is not in the catalog anymore. Remove it before saving."}</p>
      </div>
      <fieldset className="field fieldset">
        <span>Used by</span>
        {agents.map((agent) => (
          <label key={agent.key} className="check">
            <input
              type="checkbox"
              checked={toolsOf(spec, agent.key).includes(tool)}
              onChange={(e) => onToggleTool(agent.key, tool, e.target.checked)}
            />
            <span>{agent.label}</span>
          </label>
        ))}
      </fieldset>
      <p className="hint">You can also drag from the tool to an agent on the canvas.</p>
      <hr />
      <div className="panel-actions">
        <button className="button danger" type="button" onClick={() => onRemoveNode(`tool:${tool}`)}>
          Remove from canvas
        </button>
      </div>
    </>
  );
}
