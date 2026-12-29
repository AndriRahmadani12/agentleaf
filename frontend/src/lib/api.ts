import type {
  AgentRead,
  AgentSpec,
  AgentSummary,
  ConversationRead,
  ConversationSummary,
  DocumentRead,
  DocumentSummary,
  Layout,
  McpServer,
  McpServerDraft,
  ModelCatalog,
  ModelProvider,
  ModelProviderDraft,
  RunEvent,
  ToolInfo,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {}

class ApiClient {
  constructor(private readonly base: string) {}

  listAgents() {
    return this.request<AgentSummary[]>("/agents");
  }

  getAgent(id: string) {
    return this.request<AgentRead>(`/agents/${id}`);
  }

  createAgent(prompt: string) {
    return this.request<AgentRead>("/agents", { method: "POST", body: { prompt } });
  }

  updateAgent(id: string, spec: AgentSpec, layout: Layout) {
    return this.request<AgentRead>(`/agents/${id}`, { method: "PUT", body: { spec, layout } });
  }

  reviseAgent(id: string, prompt: string) {
    return this.request<AgentRead>(`/agents/${id}/revisions`, { method: "POST", body: { prompt } });
  }

  deleteAgent(id: string) {
    return this.request<void>(`/agents/${id}`, { method: "DELETE" });
  }

  listConversations(agentId: string) {
    return this.request<ConversationSummary[]>(`/agents/${agentId}/conversations`);
  }

  getConversation(id: string) {
    return this.request<ConversationRead>(`/conversations/${id}`);
  }

  deleteConversation(id: string) {
    return this.request<void>(`/conversations/${id}`, { method: "DELETE" });
  }

  listDocuments(agentId: string) {
    return this.request<DocumentSummary[]>(`/agents/${agentId}/documents`);
  }

  getDocument(id: string) {
    return this.request<DocumentRead>(`/documents/${id}`);
  }

  downloadUrl(id: string) {
    return `${this.base}/api/v1/documents/${id}/download`;
  }

  listTools() {
    return this.request<ToolInfo[]>("/tools");
  }

  listMcpServers() {
    return this.request<McpServer[]>("/mcp-servers");
  }

  createMcpServer(draft: McpServerDraft) {
    return this.request<McpServer>("/mcp-servers", { method: "POST", body: draft });
  }

  refreshMcpServer(id: string) {
    return this.request<McpServer>(`/mcp-servers/${id}/refresh`, { method: "POST" });
  }

  deleteMcpServer(id: string) {
    return this.request<void>(`/mcp-servers/${id}`, { method: "DELETE" });
  }

  listModels() {
    return this.request<ModelCatalog>("/models");
  }

  setDefaultModel(ref: string | null) {
    return this.request<void>("/models/default", { method: "PUT", body: { ref } });
  }

  listModelProviders() {
    return this.request<ModelProvider[]>("/model-providers");
  }

  createModelProvider(draft: ModelProviderDraft) {
    return this.request<ModelProvider>("/model-providers", { method: "POST", body: draft });
  }

  deleteModelProvider(id: string) {
    return this.request<void>(`/model-providers/${id}`, { method: "DELETE" });
  }

  /** Every model the provider has, not only the ones picked. */
  listOfferedModels(id: string) {
    return this.request<string[]>(`/model-providers/${id}/offered-models`);
  }

  addModel(id: string, model: string) {
    return this.request<ModelProvider>(`/model-providers/${id}/models`, { method: "POST", body: { model } });
  }

  removeModel(id: string, model: string) {
    return this.request<ModelProvider>(`/model-providers/${id}/models/${encodeURIComponent(model)}`, {
      method: "DELETE",
    });
  }

  async streamRun(
    id: string,
    body: { message: string; thread_id: string },
    onEvent: (event: RunEvent) => void,
    signal: AbortSignal,
  ): Promise<void> {
    const response = await this.send(`/agents/${id}/runs`, { method: "POST", body }, signal);
    const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) return;
      buffer += value;
      const frames = buffer.split("\n\n");
      buffer = frames.pop() ?? "";
      frames
        .filter((frame) => frame.startsWith("data: "))
        .forEach((frame) => onEvent(JSON.parse(frame.slice(6)) as RunEvent));
    }
  }

  private async request<T>(path: string, init: { method?: string; body?: unknown } = {}): Promise<T> {
    const response = await this.send(path, init);
    if (response.status === 204) return undefined as T;
    return ((await response.json()) as { data: T }).data;
  }

  private async send(path: string, init: { method?: string; body?: unknown }, signal?: AbortSignal) {
    let response: Response;
    try {
      response = await fetch(`${this.base}/api/v1${path}`, {
        method: init.method ?? "GET",
        headers: init.body ? { "Content-Type": "application/json" } : undefined,
        body: init.body ? JSON.stringify(init.body) : undefined,
        signal,
      });
    } catch (error) {
      if ((error as Error).name === "AbortError") throw error;
      throw new ApiError("The builder service is not reachable. Check that it is running and try again.");
    }
    if (!response.ok) {
      const payload = await response.json().catch(() => null);
      throw new ApiError(payload?.error?.message ?? `The request failed with status ${response.status}.`);
    }
    return response;
  }
}

export const api = new ApiClient(API_URL);
