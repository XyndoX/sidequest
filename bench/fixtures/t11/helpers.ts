import type { Grid } from './types.ts';

export function emptyGrid(): Grid {
  return { nodes: [], edges: [] };
}

function ensureNode(grid: Grid, id: string): void {
  if (!grid.nodes.some(n => n.id === id)) grid.nodes.push({ id, station: null });
}

// Adds a straight path of `length` links owned by `owner`: <prefix>0 - <prefix>1 - ...
export function addPath(grid: Grid, owner: string, prefix: string, length: number): void {
  for (let i = 0; i < length; i++) {
    const a = `${prefix}${i}`;
    const b = `${prefix}${i + 1}`;
    ensureNode(grid, a);
    ensureNode(grid, b);
    grid.edges.push({ id: `${prefix}e${i}`, nodeIds: [a, b], link: { owner } });
  }
}

export function addLink(grid: Grid, owner: string | null, a: string, b: string): void {
  ensureNode(grid, a);
  ensureNode(grid, b);
  grid.edges.push({ id: `${a}-${b}`, nodeIds: [a, b], link: owner ? { owner } : null });
}

export function setStation(grid: Grid, nodeId: string, owner: string): void {
  const node = grid.nodes.find(n => n.id === nodeId)!;
  node.station = { owner, level: 'basic' };
}
