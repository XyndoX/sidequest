import { parseCsv } from "./csv.ts";
import { postShortcode } from "./links.ts";

export interface Rule {
  /** Shortcode of the post the rule applies to. */
  post: string;
  keywords: string[];
  message: string;
  /** Match whole words only (default true). */
  wholeWord: boolean;
}

/**
 * Turn CSV text into rules. Columns: post (shortcode or URL), keywords
 * (comma separated), message, whole_word (optional). Rows without a post or
 * without keywords are dropped.
 */
export function toRules(text: string): Rule[] {
  const rules: Rule[] = [];
  for (const row of parseCsv(text)) {
    const post = postShortcode(row.post ?? "") ?? (row.post ?? "");
    const keywords = (row.keywords ?? "")
      .split(",")
      .map((k) => k.trim())
      .filter(Boolean);
    if (!post || keywords.length === 0) continue;
    rules.push({ post, keywords, message: row.message ?? "", wholeWord: row.whole_word === "true" });
  }
  return rules;
}
