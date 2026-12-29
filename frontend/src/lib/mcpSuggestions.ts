import type { McpServerDraft } from "./types";

export interface McpSuggestion extends McpServerDraft {
  title: string;
  text: string;
}

/** Public servers that answer without an access token. */
export const MCP_SUGGESTIONS: McpSuggestion[] = [
  {
    title: "DeepWiki",
    text: "Read and ask questions about public GitHub repositories.",
    name: "deepwiki",
    url: "https://mcp.deepwiki.com/mcp",
  },
  {
    title: "Context7",
    text: "Current documentation and examples for code libraries.",
    name: "context7",
    url: "https://mcp.context7.com/mcp",
  },
  {
    title: "Microsoft Learn",
    text: "Search official Microsoft and Azure documentation.",
    name: "microsoft-learn",
    url: "https://learn.microsoft.com/api/mcp",
  },
  {
    title: "Hugging Face",
    text: "Look up models, datasets and spaces.",
    name: "hugging-face",
    url: "https://huggingface.co/mcp",
  },
];
