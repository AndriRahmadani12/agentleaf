import { Position, type EdgeProps } from "@xyflow/react";

import { centerLine, leaflets, taperedPath, type Curve } from "@/lib/branch";

const LEAFLET = "M0 0C4-7 12-7 18 0C12 7 4 7 0 0Z";

/** The invisible wide path is what the pointer hits. */
function Limb({ curve, from, to }: { curve: Curve; from: number; to: number }) {
  const line = centerLine(curve);
  return (
    <>
      <path className="limb" d={taperedPath(curve, from, to)} />
      <path className="sap" d={line} />
      <path className="react-flow__edge-interaction" d={line} fill="none" strokeOpacity={0} strokeWidth={20} />
    </>
  );
}

/** Main agent to subagent, a branch with leaflets. */
function BranchEdge({ sourceX, sourceY, targetX, targetY }: EdgeProps) {
  const dx = targetX - sourceX;
  const dy = targetY - sourceY;
  const curve: Curve = [
    { x: sourceX, y: sourceY },
    { x: sourceX, y: sourceY + dy * 0.7 },
    { x: sourceX + dx * 0.55, y: sourceY + dy * 0.45 },
    { x: targetX, y: targetY },
  ];
  return (
    <>
      <Limb curve={curve} from={8} to={2.5} />
      {leaflets(curve).map((leaf) => (
        <path
          key={`${leaf.x} ${leaf.y}`}
          className="leaflet"
          d={LEAFLET}
          transform={`translate(${leaf.x} ${leaf.y}) rotate(${leaf.angle}) scale(${leaf.scale})`}
        />
      ))}
    </>
  );
}

/** Drawn from the agent to the tool, although the edge itself starts at the tool. */
function TwigEdge({ sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition }: EdgeProps) {
  const bend = Math.max(30, Math.abs(sourceY - targetY) * 0.5);
  const outward = (side: Position) => (side === Position.Top ? -bend : bend);
  const curve: Curve = [
    { x: targetX, y: targetY },
    { x: targetX, y: targetY + outward(targetPosition) },
    { x: sourceX, y: sourceY + outward(sourcePosition) },
    { x: sourceX, y: sourceY },
  ];
  return <Limb curve={curve} from={3.5} to={1.5} />;
}

export const edgeTypes = { branch: BranchEdge, twig: TwigEdge };
