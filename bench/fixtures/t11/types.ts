export interface Station {
  owner: string;
  level: 'basic' | 'hub';
}

export interface Link {
  owner: string;
}

export interface GridNode {
  id: string;
  station: Station | null;
}

export interface GridEdge {
  id: string;
  nodeIds: [string, string];
  link: Link | null;
}

export interface Grid {
  nodes: GridNode[];
  edges: GridEdge[];
}
