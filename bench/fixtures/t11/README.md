# chainlib

Small helpers for a link-and-station grid game.

- `adjacency.ts`: neighbour lookups and the station spacing rule.
- `longest.ts`: `longestChain(grid, owner)` returns the longest run of links an owner has. A station owned by a rival on a node cuts the run there.
- `award.ts`: `updateHolder` decides who holds the longest-chain award. A chain needs at least 6 links to take the award, and the current holder keeps it on a tie.

Run the tests with `node --experimental-strip-types --test *.test.ts`.
