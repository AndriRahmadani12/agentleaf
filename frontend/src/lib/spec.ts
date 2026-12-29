import type { AgentSpec, Layout, SubAgentSpec } from "./types";

export const MAIN_ID = "main";
export const subId = (name: string) => `sub:${name}`;
export const toolId = (name: string) => `tool:${name}`;

/** Agent keys are MAIN_ID for the main agent and the subagent name otherwise. */
export type AgentKey = string;

export function agentKeyOf(nodeId: string): AgentKey | null {
  if (nodeId === MAIN_ID) return MAIN_ID;
  return nodeId.startsWith("sub:") ? nodeId.slice(4) : null;
}

export function slugify(value: string): string {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

function mapAgent(spec: AgentSpec, key: AgentKey, update: (tools: string[]) => string[]): AgentSpec {
  if (key === MAIN_ID) return { ...spec, tools: update(spec.tools) };
  return {
    ...spec,
    subagents: spec.subagents.map((s) => (s.name === key ? { ...s, tools: update(s.tools) } : s)),
  };
}

export function toolsOf(spec: AgentSpec, key: AgentKey): string[] {
  if (key === MAIN_ID) return spec.tools;
  return spec.subagents.find((s) => s.name === key)?.tools ?? [];
}

export function assignTool(spec: AgentSpec, key: AgentKey, tool: string): AgentSpec {
  return mapAgent(spec, key, (tools) => (tools.includes(tool) ? tools : [...tools, tool]));
}

export function unassignTool(spec: AgentSpec, key: AgentKey, tool: string): AgentSpec {
  return mapAgent(spec, key, (tools) => tools.filter((t) => t !== tool));
}

export function removeToolEverywhere(spec: AgentSpec, tool: string): AgentSpec {
  return [MAIN_ID, ...spec.subagents.map((s) => s.name)].reduce((acc, key) => unassignTool(acc, key, tool), spec);
}

export function addSubagent(spec: AgentSpec): { spec: AgentSpec; name: string } {
  const taken = new Set(spec.subagents.map((s) => s.name));
  let index = spec.subagents.length + 1;
  while (taken.has(`subagent-${index}`)) index += 1;
  const name = `subagent-${index}`;
  const subagent: SubAgentSpec = { name, description: "", instructions: "", tools: [], model: null };
  return { spec: { ...spec, subagents: [...spec.subagents, subagent] }, name };
}

export function updateSubagent(spec: AgentSpec, name: string, patch: Partial<SubAgentSpec>): AgentSpec {
  return { ...spec, subagents: spec.subagents.map((s) => (s.name === name ? { ...s, ...patch } : s)) };
}

export function removeSubagent(spec: AgentSpec, name: string): AgentSpec {
  return { ...spec, subagents: spec.subagents.filter((s) => s.name !== name) };
}

export function renameLayoutKey(layout: Layout, from: string, to: string): Layout {
  if (!(from in layout)) return layout;
  const { [from]: position, ...rest } = layout;
  return { ...rest, [to]: position };
}

export function withoutLayoutKey(layout: Layout, key: string): Layout {
  return Object.fromEntries(Object.entries(layout).filter(([k]) => k !== key));
}
