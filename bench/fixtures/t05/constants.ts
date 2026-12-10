// constants.ts: lookup tables for the daily target calculator.

export type ActivityLevel = 'sedentary' | 'light' | 'moderate' | 'active' | 'very_active';

export const PAL: Record<ActivityLevel, number> = {
  sedentary: 1.2,
  light: 1.4,
  moderate: 1.6,
  active: 1.8,
  very_active: 2.0,
};

export const ACTIVITY_LABELS: Record<ActivityLevel, { en: string; de: string }> = {
  sedentary: { en: 'Sedentary', de: 'Sitzend' },
  light: { en: 'Lightly active', de: 'Wenig aktiv' },
  moderate: { en: 'Moderately active', de: 'Moderat' },
  active: { en: 'Active', de: 'Aktiv' },
  very_active: { en: 'Very active', de: 'Sehr aktiv' },
};

export type GoalType = 'cut' | 'maintain' | 'bulk';

/** kcal delta applied on top of maintenance TDEE. */
export const GOAL_DELTA: Record<GoalType, number> = {
  cut: -400,
  maintain: 0,
  bulk: 300,
};

export const GOAL_LABELS: Record<GoalType, string> = {
  cut: 'Lose fat',
  maintain: 'Maintain weight',
  bulk: 'Build muscle',
};

/** Optional biological sex. */
export type Sex = 'm' | 'f' | 'x';

/**
 * The constant term of Mifflin-St Jeor. 'm' / 'f' are the textbook values;
 * 'x' and "not given" share the sexless average this module started with, so
 * omitting the field reproduces the older numbers exactly.
 */
export const SEX_BMR_OFFSET: Record<Sex, number> = { m: 5, f: -161, x: -78 };
export const SEXLESS_BMR_OFFSET = -78;

export function bmrOffset(sex?: Sex | null): number {
  return sex ? SEX_BMR_OFFSET[sex] : SEXLESS_BMR_OFFSET;
}
