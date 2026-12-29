import { toolServer } from "./tools";
import type { ToolInfo } from "./types";

export type Purpose = "find" | "calculate" | "write";
export type IconName = "search" | "book" | "page" | "sum" | "clock" | "pen" | "table" | "plug";

export interface ToolProfile {
  title: string;
  text: string;
  purpose: Purpose;
  icon: IconName;
}

/** Catalog wording for people, the API descriptions are written for the model. */
const PROFILES: Record<string, ToolProfile> = {
  web_search: {
    title: "Web search",
    text: "Finds pages on the web and brings back titles, links and snippets.",
    purpose: "find",
    icon: "search",
  },
  wikipedia_search: {
    title: "Wikipedia",
    text: "Looks up articles on English Wikipedia.",
    purpose: "find",
    icon: "book",
  },
  fetch_url: {
    title: "Page reader",
    text: "Opens a link and reads the text on the page.",
    purpose: "find",
    icon: "page",
  },
  calculator: {
    title: "Calculator",
    text: "Works out arithmetic exactly instead of guessing.",
    purpose: "calculate",
    icon: "sum",
  },
  current_time: {
    title: "Clock",
    text: "Tells the agent today's date and time.",
    purpose: "calculate",
    icon: "clock",
  },
  write_document: {
    title: "Document writer",
    text: "Saves reports, briefs and plans you can read and download.",
    purpose: "write",
    icon: "pen",
  },
  write_spreadsheet: {
    title: "Excel writer",
    text: "Saves tables as an Excel workbook you can download.",
    purpose: "write",
    icon: "table",
  },
};

export function profileOf(tool: ToolInfo): ToolProfile {
  return PROFILES[tool.name] ?? { title: tool.name, text: tool.description, purpose: "find", icon: "page" };
}

export function toolLook(name: string): Pick<ToolProfile, "icon" | "purpose"> {
  return PROFILES[name] ?? { icon: toolServer(name) ? "plug" : "page", purpose: "find" };
}

export interface ToolBadge {
  title: string;
  icon: IconName;
}

/** One badge per built in tool and one per MCP server, however many of its tools are used. */
export function toolBadges(names: string[]): ToolBadge[] {
  const servers = new Set(names.map(toolServer).filter((server) => server !== null));
  return [
    ...names
      .filter((name) => !toolServer(name))
      .map((name) => PROFILES[name] ?? { title: name, icon: "page" as const }),
    ...[...servers].map((title) => ({ title, icon: "plug" as const })),
  ];
}

/** What the agent is for: writing wins over finding, finding over calculating. */
export function mainPurpose(names: string[]): Purpose | null {
  const purposes = names.map((name) => PROFILES[name]?.purpose ?? "find");
  return (["write", "find", "calculate"] as const).find((purpose) => purposes.includes(purpose)) ?? null;
}
