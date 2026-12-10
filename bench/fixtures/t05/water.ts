// water.ts: daily water target.

const WATER_ML_PER_KG = 35;
const WATER_ROUND_STEP = 250;

/** 35 ml/kg bodyweight, rounded to the nearest 250 ml. */
export function waterTargetMl(weightKg: number): number {
  const raw = WATER_ML_PER_KG * weightKg;
  return Math.floor(raw / WATER_ROUND_STEP) * WATER_ROUND_STEP;
}
