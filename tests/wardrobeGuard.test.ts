/**
 * The wardrobe guard is frozen.
 *
 * `contradictsWardrobe` decides what Miya is allowed to say about the clothes on the plate she is drawn in:
 * a line that claims her socks slipped while the art shows them pulled up is dropped before it is ever
 * spoken. That is five hundred lines of regex judges, six costumes, thirty wardrobes — the one place in the
 * game where a refactor can change the writing without changing a single test, because every regex "works".
 *
 * So the behaviour itself is the fixture: 1 836 lines of the game's own copy (plus a garment × sentence
 * matrix) × 30 wardrobes, with the verdict recorded for every pair. The refactor that moved the guard into
 * `src/domain/costume/` was done against this net, and every future edit runs through it too.
 *
 * A failure here is not automatically a bug: an intentional change to what she may say is fine, it just has
 * to be re-frozen — `npm run wardrobe:diff` explains what moved, `npm run wardrobe:snapshot` accepts it.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

import { buildCorpus } from './support/wardrobeCorpus.ts';
import { DAYS, STAGES, buildWardrobeSnapshot, diffSnapshots, frozenVerdict } from './support/wardrobeSnapshot.ts';
import type { WardrobeSnapshot } from './support/wardrobeSnapshot.ts';
import { WARDROBES, contradictsWardrobe, filterWardrobeLines, getWardrobe } from '../src/domain/wardrobe.ts';

const fixture: WardrobeSnapshot = JSON.parse(
  readFileSync(new URL('./fixtures/wardrobe.guard.json', import.meta.url), 'utf8'),
);

test('the outfit table itself did not move', () => {
  const actual = buildWardrobeSnapshot();
  // The data digest covers all thirty wardrobes, field by field: hoodie, top, leggings, socks, straps,
  // midriff and every per-costume extra (sheet, fishnets, yoga kit, bikini kit, denim kit, footwear).
  assert.equal(actual.dataDigest, fixture.dataDigest, 'WARDROBES changed — every outfit claim in the copy is now judged against different data');
});

test('the guard says the same thing about every line of the game it said before', () => {
  const actual = buildWardrobeSnapshot();
  const corpus = buildCorpus();
  const { moved, added, removed } = diffSnapshots(fixture, actual, corpus);
  // A moved verdict is the regression this fixture exists for. A guard that changed what she may say has to be seen
  // by a human, not absorbed by a re-freeze.
  assert.deepEqual(moved, [], `${moved.length} verdicts moved:\n${moved.join('\n')}`);
  // New copy is not a failure of the guard, it is a line nobody has judged yet. It is still a gate: the fixture is
  // only a net over what is in it, so "add a sentence, freeze it" is the honest workflow.
  assert.deepEqual(
    added.slice(0, 10),
    [],
    `${added.length} lines are not in the fixture yet — run \`npm run wardrobe:snapshot\` and re-read the diff`,
  );
  assert.deepEqual(removed, [], `${removed.length} lines the fixture still judges are gone from the code — re-freeze`);
  // The messages are part of the frozen behaviour, not just the codes: they are what the logs carry when a line is
  // dropped on stream, and a rule that still rejects the right sentences for a newly invented reason is a rule that
  // changed. Re-freezing is the way to accept it, deliberately.
  assert.deepEqual(actual.reasons, fixture.reasons, 'the reasons changed — the verdicts may be the same, the words are not');
});

test('every wardrobe is actually reachable through the public getter', () => {
  // The snapshot walks `WARDROBES` directly. This is the check that the table the guard is frozen against is
  // the same table the game reads through `getWardrobe(day, stage)` — including the stage clamp, which is how
  // the short ladders (days 4 and 5 end at stage 3) alias their finale plate.
  for (const day of DAYS) {
    for (const stage of STAGES) {
      assert.deepEqual(getWardrobe(day, stage), WARDROBES[day][stage], `day ${day} stage ${stage}`);
    }
    // A stream day the table does not know still gets a wardrobe instead of falling through to undefined.
    assert.ok(getWardrobe(day, 9));
    assert.ok(getWardrobe(day, -3));
  }
  assert.deepEqual(getWardrobe(0, 0), WARDROBES[1][0]);
  assert.deepEqual(getWardrobe(99, 0), WARDROBES[1][0]);
});

test('the frozen verdicts are the verdicts, on the cases that matter most', () => {
  // A dozen pairs read straight out of the fixture, so a failure of the digest tests above has a
  // human-readable neighbour. These are the sentences the guard exists for: the same words that are a lie
  // on one plate and the plain truth on the next one, which is the whole reason a table and not a grammar.
  const corpus = buildCorpus();
  const at = (needle: string) => {
    const position = corpus.indexOf(needle);
    assert.notEqual(position, -1, `«${needle}» left the corpus — the matrix in tests/support/wardrobeCorpus.ts lost a shape`);
    return position;
  };
  const cases: Array<[string, string, string]> = [
    // Knee-highs: a lie on the frame where they are pulled up, the truth on the frame where they are gathered.
    ['2-0', 'гольфы сползли', 'claims the golf socks slipped while they are pulled up'],
    ['2-2', 'гольфы сползли', 'allowed'],
    // Bare feet exist from stage 3 of Day 1 and nowhere earlier.
    ['1-0', 'босиком', 'describes bare feet/soles while her feet are covered'],
    ['1-3', 'босиком', 'allowed'],
    // The sheet is a cape only in the finale frame — a line may not preview it as the current state.
    ['3-0', 'простыня как плащ', 'the sheet only becomes a cape at the finale'],
    ['3-4', 'простыня как плащ', 'allowed'],
    // Strapless tops: naming a strap is the joke the guard refuses unless it is negated.
    ['4-0', 'бретельки на мне', 'mentions a strap on a strapless top'],
    // The bikini day has no legwear at all, by his standing rule for the costume.
    ['5-0', 'чулки на мне', 'names a garment the micro bikini does not have — bare legs, clear heels, nothing else'],
    // The hoodie is a lie the moment it is off her shoulders, on every day that has one.
    ['5-2', 'худи на мне', 'says she is wearing the hoodie while it is not on her shoulders'],
    // Straps: down at the Day-2 stage 3, so "на месте" is exactly backwards there.
    ['2-3', 'лямки на месте', 'claims the straps are up while they are already down'],
    // The village prop ladder: the cucumber is between her teeth on one frame of four.
    ['6-0', 'огурчик во рту', 'claims the cucumber is in her mouth — only the 61000 frame shows it between her teeth'],
    ['6-3', 'огурчик во рту', 'allowed'],
  ];
  for (const [key, line, expected] of cases) {
    assert.notEqual(at(line), -1);
    assert.equal(frozenVerdict(fixture, line, key), expected, `${key} «${line}»`);
  }
});

test('the guard is a judge, not a filter: an empty pool is the caller\'s problem', () => {
  // `filterWardrobeLines` drops what cannot be true and never invents a replacement; the caller falls back to
  // `safeWardrobeLine`. This is the property the live game depends on when a whole pool contradicts the plate.
  const w = getWardrobe(1, 0);
  assert.deepEqual(filterWardrobeLines(['худи на мне', 'босиком хорошо', 'в гольфах тепло'], w), [
    'худи на мне',
    'в гольфах тепло',
  ]);
  assert.deepEqual(filterWardrobeLines(['босиком хорошо'], w), []);
  assert.ok(contradictsWardrobe('босиком хорошо', w));
  assert.equal(contradictsWardrobe('худи на мне', w), null);
});
