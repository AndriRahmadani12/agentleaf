import type { Purpose } from "@/lib/toolProfiles";

const MAX_VEINS = 6;
const VEIN_BASE = 27;
const VEIN_SPAN = 15;

const SPECIES = [
  "M20 31C10 27 9 14 20 5C31 14 30 27 20 31Z",
  "M20 32C12 25 12 12 20 3C28 12 28 25 20 32Z",
  "M20 5C26 10 33 15 32 23C31 30 25 32 20 28C15 32 9 30 8 23C7 15 14 10 20 5Z",
  "M20 4C24 4 26 7 24 10C29 9 31 13 28 16C33 16 34 22 29 23C30 28 25 30 20 31C15 30 10 28 11 23C6 22 7 16 12 16C9 13 11 9 16 10C14 7 16 4 20 4Z",
  "M20 31C17 23 10 20 4 18C6 9 14 5 19 7L20 11L21 7C26 5 34 9 36 18C30 20 23 23 20 31Z",
];

export interface AgentLeafProps {
  id: string;
  subagents: number;
  purpose: Purpose | null;
}

/** The ID picks the species, so an agent keeps its leaf. Each subagent adds a vein. */
export function AgentLeaf({ id, subagents, purpose }: AgentLeafProps) {
  const species = SPECIES[parseInt(id.slice(0, 8), 16) % SPECIES.length];
  const veins = Math.min(subagents, MAX_VEINS);
  return (
    <span className={`tool-icon agent-leaf ${purpose ?? "plain"}`}>
      <svg viewBox="0 0 40 40" width="44" height="44" aria-hidden="true" fill="none" strokeLinecap="round">
        <path d={species} fill="currentColor" />
        <path d="M20 31v6" stroke="currentColor" strokeWidth="2" />
        <g stroke="var(--tile)" strokeWidth="1.5">
          <path d="M20 31V12" />
          {Array.from({ length: veins }, (_, i) => (
            <path key={i} d={`M20 ${VEIN_BASE - (i * VEIN_SPAN) / MAX_VEINS}l${i % 2 ? -5 : 5}-4`} />
          ))}
        </g>
      </svg>
    </span>
  );
}
