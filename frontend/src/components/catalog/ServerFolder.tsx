import type { McpServer } from "@/lib/types";

const SHOWN_TOOLS = 4;

export function ServerFolder({ server, onOpen }: { server: McpServer; onOpen: () => void }) {
  const hidden = server.tools.length - SHOWN_TOOLS;
  return (
    <li className="folder">
      <h3 className="folder-tab">
        <button type="button" onClick={onOpen}>
          {server.name}
        </button>
      </h3>
      <div className="folder-body">
        <ul className="slips" aria-label="Tools">
          {server.tools.slice(0, SHOWN_TOOLS).map((tool) => (
            <li key={tool.name}>{tool.name}</li>
          ))}
          {hidden > 0 && <li className="more">{hidden} more</li>}
          {server.tools.length === 0 && <li className="more">No tools yet</li>}
        </ul>
        <p className="folder-foot">
          <span className="status ok">Connected</span>
          <span className="mcp-url">{new URL(server.url).host}</span>
        </p>
      </div>
    </li>
  );
}
