export interface SubAgentSpec {
  name: string;
  description: string;
  instructions: string;
  tools: string[];
  /** Model ref, null to think with the same model as the main agent. */
  model: string | null;
}

export interface AgentSpec {
  name: string;
  description: string;
  instructions: string;
  tools: string[];
  subagents: SubAgentSpec[];
  planning: boolean;
  /** Model ref, null for the default model. */
  model: string | null;
}

export interface Position {
  x: number;
  y: number;
}

export type Layout = Record<string, Position>;

export interface AgentSummary {
  id: string;
  name: string;
  description: string;
  subagent_count: number;
  tool_count: number;
  tool_names: string[];
  updated_at: string;
}

export interface AgentRead extends AgentSummary {
  prompt: string;
  spec: AgentSpec;
  layout: Layout;
  created_at: string;
}

export interface ToolInfo {
  name: string;
  description: string;
  /** MCP server the tool comes from, null for a built in tool. */
  server: string | null;
}

export interface McpServerDraft {
  name: string;
  url: string;
  token?: string;
}

export interface McpServer {
  id: string;
  name: string;
  url: string;
  has_token: boolean;
  tools: { name: string; description: string }[];
  updated_at: string;
}

export interface ModelProviderDraft {
  name: string;
  /** The protocol it speaks. */
  kind: "openai" | "azure" | "anthropic" | "google";
  base_url?: string;
  api_version?: string;
  api_key?: string;
}

export interface ModelProvider {
  id: string;
  name: string;
  kind: ModelProviderDraft["kind"];
  base_url: string | null;
  /** Azure only, null there means its versionless API. */
  api_version: string | null;
  has_key: boolean;
  models: string[];
  updated_at: string;
}

export interface ModelInfo {
  /** Provider name, a slash, then the model ID. */
  ref: string;
  provider: string;
  model: string;
}

export interface ModelCatalog {
  default_ref: string | null;
  /** Model from the server settings, the default while default_ref is null. */
  env_model: string | null;
  models: ModelInfo[];
}

export type RunEventType =
  | "plan"
  | "delegate"
  | "tool_call"
  | "tool_result"
  | "document"
  | "report"
  | "message"
  | "answer"
  | "usage"
  | "stopped"
  | "error"
  | "done";

export interface TokenUsage {
  input: number;
  output: number;
}

export interface TodoItem {
  content: string;
  status: string;
}

export interface DocumentRef {
  id: string;
  title: string;
}

export interface DocumentSummary {
  id: string;
  agent_id: string;
  thread_id: string;
  title: string;
  kind: "markdown" | "spreadsheet";
  /** Subagent name, or null when the main agent wrote it. */
  author: string | null;
  updated_at: string;
}

export interface SpreadsheetContent {
  sheets: { name: string; columns: string[]; rows: (string | number | boolean | null)[][] }[];
}

export interface DocumentRead extends DocumentSummary {
  /** Markdown, or SpreadsheetContent as JSON for a spreadsheet. */
  content: string;
  created_at: string;
}

export interface RunEvent {
  type: RunEventType;
  agent?: string;
  tool?: string;
  subagent?: string;
  content: string;
  args?: Record<string, unknown>;
  todos?: TodoItem[];
  document?: DocumentRef;
  usage?: TokenUsage;
  at: string;
}

export interface ConversationSummary {
  id: string;
  agent_id: string;
  title: string;
  updated_at: string;
}

export interface ConversationRead extends ConversationSummary {
  turns: { message: string; events: RunEvent[]; created_at: string }[];
}
