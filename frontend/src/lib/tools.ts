import type { ToolInfo } from "./types";

const SEPARATOR = "__";

/** Tools that save something to the Documents tab. */
export const DOCUMENT_TOOLS = ["write_document", "write_spreadsheet"];

/** MCP tools are called server__tool, the server is shown separately. */
export function toolLabel(name: string): string {
  const at = name.indexOf(SEPARATOR);
  return at > 0 ? name.slice(at + SEPARATOR.length) : name;
}

export function toolServer(name: string): string | null {
  const at = name.indexOf(SEPARATOR);
  return at > 0 ? name.slice(0, at) : null;
}

export interface ToolGroup {
  title: string;
  tools: ToolInfo[];
}

export function groupTools(tools: ToolInfo[]): ToolGroup[] {
  const titles = [...new Set(tools.map((t) => t.server ?? null))];
  return titles.map((server) => ({
    title: server ?? "Built in",
    tools: tools.filter((t) => (t.server ?? null) === server),
  }));
}
