/**
 * Pull the shortcode out of a post or clip URL so a pasted link can be
 * matched against a media item's permalink. Returns null if the value does
 * not look like a post URL.
 */
export function postShortcode(value: string): string | null {
  const match = value.match(/social\.example\/(?:clips?|p|v)\/([A-Za-z0-9_-]+)/i);
  return match ? match[1] : null;
}
