import type { Grid, GridEdge, GridNode } from './types.ts';

export function nodeById(grid: Grid, id: string): GridNode | undefined {
  return grid.nodes.find(n => n.id === id);
}

export function adjacentNodeIds(grid: Grid, nodeId: string): string[] {
  const result: string[] = [];
  for (const edge of grid.edges) {
    if (edge.nodeIds[0] === nodeId) result.push(edge.nodeIds[1]);
    if (edge.nodeIds[1] === nodeId) result.push(edge.nodeIds[0]);
  }
  return result;
}

export function edgesForNode(grid: Grid, nodeId: string): GridEdge[] {
  return grid.edges.filter(e => e.nodeIds.includes(nodeId));
}

export function nodeHasStation(grid: Grid, nodeId: string): boolean {
  const n = nodeById(grid, nodeId);
  return !!n?.station;
}

// A station may only be placed when no neighbouring node already has one.
export function spacingRuleSatisfied(grid: Grid, nodeId: string): boolean {
  return adjacentNodeIds(grid, nodeId).every(id => !nodeHasStation(grid, id));
}

// Free nodes that respect the spacing rule and touch one of the owner's links.
export function validStationNodes(grid: Grid, owner: string): string[] {
  return grid.nodes
    .filter(n => {
      if (n.station) return false;
      if (!spacingRuleSatisfied(grid, n.id)) return false;
      return edgesForNode(grid, n.id).some(e => e.link?.owner === owner);
    })
    .map(n => n.id);
}
