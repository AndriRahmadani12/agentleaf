import { toolLabel, toolServer } from "./tools";

/** Tools the instructions say nothing about, neither by name nor by server. */
export function unmentionedTools(instructions: string, tools: string[]): string[] {
  const text = instructions.toLowerCase();
  if (!text.trim()) return [];
  return tools.filter(
    (tool) => ![toolLabel(tool), toolServer(tool)].some((name) => name && text.includes(name.toLowerCase())),
  );
}

const list = new Intl.ListFormat("en");

export function toolList(tools: string[]): string {
  const servers = [...new Set(tools.map(toolServer))];
  return list.format(
    servers.map((server) => {
      const names = list.format(tools.filter((t) => toolServer(t) === server).map(toolLabel));
      return server ? `${names} from ${server}` : names;
    }),
  );
}

export function mentionTools(instructions: string, tools: string[]): string {
  return `${instructions.trimEnd()}\n\nWhenever they fit the task, start with ${toolList(tools)}. Use other tools only for what is still missing.`;
}
