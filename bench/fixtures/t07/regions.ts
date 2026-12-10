export interface Position { x: number; y: number; z: number }
export interface Dimensions { width: number; depth: number; layers: number }

/**
 * Coordinate-derived region label for a position within a design.
 * y thirds -> base/middle/top; z thirds -> front/middle/back; x thirds -> left/center/right.
 * Middle-third axes are omitted; an all-middle position is "center".
 */
export function regionLabel(position: Position, dimensions: Dimensions): string {
  const third = (v: number, span: number, low: string, high: string): string | null => {
    if (span <= 0) return null;
    const f = v / span;
    if (f < 1 / 3) return low;
    if (f > 2 / 3) return high;
    return null;
  };

  const y = third(position.y, dimensions.layers, 'base', 'top');
  const z = third(position.z, dimensions.depth, 'front', 'back');
  const x = third(position.x, dimensions.width, 'left', 'right');

  const parts: string[] = [];
  if (y) parts.push(y);
  if (z && x) parts.push(`${z}-${x}`);
  else if (z) parts.push(z);
  else if (x) parts.push(x);

  if (parts.length === 0) return 'center';
  return parts.join(' ');
}

/**
 * Join region labels into a natural Oxford-comma phrase, each region getting
 * its own "the " article - e.g. "the center, the base back, and the base"
 * for <= `max` regions, or "the center, the base back, the base, and 2 more
 * spots" beyond that (singular "1 more spot" when exactly one is left over).
 */
export function regionsPhrase(labels: string[], max = 3): string {
  if (labels.length === 0) return '';
  const shown = labels.slice(0, max).map((l) => `the ${l}`);
  const extra = labels.length - shown.length;
  const items = extra > 0 ? [...shown, extra === 1 ? '1 more spot' : `${extra} more spots`] : shown;
  if (items.length === 1) return items[0]!;
  if (items.length === 2) return `${items[0]} and ${items[1]}`;
  return `${items.slice(0, -1).join(', ')}, and ${items[items.length - 1]}`;
}
