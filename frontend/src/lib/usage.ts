import { MAIN_ID, subId } from "./spec";
import type { RunEvent, TokenUsage } from "./types";

const count = new Intl.NumberFormat("en");

export const tokenLabel = (tokens: number) => `${count.format(tokens)} tokens`;

/** Tokens spent so far, by the ID of the agent's node. */
export function tokensByAgent(events: RunEvent[]): Record<string, number> {
  const spent: Record<string, number> = {};
  for (const { agent, usage } of events) {
    if (!usage) continue;
    const id = agent ? subId(agent) : MAIN_ID;
    spent[id] = (spent[id] ?? 0) + usage.input + usage.output;
  }
  return spent;
}

export function usageSummary(events: RunEvent[]): string | null {
  const used = events.flatMap((e) => e.usage ?? []);
  if (used.length === 0) return null;
  const sum = (part: keyof TokenUsage) => used.reduce((total, u) => total + u[part], 0);
  const [input, output] = [sum("input"), sum("output")];
  return `${tokenLabel(input + output)}, ${count.format(input)} read and ${count.format(output)} written`;
}
