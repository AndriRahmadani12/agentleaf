import type { McpServerDraft } from "./types";

export interface McpSuggestion extends McpServerDraft {
  title: string;
  text: string;
  /** Where to get an access token, left out when the server needs none. */
  tokenUrl?: string;
}

/** Run by known companies. Without a tokenUrl they answer without an access token. */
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
  {
    title: "Parallel Search",
    text: "Search the web and read the pages it finds.",
    name: "parallel-search",
    url: "https://search.parallel.ai/mcp",
  },
  {
    title: "Kiwi.com",
    text: "Find flights and compare their prices.",
    name: "kiwi",
    url: "https://mcp.kiwi.com",
  },
  {
    title: "CoinGecko",
    text: "Prices and market data for cryptocurrencies.",
    name: "coingecko",
    url: "https://mcp.api.coingecko.com/mcp",
  },
  {
    title: "PubMed",
    text: "Search medical and life science papers.",
    name: "pubmed",
    url: "https://pubmed.mcp.claude.com/mcp",
  },
  {
    title: "Code search",
    text: "Find real code in public GitHub repositories.",
    name: "code-search",
    url: "https://mcp.grep.app",
  },
  {
    title: "LangChain docs",
    text: "Documentation for LangChain, LangGraph and deepagents.",
    name: "langchain-docs",
    url: "https://docs.langchain.com/mcp",
  },
  {
    title: "OpenAI docs",
    text: "Guides and API reference for OpenAI developers.",
    name: "openai-docs",
    url: "https://developers.openai.com/mcp",
  },
  {
    title: "Claude docs",
    text: "Guides and API reference for the Claude API.",
    name: "claude-docs",
    url: "https://platform.claude.com/docs/mcp",
  },
  {
    title: "AWS Knowledge",
    text: "Official AWS documentation and regional availability.",
    name: "aws-knowledge",
    url: "https://knowledge-mcp.global.api.aws",
  },
  {
    title: "Cloudflare docs",
    text: "Official Cloudflare documentation.",
    name: "cloudflare-docs",
    url: "https://docs.mcp.cloudflare.com/mcp",
  },
  {
    title: "GitHub",
    text: "Read repositories, issues and pull requests you can access.",
    name: "github",
    url: "https://api.githubcopilot.com/mcp/readonly",
    tokenUrl: "https://github.com/settings/personal-access-tokens",
  },
  {
    title: "Linear",
    text: "Read the issues, projects and documents of your team.",
    name: "linear",
    url: "https://mcp.linear.app/mcp/readonly",
    tokenUrl: "https://linear.app/settings/account/security",
  },
];
