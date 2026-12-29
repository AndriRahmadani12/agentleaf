import type { Edge, Node } from "@xyflow/react";

import { MAIN_ID, subId, toolId } from "./spec";
import { mainPurpose, type Purpose } from "./toolProfiles";
import { toolLabel } from "./tools";
import type { AgentSpec, Layout, Position, RunEvent, ToolInfo } from "./types";
import { tokenLabel } from "./usage";

export type NodeKind = "main" | "subagent" | "tool";

interface NodeText {
  title: string;
  detail: string;
  notes?: string[];
  /** Main agent only, the same leaf as on its card. */
  leaf?: { id: string; subagents: number; purpose: Purpose | null };
  /** Subagent only, the top corner its branch grows into. */
  stem?: "left" | "right";
  /** Tool only, its full name. */
  tool?: string;
}

export interface FlowNodeData extends NodeText, Record<string, unknown> {
  kind: NodeKind;
  active: boolean;
  tokens?: string;
}

export type FlowNode = Node<FlowNodeData, NodeKind>;

export interface Measured {
  width: number;
  height: number;
}

interface GraphInput {
  agentId: string;
  spec: AgentSpec;
  layout: Layout;
  catalog: ToolInfo[];
  measured: Record<string, Measured>;
  selectedId: string | null;
  active: Set<string>;
  /** Tokens spent in the latest run, by node ID. */
  tokens: Record<string, number>;
}

const SUB_GAP = 265;
const TOOL_GAP = 218;
const MAIN_WIDTH = 280;
const SUB_WIDTH = 240;
const TOOL_WIDTH = 202;
// inner leaves hang lower than outer ones, so no branch runs behind a leaf
const DROOP = 36;
const ROW = { tools_above: -190, main: 0, subagents: 260 };
const TOOLS_DROP = 260;

function centeredRow(count: number, gap: number, y: number, width: number): Position[] {
  return Array.from({ length: count }, (_, i) => ({ x: (i - (count - 1) / 2) * gap - width / 2, y }));
}

const mean = (values: number[]) => (values.length ? values.reduce((a, b) => a + b, 0) / values.length : 0);

/** Moves sorted centers at least `gap` apart while keeping the row around the same middle. */
function spread(centers: number[], gap: number): number[] {
  const placed: number[] = [];
  for (const center of centers) placed.push(Math.max(center, (placed.at(-1) ?? -Infinity) + gap));
  const shift = mean(centers) - mean(placed);
  return placed.map((x) => x + shift);
}

export function toolNames(spec: AgentSpec, layout: Layout): string[] {
  const assigned = [spec.tools, ...spec.subagents.map((s) => s.tools)].flat();
  const loose = Object.keys(layout)
    .filter((key) => key.startsWith("tool:"))
    .map((key) => key.slice(5));
  return [...new Set([...assigned, ...loose])];
}

export function defaultPositions(spec: AgentSpec, tools: string[]): Layout {
  const mainOnly = tools.filter((t) => spec.tools.includes(t) && !spec.subagents.some((s) => s.tools.includes(t)));
  const below = tools.filter((t) => !mainOnly.includes(t));
  const positions: Layout = { [MAIN_ID]: { x: -MAIN_WIDTH / 2, y: ROW.main } };
  const middle = (spec.subagents.length - 1) / 2;
  centeredRow(spec.subagents.length, SUB_GAP, ROW.subagents, SUB_WIDTH).forEach((p, i) => {
    const droop = DROOP * (middle - Math.abs(i - middle));
    positions[subId(spec.subagents[i].name)] = { x: p.x, y: p.y + droop };
  });
  centeredRow(mainOnly.length, TOOL_GAP, ROW.tools_above, TOOL_WIDTH).forEach((p, i) => {
    positions[toolId(mainOnly[i])] = p;
  });
  const belowY = ROW.subagents + DROOP * Math.max(0, middle) + TOOLS_DROP;
  const usersOf = (tool: string) =>
    spec.subagents.filter((s) => s.tools.includes(tool)).map((s) => positions[subId(s.name)].x + SUB_WIDTH / 2);
  const centers = new Map(below.map((tool) => [tool, mean(usersOf(tool))]));
  const ordered = [...below].sort((a, b) => centers.get(a)! - centers.get(b)!);
  spread(
    ordered.map((tool) => centers.get(tool)!),
    TOOL_GAP,
  ).forEach((x, i) => {
    positions[toolId(ordered[i])] = { x: x - TOOL_WIDTH / 2, y: belowY };
  });
  return positions;
}

/** Every node back in its default place. */
export function tidyLayout(spec: AgentSpec, layout: Layout): Layout {
  return defaultPositions(spec, toolNames(spec, layout));
}

const ROW_TOLERANCE = 120;

/**
 * Saved positions win. A node without one (added by a revision, say) goes to the right of the
 * nodes already sitting in its default row, so it never lands on top of something the user placed.
 */
