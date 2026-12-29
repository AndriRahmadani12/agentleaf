"use client";

import { useCatalog } from "@/hooks/useCatalog";

import { AddMcpServer } from "./AddMcpServer";
import { McpServerEntry } from "./McpServerEntry";
import { ToolList } from "./ToolList";

export function CatalogView() {
  const { tools, servers, error, add, refresh, remove } = useCatalog();
  return (
    <>
      <div className="catalog">
        <div>
          <h1>Catalog</h1>
          <p className="home-lede">Everything your agents can pick up and use. Open an agent to give it a tool.</p>
        </div>
        {error && <p className="error">{error}</p>}
        {!error && !tools && <span className="status busy">Loading the catalog</span>}
        {tools && (
          <section className="catalog-section" aria-labelledby="builtin-title">
            <h2 id="builtin-title">Built in tools</h2>
            <ToolList tools={tools} />
          </section>
        )}
        {servers && (
          <section className="catalog-section" aria-labelledby="mcp-title">
            <h2 id="mcp-title">MCP servers</h2>
            {servers.length === 0 && (
              <p className="hint">None yet. Add one and its tools become available to every agent.</p>
            )}
            {servers.map((server) => (
              <McpServerEntry key={server.id} server={server} onRefresh={refresh} onRemove={remove} />
            ))}
          </section>
        )}
      </div>
      {servers && <AddMcpServer taken={servers.map((s) => s.url)} onAdd={add} />}
    </>
  );
}
