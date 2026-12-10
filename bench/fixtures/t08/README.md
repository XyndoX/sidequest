# options

Validation and display helpers for the "new design" options form.

- `options.ts`: the option types, the choices shown in the form, and `parseOptions` (server-side validation).
- `chips.ts`: `optionChips`, the short labels shown on a version card.

`parseOptions` returns `null` for anything invalid (unknown value, non-object input) and fills missing
fields with `'auto'`. Choices are listed in display order; the first one of each option is always `auto`.

Run the tests with `node --experimental-strip-types --test *.test.ts` (Node 22).