export function placeNodes(ids: string[], layout: Layout, defaults: Layout): Layout {
  if (!ids.some((id) => id in layout)) return Object.fromEntries(ids.map((id) => [id, defaults[id]]));
  const placed: Layout = Object.fromEntries(ids.filter((id) => id in layout).map((id) => [id, layout[id]]));
  for (const id of ids.filter((id) => !(id in layout))) {
    const row = defaults[id].y;
    const gap = id.startsWith("tool:") ? TOOL_GAP : SUB_GAP;
    const rightmost = Math.max(
      ...Object.values(placed)
        .filter((p) => Math.abs(p.y - row) < ROW_TOLERANCE)
        .map((p) => p.x),
    );
    placed[id] = Number.isFinite(rightmost) ? { x: rightmost + gap, y: row } : defaults[id];
  }
  return placed;
}

function firstLine(text: string, fallback: string): string {
  return text.trim().split("\n")[0] || fallback;
}

function modelNote(ref: string | null): string[] {
  return ref ? [`Thinks with ${ref.slice(ref.indexOf("/") + 1)}`] : [];
}

export function buildGraph({ agentId, spec, layout, catalog, measured, selectedId, active, tokens }: GraphInput) {
  const tools = toolNames(spec, layout);
  const ids = [MAIN_ID, ...spec.subagents.map((s) => subId(s.name)), ...tools.map(toolId)];
  const positions = placeNodes(ids, layout, defaultPositions(spec, tools));
  const position = (id: string) => positions[id];
  const stem = (id: string) =>
    position(id).x + SUB_WIDTH / 2 < position(MAIN_ID).x + MAIN_WIDTH / 2 ? ("right" as const) : ("left" as const);
  const node = (id: string, type: NodeKind, data: NodeText): FlowNode => ({
    id,
    type,
    position: position(id),
    data: { ...data, kind: type, active: active.has(id), tokens: id in tokens ? tokenLabel(tokens[id]) : undefined },
    selected: id === selectedId,
    deletable: type !== "main",
    measured: measured[id],
  });

  const nodes: FlowNode[] = [
    node(MAIN_ID, "main", {
      title: spec.name,
      detail: firstLine(spec.description, "No description yet"),
      notes: [...(spec.planning ? ["Plans with a todo list"] : []), ...modelNote(spec.model)],
      leaf: {
        id: agentId,
        subagents: spec.subagents.length,
        purpose: mainPurpose([spec.tools, ...spec.subagents.map((s) => s.tools)].flat()),
      },
    }),
    ...spec.subagents.map((s) =>
      node(subId(s.name), "subagent", {
        title: s.name,
        detail: firstLine(s.description, "Say when to delegate here"),
        notes: modelNote(s.model),
        stem: stem(subId(s.name)),
      }),
    ),
    ...tools.map((t) => {
      const info = catalog.find((c) => c.name === t);
      return node(toolId(t), "tool", {
        title: toolLabel(t),
        tool: t,
        detail: info?.description ?? "Not in the tool catalog",
        notes: info?.server ? [`From ${info.server}`] : undefined,
      });
    }),
  ];

  const delegation: Edge[] = spec.subagents.map((s) => ({
    id: `delegate:${s.name}`,
    source: MAIN_ID,
    sourceHandle: "delegate",
    target: subId(s.name),
    targetHandle: "delegate",
    deletable: false,
    type: "branch",
    animated: active.has(subId(s.name)),
  }));

  const usage = (agentNodeId: string, agentTools: string[]): Edge[] =>
    agentTools.map((t) => {
      const fromAbove = position(toolId(t)).y < position(agentNodeId).y;
      return {
        id: `uses:${agentNodeId}:${t}`,
        source: toolId(t),
        sourceHandle: fromAbove ? "down" : "up",
        target: agentNodeId,
        targetHandle: agentNodeId === MAIN_ID && !fromAbove ? "tools-below" : "tools",
        type: "twig",
        animated: active.has(toolId(t)) && active.has(agentNodeId),
      };
    });

  const edges = [
    ...delegation,
    ...usage(MAIN_ID, spec.tools),
    ...spec.subagents.flatMap((s) => usage(subId(s.name), s.tools)),
  ];
  return { nodes, edges };
}

export function activityFrom(events: RunEvent[], running: boolean): Set<string> {
  const active = new Set<string>();
  if (!running) return active;
  active.add(MAIN_ID);
  for (const event of events) {
    if (event.type === "delegate" && event.subagent) active.add(subId(event.subagent));
    if (event.type === "report" && event.subagent) active.delete(subId(event.subagent));
    if (event.type === "tool_call" && event.tool) active.add(toolId(event.tool));
    if ((event.type === "tool_result" || event.type === "document") && event.tool) active.delete(toolId(event.tool));
  }
  return active;
}
