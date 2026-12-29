import type { ToolProfile } from "@/lib/toolProfiles";

import { ToolIcon } from "./ToolIcon";

export function ToolCard({ profile }: { profile: ToolProfile }) {
  return (
    <li className="tool-card">
      <span className={`tool-icon ${profile.purpose}`}>
        <ToolIcon name={profile.icon} />
      </span>
      <div>
        <h3>{profile.title}</h3>
        <p>{profile.text}</p>
      </div>
    </li>
  );
}
