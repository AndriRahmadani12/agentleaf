"use client";

import { useState } from "react";

import { useCatalog } from "@/hooks/useCatalog";
import { MCP_SUGGESTIONS, type McpSuggestion } from "@/lib/mcpSuggestions";
import { profileOf, type Purpose } from "@/lib/toolProfiles";

import { ConnectServer } from "./ConnectServer";
import { Folder } from "./Folder";
import { ServerDrawer } from "./ServerDrawer";
import { SuggestionFolder } from "./SuggestionFolder";
import { ToolCard } from "./ToolCard";

type Filter = "all" | "servers" | Purpose;

const FILTERS: { id: Filter; label: string }[] = [
  { id: "all", label: "Everything" },
  { id: "servers", label: "MCP servers" },
  { id: "find", label: "Find" },
  { id: "calculate", label: "Work out" },
  { id: "write", label: "Write" },
];

export function CatalogView() {
  const { tools, servers, error, add, refresh, remove } = useCatalog();
  const [filter, setFilter] = useState<Filter>("all");
  const [query, setQuery] = useState("");
  const [connecting, setConnecting] = useState<{ suggestion?: McpSuggestion } | null>(null);
  const [openId, setOpenId] = useState<string | null>(null);

  const needle = query.trim().toLowerCase();
  const matches = (...texts: string[]) => texts.some((text) => text.toLowerCase().includes(needle));

  const order = FILTERS.map((f) => f.id);
  const profiles = (tools ?? [])
    .map((tool) => ({ name: tool.name, profile: profileOf(tool) }))
    .sort((a, b) => order.indexOf(a.profile.purpose) - order.indexOf(b.profile.purpose));
  const shownTools = profiles.filter(
    ({ name, profile }) =>
      (filter === "all" || filter === profile.purpose) && matches(name, profile.title, profile.text),
  );
  const serversVisible = filter === "all" || filter === "servers";
  const shownServers = (servers ?? []).filter(
    (s) => serversVisible && matches(s.name, s.url, ...s.tools.map((t) => t.name)),
  );
  // the API stores normalized URLs, https://host becomes https://host/
  const connectedUrls = new Set(servers?.map((s) => s.url));
  const suggestions = MCP_SUGGESTIONS.filter(
    (s) => serversVisible && !connectedUrls.has(new URL(s.url).href) && matches(s.title, s.text),
  );
  const open = servers?.find((s) => s.id === openId);

  return (
    <>
      <header className="catalog-head">
        <div>
          <h1>Catalog</h1>
          <p>Tools your agents can pick up. Open an agent to hand it one.</p>
        </div>
        <button className="button" type="button" onClick={() => setConnecting({})} disabled={!servers}>
          Connect a server
        </button>
      </header>
      <div className="catalog-bar">
        <div className="filters" role="group" aria-label="Filter the catalog">
          {FILTERS.map((f) => (
            <button key={f.id} type="button" aria-pressed={filter === f.id} onClick={() => setFilter(f.id)}>
              {f.label}
            </button>
          ))}
        </div>
        <input
          className="input"
          type="search"
          aria-label="Search the catalog"
          placeholder="Search tools and servers"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      {error && <p className="error">{error}</p>}
      {!error && !servers && <span className="status busy">Loading the catalog</span>}

      {shownServers.length > 0 && (
        <section className="catalog-section" aria-labelledby="mcp-title">
          <h2 id="mcp-title">MCP servers</h2>
          <ul className="folders">
            {shownServers.map((server) => (
              <Folder
                key={server.id}
                name={server.name}
                slips={server.tools.map((t) => t.name)}
                slipsLabel="Tools"
                emptyText="No tools yet"
                url={server.url}
                onOpen={() => setOpenId(server.id)}
              />
            ))}
          </ul>
        </section>
      )}
      {shownTools.length > 0 && (
        <section className="catalog-section" aria-labelledby="builtin-title">
          <h2 id="builtin-title">Built in tools</h2>
          <ul className="tool-cards">
            {shownTools.map(({ name, profile }) => (
              <ToolCard key={name} profile={profile} />
            ))}
          </ul>
        </section>
      )}
      {servers && suggestions.length > 0 && (
        <section className="catalog-section" aria-labelledby="suggestions-title">
          <h2 id="suggestions-title">More servers to connect</h2>
          <ul className="folders">
            {suggestions.map((s) => (
              <SuggestionFolder
                key={s.url}
                suggestion={s}
                onAdd={add}
                onAskToken={() => setConnecting({ suggestion: s })}
              />
            ))}
          </ul>
        </section>
      )}
      {servers && shownServers.length + suggestions.length + shownTools.length === 0 && (
        <p className="hint">Nothing here matches. Try another word, or connect a server that has it.</p>
      )}

      {connecting && (
        <ConnectServer suggestion={connecting.suggestion} onAdd={add} onClose={() => setConnecting(null)} />
      )}
      {open && <ServerDrawer server={open} onRefresh={refresh} onRemove={remove} onClose={() => setOpenId(null)} />}
    </>
  );
}
