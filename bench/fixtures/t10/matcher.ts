/**
 * Keyword matcher
 *
 * Matches comment text against a set of keywords with support for:
 * - Case-insensitive matching
 * - Whole-word or partial matching
 * - Multi-keyword OR logic (any match = true)
 * - Emoji and special character stripping
 */
import { foldDiacritics, stripSpecialCharacters } from "./text.ts";

export interface KeywordMatchResult {
  matched: boolean;
  matchedKeyword: string | null;
}

/**
 * A trigger keyword that is purely digits (optionally mixed with the letter
 * "o"/"O", the character it gets confused with) - e.g. "08", "17".
 */
function isNumericLikeKeyword(cleanedKeyword: string): boolean {
  return /^[0-9oO]+$/.test(cleanedKeyword);
}

/**
 * Fold the letter O into the digit 0. Commenters routinely type "O8" for a
 * "08" trigger word. Scoped to numeric-like keywords only so a real word
 * keyword ("love", "more info") is never affected.
 */
function foldNumericHomoglyphs(value: string): string {
  return value.replace(/o/gi, "0");
}

function clean(value: string): string {
  return foldDiacritics(stripSpecialCharacters(value)).toLowerCase();
}

/**
 * Check if a comment text matches any of the given keywords.
 *
 * Both sides are stripped of special characters and folded for Latin
 * diacritics before comparison, so "PREÇO" matches a "preco" keyword.
 *
 * @param commentText - The raw comment text to check
 * @param keywords - Array of keywords to match against
 * @param wholeWordMatch - If true, keyword must be a standalone word.
 *                         If false, partial matches are allowed (e.g. "linking" matches "link").
 *                         Defaults to false.
 * @returns Match result with the first matched keyword (if any)
 */
export function matchKeywords(
  commentText: string,
  keywords: string[],
  wholeWordMatch: boolean = true
): KeywordMatchResult {
  if (!commentText || keywords.length === 0) {
    return { matched: false, matchedKeyword: null };
  }

  const cleanedText = clean(commentText);
  if (!cleanedText) {
    return { matched: false, matchedKeyword: null };
  }

  for (const keyword of keywords) {
    const cleanedKeyword = clean(keyword);
    if (!cleanedKeyword) continue;

    // Only numeric-like keywords get the O/0 fold.
    const numericLike = isNumericLikeKeyword(cleanedKeyword);
    const compareText = numericLike ? foldNumericHomoglyphs(cleanedText) : cleanedText;
    const compareKeyword = numericLike ? foldNumericHomoglyphs(cleanedKeyword) : cleanedKeyword;

    if (wholeWordMatch) {
      const escapedKeyword = compareKeyword.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      // Unicode-aware "whole word": the keyword must not be flanked by another
      // letter or number.
      const regex = new RegExp(`(?<![\\p{L}\\p{N}])${escapedKeyword}(?![\\p{L}\\p{N}])`, "iu");
      if (regex.test(compareText)) {
        return { matched: true, matchedKeyword: keyword };
      }
    } else if (compareText.includes(compareKeyword)) {
      return { matched: true, matchedKeyword: keyword };
    }
  }

  return { matched: false, matchedKeyword: null };
}
