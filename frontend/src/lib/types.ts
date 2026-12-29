export interface SubAgentSpec {
  name: string;
  description: string;
  instructions: string;
  tools: string[];
}

export interface AgentSpec {
  name: string;
  description: string;
  instructions: string;
  tools: string[];
  subagents: SubAgentSpec[];
  planning: boolean;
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
}

export type RunEventType =
  "plan" | "delegate" | "tool_call" | "tool_result" | "document" | "report" | "message" | "answer" | "error" | "done";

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
  /** Subagent name, or null when the main agent wrote it. */
  author: string | null;
  updated_at: string;
}

export interface DocumentRead extends DocumentSummary {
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
  at: string;
}
