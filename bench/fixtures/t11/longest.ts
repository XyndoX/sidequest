import type { Grid } from './types.ts';
import { nodeById } from './adjacency.ts';

// Longest chain of links (number of links, not nodes) an owner has in a row.
export function longestChain(grid: Grid, owner: string): number {
  // Build adjacency from the owner's links
  const adj = new Map<string, string[]>();
  for (const edge of grid.edges) {
    if (edge.link?.owner !== owner) continue;
    const [a, b] = edge.nodeIds;
    if (!adj.has(a)) adj.set(a, []);
    if (!adj.has(b)) adj.set(b, []);
    adj.get(a)!.push(b);
    adj.get(b)!.push(a);
  }

  if (adj.size === 0) return 0;

  let maxLength = 0;

  // Walk every start node; results are memoised per grid in chainCache.
  for (const start of adj.keys()) {
    const visited = new Set<string>();

    const dfs = (v: string, length: number) => {
      maxLength = Math.max(maxLength, length);
      visited.add(v);
      for (const neighbor of adj.get(v) || []) {
        if (visited.has(neighbor)) continue;
        // A rival station on this node breaks the chain
        const node = nodeById(grid, neighbor);
        if (node?.station && node.station.owner !== owner) continue;
        // Use edge key to track visited edges
        const edgeKey = [v, neighbor].sort().join('__');
        if (visited.has(edgeKey)) continue;
        visited.add(edgeKey);
        dfs(neighbor, length + 1);
        visited.delete(edgeKey);
      }
      visited.delete(v);
    };

    dfs(start, 0);
  }

  return maxLength;
}
