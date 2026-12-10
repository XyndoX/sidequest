import { OPTION_CHOICES } from './options.ts';
import type { DesignOptions } from './options.ts';

/** Chips for a version card: the non-auto choices, e.g. ["Figure scale", "Playset", "Size M"]. */
export function optionChips(o: DesignOptions | null | undefined): string[] {
  if (!o) return [];
  const label = (k: keyof DesignOptions) => OPTION_CHOICES[k].choices.find((c) => c.value === o[k])?.label ?? o[k];
  const out: string[] = [];
  if (o.scale !== 'auto') out.push(`${label('scale')} scale`);
  if (o.purpose !== 'auto') out.push(label('purpose'));
  if (o.size !== 'auto') out.push(`Size ${label('size')}`);
  return out;
}
