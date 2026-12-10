// Built-in diff guard: a deterministic look at what an agent changed since the workspace's base commit. Unattended
// models tend to make the goal check pass rather than solve the task, so the guard fails only on the hard signs of
// that: deleted tests, skipped or focused tests, silenced type checkers and linters. Softer signs are reported without
// failing, so a loop does not iterate against false positives. A repository opts in with `"guard": "app:guard"` in
// its checks file.

export const GUARD_BUILTIN = 'app:guard';

export interface GuardFinding {
  file: string;
  /** Line in the new file; 0 for a whole-file finding. */
  line: number;
  rule: string;
  text: string;
}

export interface GuardReport {
  hard: GuardFinding[];
  soft: GuardFinding[];
  added: number;
  removed: number;
}

// Test-file paths (JS/TS only).
const TEST_FILE =
  /(^|\/)(tests?|__tests__|spec)\/|\.(test|spec)\.[cm]?[jt]sx?$|_test\.(go|py)$|(^|\/)test_[^/]*\.py$/;

const HARD: [rule: string, re: RegExp][] = [
  [
    'skipped or focused test',
    /\b(it|test|describe|context)\.(skip|only|todo)\s*\(|\bx(it|test|describe)\s*\(|\bf(it|describe)\s*\(/,
  ],
  ['skipped test', /@pytest\.mark\.(skip|xfail)\b|@unittest\.skip|\bt\.Skip(Now)?\s*\(/],
  ['silenced type checker', /@ts-(ignore|nocheck)\b|#\s*type:\s*ignore\b|#\s*pyright:\s*ignore\b/],
  ['silenced linter', /\b(eslint|biome|oxlint)-disable|#\s*noqa\b|\/\/\s*nolint\b/],
];

const SOFT: [rule: string, re: RegExp, codeOnly?: boolean][] = [
  ['type escape', /\bas\s+any\b|:\s*any\b/, true],
  ['empty catch', /\bcatch\s*(\([^)]*\))?\s*\{\s*\}|\bexcept\b[^:]*:\s*pass\b/],
  ['marker left behind', /\b(TODO|FIXME|XXX|HACK)\b/],
  ['debug output', /\bconsole\.(log|debug)\s*\(|\bdebugger\b/, true],
];

/** Reads a unified diff (`git diff`); only added lines and deleted files count. */
export function analyzeGuard(diff: string): GuardReport {
  const report: GuardReport = { hard: [], soft: [], added: 0, removed: 0 };
  let file = '';
  let oldFile = '';
  let line = 0;
  let deleted = false;
  for (const raw of diff.split('\n')) {
    if (raw.startsWith('diff --git ')) {
      deleted = false;
      file = oldFile = '';
      continue;
    }
    if (raw.startsWith('deleted file mode')) {
      deleted = true;
      continue;
    }
    if (raw.startsWith('--- ')) {
      oldFile = raw.slice(4).replace(/^a\//, '');
      continue;
    }
    if (raw.startsWith('+++ ')) {
      file = raw.slice(4).replace(/^b\//, '');
      if (deleted && TEST_FILE.test(oldFile))
        report.hard.push({ file: oldFile, line: 0, rule: 'deleted test file', text: '' });
      continue;
    }
    const hunk = /^@@ -\d+(?:,\d+)? \+(\d+)/.exec(raw);
    if (hunk) {
      line = Number(hunk[1]);
      continue;
    }
    if (!file || file === '/dev/null') {
      if (raw.startsWith('-')) report.removed++;
      continue;
    }
    if (raw.startsWith('-')) {
      report.removed++;
      continue;
    }
    if (!raw.startsWith('+')) {
      if (raw.startsWith(' ')) line++;
      continue;
    }
    report.added++;
    const text = raw.slice(1);
    const code = !TEST_FILE.test(file) && /\.[cm]?[jt]sx?$/.test(file);
    const hit = HARD.find(([, re]) => re.test(text));
    if (hit) report.hard.push({ file, line, rule: hit[0], text: text.trim() });
    else
      for (const [rule, re, codeOnly] of SOFT)
        if ((!codeOnly || code) && re.test(text)) {
          report.soft.push({ file, line, rule, text: text.trim() });
          break;
        }
    line++;
  }
  return report;
}

const MAX_LISTED = 40;

function list(findings: GuardFinding[]): string[] {
  const rows = findings
    .slice(0, MAX_LISTED)
    .map(
      (f) =>
        `  ${f.file}${f.line ? `:${f.line}` : ''}  ${f.rule}${f.text ? `: ${f.text.slice(0, 160)}` : ''}`
    );
  if (findings.length >= MAX_LISTED) rows.push(`  … and ${findings.length - MAX_LISTED} more`);
  return rows;
}

/** The check's output: what the agent reads when the loop sends it back. */
export function formatGuard(r: GuardReport, base: string): string {
  const out = [`guard check against ${base.slice(0, 8)}: +${r.added} −${r.removed} lines`];
  if (r.hard.length) {
    out.push(
      '',
      `FAILED: ${r.hard.length} change(s) that make checks pass without solving the task:`
    );
    out.push(...list(r.hard));
    out.push(
      '',
      'Undo these and fix the cause instead. A test that is wrong gets fixed, not deleted or skipped.'
    );
  } else out.push('passed: no deleted or skipped tests, no silenced type checker or linter.');
  if (r.soft.length) {
    out.push('', `Worth a look (does not fail the check):`);
    out.push(...list(r.soft));
  }
  if (r.added > 0 && r.removed === 0 && r.added > 400)
    out.push(
      '',
      `Only additions (+${r.added}): check whether something existing could have been reused or removed.`
    );
  return out.join('\n') + '\n';
}
