// Pure rating helpers shared by the server report page and the client panel.
// Kept out of the client module so server code can call them directly.

export type Verdict = 'stable' | 'delicate' | 'fragile';

export interface VerdictStyle {
  word: Verdict;
  /** CSS classes for the badge pill (background + text). */
  badge: string;
  /** Text-color class for the verdict word in panels/cards. */
  text: string;
}

/**
 * Verdict from the design's split scores:
 *   stable   - balance >= 60 && structural >= 60
 *   fragile  - structural < 30
 *   delicate - everything in between
 */
export function verdictOf(balance: number, structural: number): VerdictStyle {
  if (balance >= 60 && structural >= 60) {
    return { word: 'stable', badge: 'bg-tone-green/20 text-tone-green', text: 'text-tone-green' };
  }
  if (structural < 30) {
    return { word: 'fragile', badge: 'bg-tone-red/20 text-tone-red', text: 'text-tone-red' };
  }
  return { word: 'delicate', badge: 'bg-tone-yellow/15 text-tone-yellow', text: 'text-tone-yellow' };
}

/** Joint summary. `joints` = block-to-block interfaces the solver checked; `weak` = over their grip rating. */
export interface JointCheck {
  joints: number;
  weak: number;
  /** One connected piece (every block links to every other through pegs). */
  connected: boolean;
}

export interface Report {
  forces?: { maxUtilization: number; interfaceCount: number; overloaded: number };
  connectedComponents?: number;
}

/**
 * Joint summary from a design's stability report. Null when the data can't
 * back a claim: older reports have no `forces`, and maxUtilization -1 means
 * the solver found a block with no path to the ground.
 */
export function jointCheck(s: Report | null | undefined): JointCheck | null {
  const f = s?.forces;
  if (!f || f.maxUtilization < 0 || f.interfaceCount < 0) return null;
  return { joints: f.interfaceCount, weak: f.overloaded, connected: s?.connectedComponents === 1 };
}

/** "Checked: ..." headline for a finished design - green when nothing is weak, amber otherwise. */
export function checkHeadline(c: JointCheck): { text: string; color: string } {
  if (c.weak > 0) {
    return {
      text: `Checked: buildable, ${c.weak} weak joint${c.weak === 1 ? '' : 's'}`,
      color: 'text-tone-yellow',
    };
  }
  return {
    text: c.connected ? 'Checked: every block connects' : 'Checked: buildable, no weak joints',
    color: 'text-tone-green',
  };
}
