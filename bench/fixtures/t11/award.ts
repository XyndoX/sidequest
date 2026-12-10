import type { Grid } from './types.ts';
import { longestChain } from './longest.ts';

export const MIN_CHAIN = 5;

// Who holds the "longest chain" award after the grid changed?
// Returns the owner id, or null when nobody qualifies.
export function updateHolder(grid: Grid, owners: string[], holder: string | null): string | null {
  let bestLength = MIN_CHAIN - 1; // minimum to claim
  let next: string | null = holder;

  if (next) {
    bestLength = longestChain(grid, next);
    if (bestLength < MIN_CHAIN) {
      next = null;
      bestLength = MIN_CHAIN - 1;
    }
  }

  for (const id of owners) {
    const len = longestChain(grid, id);
    if (len > bestLength) {
      bestLength = len;
      next = id;
    }
  }

  return next;
}

// Score bonus for the award.
export function awardPoints(holder: string | null, owner: string): number {
  return holder === owner ? 2 : 0;
}
