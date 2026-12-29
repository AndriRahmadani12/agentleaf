import Link from "next/link";

import { AgentLeaf } from "@/components/AgentLeaf";
import { ToolIcon } from "@/components/catalog/ToolIcon";
import { mainPurpose, toolBadges } from "@/lib/toolProfiles";
import type { AgentSummary } from "@/lib/types";

const SHOWN_BADGES = 5;
const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });

function teamLabel(count: number): string {
  if (count === 0) return "Works alone";
  return `${count} subagent${count === 1 ? "" : "s"}`;
}

export function AgentCard({ agent }: { agent: AgentSummary }) {
  const badges = toolBadges(agent.tool_names);
  const hidden = badges.length - SHOWN_BADGES;
  return (
    <li className="agent-card">
      <AgentLeaf id={agent.id} subagents={agent.subagent_count} purpose={mainPurpose(agent.tool_names)} />
      <div className="agent-card-text">
        <h3>
          <Link href={`/agents/${agent.id}`}>{agent.name}</Link>
        </h3>
        <p>{agent.description}</p>
      </div>
      <div className="agent-card-foot">
        <span>{teamLabel(agent.subagent_count)}</span>
        {badges.length > 0 && (
          <ul aria-label="Tools">
            {badges.slice(0, SHOWN_BADGES).map((badge) => (
              <li key={badge.title} title={badge.title}>
                <ToolIcon name={badge.icon} size={18} />
                <span className="sr-only">{badge.title}</span>
              </li>
            ))}
            {hidden > 0 && <li>+{hidden}</li>}
          </ul>
        )}
        <time className="num" dateTime={agent.updated_at}>
          Edited {dateFormat.format(new Date(agent.updated_at))}
        </time>
      </div>
    </li>
  );
}
