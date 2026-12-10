// Unified diff (`git diff`, as the host delivers it) → files, hunks and numbered lines; and review comments → one
// prompt any harness understands. Dependency-free on purpose.

export interface DiffLine {
  kind: 'add' | 'del' | 'ctx';
  oldNo: number | null;
  newNo: number | null;
  text: string;
}
export interface DiffHunk {
  header: string;
  lines: DiffLine[];
}
export interface DiffFile {
  /** Path after the change (before it, for a deleted file). */
  path: string;
  oldPath: string | null;
  status: 'added' | 'deleted' | 'renamed' | 'modified';
  binary: boolean;
  additions: number;
  deletions: number;
  hunks: DiffHunk[];
}

/** Git C-quotes unusual paths ("a/tab\there"); core.quotepath=false keeps umlauts and spaces as they are. */
function unquote(p: string): string {
  if (!p.startsWith('"')) return p;
  try {
    return JSON.parse(p) as string;
  } catch {
    return p.slice(1, -1);
  }
}
const strip = (p: string) => unquote(p.replace(/\t$/, '')).replace(/^[ab]\//, '');

export function parseDiff(diff: string): DiffFile[] {
  const files: DiffFile[] = [];
  let file: DiffFile | null = null;
  let hunk: DiffHunk | null = null;
  let oldNo = 0;
  let newNo = 0;
  for (const line of diff.split('\n')) {
    if (line.startsWith('diff --git ')) {
      // "a/P b/P": both halves are equal unless renamed, which also works when P contains " b/". Renames and
      // "+++ b/P" lines below overwrite this guess.
      const rest = line.slice('diff --git '.length);
      file = {
        path: strip(rest.slice(Math.ceil(rest.length / 2))),
        oldPath: null,
        status: 'modified',
        binary: false,
        additions: 0,
        deletions: 0,
        hunks: [],
      };
      files.push(file);
      hunk = null;
      continue;
    }
    if (!file) continue;
    const m = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(line);
    if (m) {
      oldNo = Number(m[1]);
      newNo = Number(m[2]);
      hunk = { header: line, lines: [] };
      file.hunks.push(hunk);
      continue;
    }
    if (hunk) {
      if (line.startsWith('+')) {
        hunk.lines.push({ kind: 'add', oldNo: null, newNo: newNo++, text: line.slice(1) });
        file.additions++;
      } else if (line.startsWith('-')) {
        hunk.lines.push({ kind: 'del', oldNo: oldNo++, newNo: null, text: line.slice(1) });
        file.deletions++;
      } else if (line.startsWith(' ')) {
        hunk.lines.push({ kind: 'ctx', oldNo: oldNo++, newNo: newNo++, text: line.slice(1) });
      } // "\ No newline at end of file" and the final empty line carry no content
      continue;
    }
    if (line.startsWith('new file mode')) file.status = 'added';
    else if (line.startsWith('deleted file mode')) file.status = 'deleted';
    else if (line.startsWith('rename from '))
      ((file.status = 'renamed'), (file.oldPath = unquote(line.slice('rename from '.length))));
    else if (line.startsWith('rename to ')) file.path = unquote(line.slice('rename to '.length));
    else if (line.startsWith('Binary files ') || line === 'GIT binary patch') file.binary = true;
    else if (line.startsWith('+++ ') && line !== '+++ /dev/null') file.path = strip(line.slice(4));
    else if (line.startsWith('--- ') && line !== '--- /dev/null' && file.status === 'deleted')
      file.path = strip(line.slice(4));
  }
  return files;
}

export interface ReviewComment {
  /** Stable per line: path, side and line number. */
  key: string;
  path: string;
  /** Line number in the new file, or in the old file for a removed line. */
  line: number;
  side: 'new' | 'old';
  quote: string;
  body: string;
}

export const commentKey = (path: string, l: DiffLine) =>
  l.kind === 'del' ? `${path}\0old\0${l.oldNo}` : `${path}\0new\0${l.newNo}`;

/** One prompt for all comments: file, line and the quoted line for each, so the agent can find it on its own. */
export function formatReviewComments(comments: ReviewComment[]): string {
  const parts = comments.map((c, i) => {
    const where =
      c.side === 'new'
        ? `line ${c.line}`
        : `line ${c.line} of the previous version (a line you removed)`;
    const body = c.body
      .trim()
      .split('\n')
      .map((l) => `   ${l}`)
      .join('\n');
    return `${i + 1}. ${c.path}, ${where}:\n   > ${c.quote}\n${body}`;
  });
  return `Review comments on your changes in this workspace. Please address each one:\n\n${parts.join('\n\n')}`;
}
