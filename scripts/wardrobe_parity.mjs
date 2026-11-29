// Proves a wardrobe refactor changed nothing, against any git ref: `npm run wardrobe:parity -- <ref>`.
//
// The frozen fixture in `tests/fixtures/` is the day-to-day net. This is the heavier tool for the day someone
// wants to restructure the guard itself: it takes the old module out of git, runs both implementations over the
// current corpus and every wardrobe, and compares allowed/denied AND the reason text. 55 080 pairs, a second of
// work, no browser.
//
// It is also how the slot refactor was verified: `npm run wardrobe:parity -- dc918df` reported 0 differences
// before the old file was deleted.
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const ref = process.argv[2];
if (!ref) {
  console.error('usage: npm run wardrobe:parity -- <git-ref>');
  process.exit(2);
}

const source = execFileSync('git', ['show', `${ref}:src/domain/wardrobe.ts`], { encoding: 'utf8' });
// The old module imports `./types.ts`; it is dropped next to the current one so that import still resolves, and
// removed again whatever happens.
const scratch = join('src', 'domain', `_parity_${process.pid}.ts`);
writeFileSync(scratch, source);
let scratchDir = null;
try {
  const old = await import(pathToFileURL(join(process.cwd(), scratch)).href);
  const next = await import(pathToFileURL(join(process.cwd(), 'src/domain/wardrobe.ts')).href);
  const { buildCorpus } = await import(pathToFileURL(join(process.cwd(), 'tests/support/wardrobeCorpus.ts')).href);
  const corpus = buildCorpus();
  const differences = [];
  let checked = 0;
  for (const day of [1, 2, 3, 4, 5, 6]) {
    for (const stage of [0, 1, 2, 3, 4]) {
      const before = old.WARDROBES[day][stage];
      const after = next.WARDROBES[day][stage];
      for (const line of corpus) {
        checked += 1;
        const a = old.contradictsWardrobe(line, before);
        const b = next.contradictsWardrobe(line, after);
        if (a === b) continue;
        if (differences.length < 25) differences.push(`day ${day} stage ${stage} «${line}»\n    ${ref}: ${a}\n    HEAD: ${b}`);
      }
    }
  }
  for (const difference of differences) console.log(difference);
  console.log(`${ref} vs HEAD: ${checked} pairs, ${differences.length ? `${differences.length} differences` : 'identical'}`);
  process.exitCode = differences.length ? 1 : 0;
} finally {
  rmSync(scratch, { force: true });
  if (scratchDir) rmSync(scratchDir, { recursive: true, force: true });
  rmSync(mkdtempSync(join(tmpdir(), 'parity-')), { recursive: true, force: true });
}
