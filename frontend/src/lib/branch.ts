import type { Position } from "./types";

export type Curve = [Position, Position, Position, Position];

const STEPS = 28;
const LEAFLET_GAP = 75;
const MAX_LEAFLETS = 7;
// branches share their first stretch, leaflets there would pile up
const BARE_SHARE = 0.4;

export function pointAt([a, b, c, d]: Curve, t: number): Position {
  const u = 1 - t;
  const mix = (axis: "x" | "y") =>
    u ** 3 * a[axis] + 3 * u * u * t * b[axis] + 3 * u * t * t * c[axis] + t ** 3 * d[axis];
  return { x: mix("x"), y: mix("y") };
}

function angleAt(curve: Curve, t: number): number {
  const before = pointAt(curve, Math.max(0, t - 0.01));
  const after = pointAt(curve, Math.min(1, t + 0.01));
  return Math.atan2(after.y - before.y, after.x - before.x);
}

const format = ({ x, y }: Position) => `${x.toFixed(1)} ${y.toFixed(1)}`;

export function centerLine([a, b, c, d]: Curve): string {
  return `M${format(a)}C${format(b)} ${format(c)} ${format(d)}`;
}

/** Outline of a branch along the curve, `from` wide at its start and `to` wide at its tip. */
export function taperedPath(curve: Curve, from: number, to: number): string {
  const edge = (side: 1 | -1) =>
    Array.from({ length: STEPS + 1 }, (_, i) => {
      const t = i / STEPS;
      const { x, y } = pointAt(curve, t);
      const normal = angleAt(curve, t) + Math.PI / 2;
      const half = (side * (from + (to - from) * t)) / 2;
      return format({ x: x + Math.cos(normal) * half, y: y + Math.sin(normal) * half });
    });
  return `M${[...edge(1), ...edge(-1).reverse()].join("L")}Z`;
}

export interface Leaflet extends Position {
  /** Degrees, pointing away from the branch. */
  angle: number;
  scale: number;
}

/** Leaflets on alternating sides, smaller towards the tip. */
export function leaflets(curve: Curve): Leaflet[] {
  const [start, , , end] = curve;
  const length = Math.hypot(end.x - start.x, end.y - start.y);
  const count = Math.min(MAX_LEAFLETS, Math.floor(length / LEAFLET_GAP));
  return Array.from({ length: count }, (_, i) => {
    const t = BARE_SHARE + ((0.92 - BARE_SHARE) * (i + 0.5)) / count;
    const angle = (angleAt(curve, t) * 180) / Math.PI + (i % 2 ? 48 : -48);
    return { ...pointAt(curve, t), angle, scale: 1.1 - 0.4 * t };
  });
}
