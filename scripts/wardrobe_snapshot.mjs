// Freezes the wardrobe guard's behaviour, so a refactor can be proven not to have changed what Miya may
// say. `npm run wardrobe:snapshot` rewrites the fixture; `npm run wardrobe:diff` explains the difference
// between the fixture and the code as it is now, line by line, and exits non-zero when there is one.
//
// The encoding and the corpus live in `tests/support/` because the test and this script must agree
// exactly — see `tests/support/wardrobeSnapshot.ts`.
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { buildCorpus } from '../tests/support/wardrobeCorpus.ts';
import { buildWardrobeSnapshot, diffSnapshots } from '../tests/support/wardrobeSnapshot.ts';

const FIXTURE = fileURLToPath(new URL('../tests/fixtures/wardrobe.guard.json', import.meta.url));
const next = buildWardrobeSnapshot();
const corpus = buildCorpus();

if (process.argv.includes('--diff')) {
  const previous = JSON.parse(readFileSync(FIXTURE, 'utf8'));
  if (previous.dataDigest !== next.dataDigest) {
    console.log(`outfit data changed: ${previous.dataDigest} → ${next.dataDigest}`);
  }
  const { moved, added, removed } = diffSnapshots(previous, next, corpus);
  for (const difference of moved) console.log(difference);
  if (added.length) console.log(`${added.length} new lines nobody has judged yet, e.g. «${added[0]}»`);
  if (removed.length) console.log(`${removed.length} frozen lines are gone from the code`);
  const reasonsMoved = previous.reasons.length !== next.reasons.length || previous.reasons.some((r, i) => r !== next.reasons[i]);
  if (reasonsMoved) {
    const fresh = next.reasons.filter((r) => !previous.reasons.includes(r));
    console.log(`the reason table changed (${previous.reasons.length} → ${next.reasons.length}); new:
  ${fresh.join('\n  ') || '(none — a message was reworded)'}`);
  }
  const clean = !moved.length && !added.length && !removed.length && !reasonsMoved && previous.dataDigest === next.dataDigest;
  if (clean) console.log('no behavioural difference');
  process.exit(moved.length || reasonsMoved ? 1 : 0);
}

writeFileSync(FIXTURE, `${JSON.stringify(next, null, 0)}\n`);
console.log(
  `frozen ${corpus.length} lines × ${Object.keys(next.guard).length} keys, ${next.reasons.length} reasons, data ${next.dataDigest}`,
);
