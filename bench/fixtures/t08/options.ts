/**
 * Options for "Start a new design": the contract with the generator (it honours
 * them and infers each 'auto' from the request text). Shared by the form
 * (client) and the server action (validation), so it stays free of server imports.
 */
export type DesignOptions = {
  scale: 'auto' | 'micro' | 'figure' | 'display';
  purpose: 'auto' | 'showcase' | 'playset';
  size: 'auto' | 's' | 'm' | 'l' | 'xl';
};

export type Choice<V extends string> = { value: V; label: string; hint: string };

/** Choices in display order, each with the one-line explanation the form shows under the control. */
export const OPTION_CHOICES: { [K in keyof DesignOptions]: { label: string; choices: Choice<DesignOptions[K]>[] } } = {
  scale: {
    label: 'Scale',
    choices: [
      { value: 'auto', label: 'Auto', hint: 'Your description decides the scale.' },
      { value: 'micro', label: 'Micro', hint: 'Tiny scale: whole scenes on a small base, no interiors.' },
      { value: 'figure', label: 'Figure', hint: 'Figure scale: doors and windows a toy figure fits through.' },
      { value: 'display', label: 'Display', hint: 'One large sculptural subject.' },
    ],
  },
  purpose: {
    label: 'Purpose',
    choices: [
      { value: 'auto', label: 'Auto', hint: 'Your description decides what it is for.' },
      { value: 'showcase', label: 'Showcase', hint: 'A display model, finished on every face.' },
      { value: 'playset', label: 'Playset', hint: 'Opens up for play: open back or lift-off roof, furnished rooms, sturdy.' },
    ],
  },
  size: {
    label: 'Size',
    choices: [
      { value: 'auto', label: 'Auto', hint: 'Sized to the subject.' },
      { value: 's', label: 'S', hint: 'Up to about 400 pieces.' },
      { value: 'm', label: 'M', hint: 'About 500–1,000 pieces.' },
      { value: 'l', label: 'L', hint: 'About 1,000–2,000 pieces.' },
      { value: 'xl', label: 'XL', hint: 'About 2,000–3,500 pieces.' },
    ],
  },
};

// TODO: drop this export once the form reads its defaults from the server (done in v2)
export const DEFAULT_OPTIONS: DesignOptions = { scale: 'auto', purpose: 'auto', size: 'auto' };

const KEYS = ['scale', 'purpose', 'size'] as const;

/**
 * Server-side validation (trust boundary): missing fields become 'auto'; any unknown value, or a non-object,
 * rejects the whole thing (null) rather than silently building something the user did not ask for.
 */
export function parseOptions(raw: unknown): DesignOptions | null {
  if (raw == null) return { ...DEFAULT_OPTIONS };
  if (typeof raw !== 'object') return null;
  const r = raw as Record<string, unknown>;
  const out = { ...DEFAULT_OPTIONS } as Record<keyof DesignOptions, string>;
  for (const k of KEYS) {
    const v = r[k];
    if (v == null || v === '') continue;
    if (typeof v !== 'string' || !OPTION_CHOICES[k].choices.some((c) => c.value === v)) return null;
    out[k] = v;
  }
  return out as DesignOptions;
}
