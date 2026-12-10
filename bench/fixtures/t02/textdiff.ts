// A document's version diff: lines by longest common subsequence, then words inside a changed line (a removed line paired
// with the added line that replaced it). Documents are short (a few hundred lines), so the O(n·m) table is fine.

export interface DiffLine {
  kind: 'same' | 'add' | 'del';
  text: string;
}
export interface DiffPart {
  kind: 'same' | 'add' | 'del';
  text: string;
}

function lcsDiff(a: string[], b: string[]): DiffPart[] {
  // lcs[i][j] = length of the LCS of a[i..] and b[j..]
  const lcs = Array.from({ length: a.length + 1 }, () => new Uint32Array(b.length + 1));
  for (let i = a.length - 1; i >= 0; i--)
    for (let j = b.length - 1; j >= 0; j--)
      lcs[i]![j] =
        a[i] === b[j] ? lcs[i + 1]![j + 1]! + 1 : Math.max(lcs[i + 1]![j]!, lcs[i]![j + 1]!);
  const out: DiffPart[] = [];
  let i = 0;
  let j = 0;
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) (out.push({ kind: 'same', text: a[i++]! }), j++);
    else if (lcs[i + 1]![j]! >= lcs[i]![j + 1]!) out.push({ kind: 'del', text: a[i++]! });
    else out.push({ kind: 'add', text: b[j++]! });
  }
  while (i < a.length) out.push({ kind: 'del', text: a[i++]! });
  while (j < b.length) out.push({ kind: 'add', text: b[j++]! });
  return out;
}

export const diffLines = (before: string, after: string): DiffLine[] =>
  lcsDiff(before.split('\n'), after.split('\n'));

/** Words and runs of spaces; punctuation stays attached to its word. Neighbouring parts of one kind are merged. */
export function diffWords(before: string, after: string): DiffPart[] {
  const tokens = (s: string) => s.match(/\s+|[\p{L}\p{N}_]+|[^\s\p{L}\p{N}_]/gu) ?? [];
  const out: DiffPart[] = [];
  for (const p of lcsDiff(tokens(before), tokens(after))) {
    const last = out.at(-1);
    if (last?.kind === p.kind) last.text += p.text;
    else out.push({ ...p });
  }
  return out;
}

/** A row of the rendered diff: a changed line carries its word parts (only the kinds that belong to its side). */
export type DiffRow = DiffLine & { parts?: DiffPart[] };

/** diffLines, with every removed line that is followed by an added one (in the same run) diffed by words against it. */
export function diffRows(before: string, after: string): DiffRow[] {
  const lines: DiffRow[] = diffLines(before, after);
  for (let i = 0; i < lines.length;) {
    if (lines[i]!.kind !== 'del') {
      i++;
      continue;
    }
    let d = i;
    while (lines[d]?.kind === 'del') d++;
    let a = d;
    while (lines[a]?.kind === 'add') a++;
    for (let k = 0; k < Math.max(d - i, a - d); k++) {
      const del = lines[i + k]!;
      const add = lines[d + k]!;
      const parts = diffWords(del.text, add.text);
      del.parts = parts.filter((p) => p.kind !== 'add');
      add.parts = parts.filter((p) => p.kind !== 'del');
    }
    i = a;
  }
  return lines;
}
