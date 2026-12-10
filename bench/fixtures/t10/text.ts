/**
 * Text cleanup helpers used before keyword comparison.
 *
 * Everything uses Unicode property escapes (\p{L} letters, \p{N} numbers) with
 * the `u` flag so non-Latin scripts work; ASCII \w and \b would treat every
 * Cyrillic or accented letter as a separator.
 */

// TODO: strip zero-width joiners here too (the caller does it since v2)

/**
 * Strip emojis and special characters from text, keeping only
 * letters (any script), numbers, combining marks and whitespace.
 */
export function stripSpecialCharacters(text: string): string {
  return text
    .replace(
      /[\u{1F600}-\u{1F64F}\u{1F300}-\u{1F5FF}\u{1F680}-\u{1F6FF}\u{1F1E0}-\u{1F1FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE00}-\u{FE0F}\u{1F900}-\u{1F9FF}\u{1FA00}-\u{1FA6F}\u{1FA70}-\u{1FAFF}\u{200D}\u{20E3}]/gu,
      ""
    )
    // \p{M} has to be kept: a combining mark is neither a letter nor a number,
    // so without it "señor" typed in NFD becomes "sen or". foldDiacritics
    // decides later, per script, which marks to drop.
    .replace(/[^\p{L}\p{N}\p{M}\s]/gu, " ")
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Remove diacritics from Latin-script text, leaving every other script
 * untouched. The usual one-liner (NFD + delete \p{M}) would change words in
 * Devanagari, Cyrillic ("й" becomes "и") and Japanese (dakuten), so only
 * marks whose base character is Latin are dropped.
 *
 * Input is decomposed first so precomposed (U+00E9) and decomposed
 * (U+0065 U+0301) input behave the same.
 */
export function foldDiacritics(text: string): string {
  let out = "";
  let baseIsLatin = false;

  for (const char of text.normalize("NFD")) {
    if (/\p{M}/u.test(char)) {
      // A mark inherits the script of the base character before it.
      if (!baseIsLatin) out += char;
      continue;
    }
    baseIsLatin = /\p{Script=Latin}/u.test(char);
    out += char;
  }

  return out.normalize("NFC");
}
