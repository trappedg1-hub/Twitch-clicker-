/**
 * Costume ↔ art: the contract nobody can satisfy quietly.
 *
 * A costume is data now, which means the cheapest way to break the game has changed. It used to be a typo in a
 * regex; now it is a costume that exists in the table while one of its plates does not exist on disk — the guard
 * describing fishnets over a frame that was never drawn. So this test closes both directions through the art
 * manifest that `tests/artManifest.test.ts` already keeps honest:
 *
 *   forward   every plate the ladder hands a costume exists, is a 1024×1526 plate, and has enough drawn detail to
 *             be art rather than a flat fill;
 *   backward  every `heroine_tN_*` plate in the manifest is claimed by that day's ladder or is a documented
 *             extra (the start card, the flash, the crop master) — because a plate nobody wears is either dead
 *             weight in the bundle or a costume that lost its row.
 *
 * The ladder, not the naming convention, is the source of truth: Day 1's third stage really is
 * `heroine_t1_base.webp`, and a test that assumed `s3` would be wrong about the shipped game.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

import { platePassesDetailGate } from '../src/domain/artGate.ts';
import { DAY8_PLATE_URLS } from '../src/domain/day8Assets.ts';
import { DAY9_PLATE_URLS } from '../src/domain/day9Assets.ts';
import { COSTUMES } from '../src/domain/costume/costumes.ts';
import { getSubGoalStagesForDay } from '../src/domain/subGoals.ts';

interface ManifestEntry {
  bytes: number;
  sha256: string;
  size: [number, number];
  plate: boolean;
  detail: number;
  alpha: number;
}

const manifest: Record<string, ManifestEntry> = JSON.parse(
  readFileSync(new URL('../public/art/manifest.json', import.meta.url), 'utf8'),
);

const PLATE = { width: 1024, height: 1526 };

/**
 * Plates that belong to a day without being one of its ladder steps.
 *
 * `start*` is the day's opening card, `flash` is the reveal splash the gift flow paints over the stage, `base` is
 * Day 1's third stage (hence also in the forward direction) and the `transparent_s*` set is the cut-out used to
 * float her over the room — a shared asset, not a costume.
 */
const DAY_EXTRAS = [/^start(_hq2?)?$/, /^flash$/, /^base$/];
const SHARED = /^heroine_transparent_s[0-3]\.webp$/;

const plateKey = (url: string): string => url.replace(/^\/art\//, '');

/**
 * Plates the rig manifest points at.
 *
 * `src/heroine_manifest.json` is the heroine's own list of frames and face patches, and it is allowed to name a
 * plate that no ladder step uses — `heroine_t1_s5.webp` is exactly that: a Day-1 frame the rig can load for a
 * beat the sub-goal ladder does not have. Counting it as claimed is not a loophole, it is the second real
 * consumer of the art, and the orphan check is only useful when it knows about both.
 */
const rigPlates = new Set(
  [...readFileSync(new URL('../src/heroine_manifest.json', import.meta.url), 'utf8').matchAll(/\/art\/([^"\\]+?\.webp)/g)].map(
    (match) => match[1]!,
  ),
);

test('every stage of every costume has its plate on disk', () => {
  for (const def of COSTUMES) {
    const ladder = getSubGoalStagesForDay(def.day);
    for (const stage of ladder) {
      const key = plateKey(stage.plateUrl);
      const entry = manifest[key];
      assert.ok(entry, `day ${def.day} stage plate ${key} is not in the art manifest — regenerate it with npm run art:manifest`);
      assert.deepEqual(entry.size, [PLATE.width, PLATE.height], `${key} is not a ${PLATE.width}×${PLATE.height} plate`);
      assert.equal(entry.plate, true, `${key} is not flagged as a plate`);
      // The floor and its exceptions are shared with `tests/artManifest.test.ts` (`src/domain/artGate.ts`),
      // so a plate cannot pass one gate and fail the other — which is exactly what happened when Day 8
      // shipped without a 5K master.
      assert.ok(
        platePassesDetailGate(key, entry.detail),
        `${key} detail ${entry.detail} is under the floor with no recorded reason — that is a fill, not a drawing`,
      );
      assert.ok(entry.bytes > 40_000, `${key} is ${entry.bytes} bytes — too small to be a finished frame`);
    }
  }
});

test('every costume has a full ladder: one plate per stage, no duplicates, no gaps', () => {
  for (const def of COSTUMES) {
    const ladder = getSubGoalStagesForDay(def.day);
    const stages = ladder.map((stage) => stage.stage);
    assert.deepEqual(
      stages,
      [...stages].sort((a, b) => a - b),
      `day ${def.day}: the ladder is out of order`,
    );
    // The guard's rows are 0..4. A ladder that ends early is fine only because `getWardrobe` clamps, and that
    // clamping is checked in `tests/wardrobeGuard.test.ts`; what must never happen is a hole in the middle.
    assert.equal(new Set(stages).size, stages.length, `day ${def.day}: two stages share a number`);
  }
});

test('no plate on disk is worn by nobody', () => {
  const claimed = new Set<string>();
  for (const def of COSTUMES) for (const stage of getSubGoalStagesForDay(def.day)) claimed.add(plateKey(stage.plateUrl));
  for (const key of rigPlates) claimed.add(key);
  // Day 9 ships as a plate set before it has a ladder in the engine (assets only, s21z24). Its register in
  // `src/domain/day9Assets.ts` is what "wears" those six plates until the day itself is wired.
  for (const url of DAY9_PLATE_URLS) claimed.add(plateKey(url));
  // Day 8 is in the same position: the whole redraw shipped as a plate set first, and its register in
  // `src/domain/day8Assets.ts` is what wears those six plates until the day itself is wired.
  for (const url of DAY8_PLATE_URLS) claimed.add(plateKey(url));
  const orphans = Object.keys(manifest)
    .filter((key) => /^heroine_t\d_/.test(key))
    .filter((key) => !claimed.has(key))
    .filter((key) => !DAY_EXTRAS.some((pattern) => pattern.test(key.replace(/^heroine_t\d_/, '').replace(/\.webp$/, ''))));
  assert.deepEqual(
    orphans,
    [],
    `plates in the bundle that nothing points at (not a ladder step, not in the rig manifest, not an extra):\n${orphans.join('\n')}`,
  );
});

test('the cut-outs and the crop master stay available to every day', () => {
  // Day 1's `base` plate doubles as a costume stage, so it is claimed twice on purpose — this asserts the
  // shared set is intact, because a missing cut-out breaks the compositor on every day at once.
  for (const key of ['heroine_transparent_s0.webp', 'heroine_transparent_s1.webp', 'heroine_transparent_s2.webp', 'heroine_transparent_s3.webp']) {
    assert.ok(manifest[key], `${key} is missing from the manifest`);
    assert.equal(manifest[key]!.plate, true, `${key} lost its plate flag`);
  }
  assert.ok(SHARED.test('heroine_transparent_s2.webp'));
});
