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
  if (previous.corpusDigest !== next.corpusDigest) {
    console.log(`the corpus itself changed: ${previous.corpus} → ${next.corpus} lines (${previous.corpusDigest} → ${next.corpusDigest})`);
  }
  if (previous.dataDigest !== next.dataDigest) {
    console.log(`outfit data changed: ${previous.dataDigest} → ${next.dataDigest}`);
  }
  const differences = diffSnapshots(previous, next, corpus);
  for (const difference of differences) console.log(difference);
  if (!differences.length && previous.corpusDigest === next.corpusDigest && previous.dataDigest === next.dataDigest) {
    console.log('no behavioural difference');
  }
  process.exit(differences.length ? 1 : 0);
}

writeFileSync(FIXTURE, `${JSON.stringify(next, null, 0)}\n`);
console.log(
  `frozen ${corpus.length} lines × ${Object.keys(next.guard).length} wardrobes, ${next.reasons.length} reasons, ` +
    `corpus ${next.corpusDigest}, data ${next.dataDigest}`,
);
