# rating

Small pure helpers that turn a design's stability report into display text.

- `rating.ts`: `verdictOf` (stable / delicate / fragile), `jointCheck`, `checkHeadline`.
- `regions.ts`: `regionLabel` and `regionsPhrase` for "handle the base back gently" style advice.

Verdict thresholds: `stable` needs balance >= 60 and structural >= 60; `fragile` is structural below 20;
everything else is `delicate`.

Run the tests with `node --experimental-strip-types --test *.test.ts` (Node 22).
