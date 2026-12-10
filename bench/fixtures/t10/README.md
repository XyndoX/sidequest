# keyword matcher

Decides whether a comment contains one of a campaign's trigger keywords.

- `text.ts`: `stripSpecialCharacters` and `foldDiacritics` (clean-up before comparing).
- `matcher.ts`: `matchKeywords(text, keywords, wholeWord = true)` returns the first keyword that matches.

Matching is case-insensitive, ignores emoji and punctuation, and treats "preço" and "preco" as equal.
With `wholeWord` the keyword must not touch another letter or digit; without it a substring is enough.

Run the tests with `node --experimental-strip-types --test *.test.ts` (Node 22).
