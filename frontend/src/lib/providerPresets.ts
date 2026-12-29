import type { ModelProvider, ModelProviderDraft } from "./types";

export interface ProviderPreset extends Omit<ModelProviderDraft, "api_key"> {
  title: string;
  text: string;
  /** Where to get an API key, left out when the provider needs none. */
  keyUrl?: string;
  /** The URL differs per user, so the dialog asks for it. */
  asksUrl?: boolean;
}

export const PROVIDER_PRESETS: ProviderPreset[] = [
  {
    title: "OpenAI",
    text: "The GPT models.",
    name: "openai",
    kind: "openai",
    base_url: "https://api.openai.com/v1",
    keyUrl: "https://platform.openai.com/api-keys",
  },
  {
    title: "Azure OpenAI",
    text: "The models deployed in your own Azure resource.",
    name: "azure",
    kind: "azure",
    keyUrl: "https://ai.azure.com",
    asksUrl: true,
  },
  {
    title: "Anthropic",
    text: "The Claude models.",
    name: "anthropic",
    kind: "anthropic",
    keyUrl: "https://console.anthropic.com/settings/keys",
  },
  {
    title: "Google Gemini",
    text: "The Gemini models, through AI Studio.",
    name: "gemini",
    kind: "google",
    keyUrl: "https://aistudio.google.com/apikey",
  },
  {
    title: "OpenRouter",
    text: "Models from many companies behind a single key.",
    name: "openrouter",
    kind: "openai",
    base_url: "https://openrouter.ai/api/v1",
    keyUrl: "https://openrouter.ai/settings/keys",
  },
  {
    title: "Groq",
    text: "Open models on hardware built for fast answers.",
    name: "groq",
    kind: "openai",
    base_url: "https://api.groq.com/openai/v1",
    keyUrl: "https://console.groq.com/keys",
  },
  {
    title: "DeepSeek",
    text: "The DeepSeek chat and reasoning models.",
    name: "deepseek",
    kind: "openai",
    base_url: "https://api.deepseek.com/v1",
    keyUrl: "https://platform.deepseek.com/api_keys",
  },
  {
    title: "Mistral",
    text: "The Mistral models.",
    name: "mistral",
    kind: "openai",
    base_url: "https://api.mistral.ai/v1",
    keyUrl: "https://console.mistral.ai/api-keys",
  },
  {
    title: "Ollama",
    text: "Models that run on your own computer.",
    name: "ollama",
    kind: "openai",
    base_url: "http://localhost:11434/v1",
    asksUrl: true,
  },
];

export function isConnected(preset: ProviderPreset, providers: ModelProvider[]): boolean {
  return providers.some(
    (p) => p.name === preset.name || (p.kind === preset.kind && p.base_url === (preset.base_url ?? null)),
  );
}
