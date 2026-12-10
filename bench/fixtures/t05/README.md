# daily target calculator

- `constants.ts`: activity factors (PAL), goal deltas and labels, sex offsets for Mifflin-St Jeor.
- `calc.ts`: `computeTargets(input)` returns kcal, protein, carbs and fat.
  Protein is 2.0 g/kg, fat is 25% of kcal, carbs fill the rest.
- `water.ts`: `waterTargetMl(weightKg)`.

Run the tests with `node --experimental-strip-types --test *.test.ts` (Node 22).
