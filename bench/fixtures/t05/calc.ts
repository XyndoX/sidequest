// calc.ts: pure daily-target calculator.
// Mifflin-St Jeor times an activity factor (PAL), plus a goal delta, floored at
// a safe minimum. The sex term is OPTIONAL: "prefer not to say" is a first-class
// answer, so an unknown sex falls back to the sexless-averaged constant (-78 =
// the midpoint of Mifflin's +5 / -161). Never guessed, only averaged.
import { PAL, GOAL_DELTA, bmrOffset } from './constants.ts';
import type { ActivityLevel, GoalType, Sex } from './constants.ts';

export type CalcInput = {
  heightCm: number;
  weightKg: number;
  birthYear: number;
  nowYear: number;
  activity: ActivityLevel;
  goal: GoalType;
  /** Optional: omitted / null uses the sexless average (-78). */
  sex?: Sex | null;
};

export type MacroTargets = {
  kcal: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
};

const KCAL_FLOOR = 1200;
const PROTEIN_G_PER_KG = 2.0;
const FAT_KCAL_SHARE = 0.3;

/**
 * Mifflin-St Jeor (10*kg + 6.25*cm - 5*age + sexOffset) x PAL, plus the goal
 * delta, floored at 1500 kcal. sexOffset is +5 (m) / -161 (f) / -78 (x or not
 * given: the sexless average).
 * - protein = 2.0 g/kg bodyweight, rounded to the nearest 5g.
 * - fat = 30% of kcal / 9, rounded to the nearest gram.
 * - carbs = whatever kcal remains after protein + fat, / 4, rounded (never negative).
 */
export function computeTargets(i: CalcInput): MacroTargets {
  const age = i.nowYear - i.birthYear;
  const bmr = 10 * i.weightKg + 6.25 * i.heightCm - 5 * age + bmrOffset(i.sex);
  const tdee = Math.round(bmr * PAL[i.activity]);
  const kcal = Math.max(KCAL_FLOOR, tdee + GOAL_DELTA[i.goal]);

  const protein_g = Math.round((PROTEIN_G_PER_KG * i.weightKg) / 5) * 5;
  const fat_g = Math.round((FAT_KCAL_SHARE * kcal) / 9);
  const remainingKcal = kcal - protein_g * 4 - fat_g * 9;
  const carbs_g = Math.max(0, Math.round(remainingKcal / 4));

  return { kcal, protein_g, carbs_g, fat_g };
}
