import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import test from 'node:test';
import { readWebpDims } from './helpers/plateGeometry.ts';
import { DAY9_ID, DAY9_PLATES, DAY9_PLATE_URLS, getDay9Plate, getDay9PlateById } from '../src/domain/day9Assets.ts';

/**
 * День 9 записан в игру как АССЕТЫ, и только так (указание пользователя s21z24).
 *
 * Эти тесты держат ровно то, что обещано: шесть кадров лестницы существуют, лежат в каноничной коробке
 * 1024×1526 с альфой, совпадают с реестром и с записью в `deliverables/day9/set/approved.json`. Они
 * намеренно НЕ трогают движок, диалоги и чат: дня 9 в игровой логике ещё нет, и тест не должен
 * притворяться, что есть.
 */

const ART = 'public/art';
const APPROVED = JSON.parse(readFileSync('deliverables/day9/set/approved.json', 'utf8')) as {
  day: number;
  stages: Record<string, { plate: string; source: string; prompt: string; pose: string; note: string }>;
};

test('day 9 ladder is six plates, in order, s0..s5', () => {
  assert.equal(DAY9_ID, 9);
  assert.deepEqual(DAY9_PLATES.map(p => p.id), ['s0', 's1', 's2', 's3', 's4', 's5']);
  assert.deepEqual(DAY9_PLATES.map(p => p.index), [0, 1, 2, 3, 4, 5]);
  assert.equal(getDay9Plate(3)?.id, 's3');
  assert.equal(getDay9PlateById('s5')?.pose, 'aftermath_collapsed');
  assert.equal(getDay9Plate(9), undefined);
});

test('every day 9 plate ships at the canonical 1024x1526 box with alpha', () => {
  for (const plate of DAY9_PLATES) {
    const file = join(ART, plate.plateUrl.replace('/art/', ''));
    assert.ok(existsSync(file), `${file} missing — run: python3 scripts/key_plate.py <source> ${file}`);
    const dims = readWebpDims(readFileSync(file));
    assert.ok(dims, `${file} is not a readable webp`);
    assert.equal(dims.width, 1024, plate.id);
    assert.equal(dims.height, 1526, plate.id);
    assert.equal(dims.alpha, true, `${plate.id} lost its alpha — the room would show a matte box`);
  }
});

test('the registry and the approved record agree on all six frames', () => {
  for (const plate of DAY9_PLATES) {
    const approved = APPROVED.stages[plate.id];
    assert.ok(approved, `approved.json has no ${plate.id}`);
    // approved.json keeps repo paths; the registry keeps what the game loads
    assert.equal('/' + approved.plate.replace(/^public\//, ''), plate.plateUrl, plate.id);
    assert.equal(approved.pose, plate.pose, plate.id);
    assert.ok(approved.note.length > 20, `${plate.id} needs a note`);
    assert.ok(approved.prompt.length > 0, `${plate.id} needs the prompt that made it`);
  }
  assert.equal(APPROVED.day, 9);
  assert.equal(Object.keys(APPROVED.stages).length, 6);
});

test('s2 is the frame the user corrected it to', () => {
  // os4_a and os5_a are the same pose drawn twice; the user picked os5_a (s21z25). The register must not
  // drift back to the weaker take, and the source must be the bigger master, not the 848 render.
  const s2 = APPROVED.stages.s2!;
  assert.equal(s2.source, 'deliverables/day9/lab/os5_a_hips_off_edge.png');
  assert.equal(getDay9PlateById('s2')?.pose, 'chair_hips_off_edge');
});

test('s3 stays the gold reference and s5 is the approved finale', () => {
  const gold = DAY9_PLATES.filter(p => p.gold);
  assert.deepEqual(gold.map(p => p.id), ['s3'], 'exactly one gold frame: s3');
  const s5 = APPROVED.stages.s5!;
  assert.equal(s5.source, 'deliverables/day9/lab/s5_r21_sole_corner.png');
  assert.ok(existsSync(s5.source), 'the approved s5 render must stay on disk as the record');
});

test('the manifest covers the day 9 plates', () => {
  const manifest = JSON.parse(readFileSync(join(ART, 'manifest.json'), 'utf8')) as Record<string, { plate: boolean }>;
  for (const url of DAY9_PLATE_URLS) {
    const entry = manifest[url.replace('/art/', '')];
    assert.ok(entry, `${url} is not in the manifest — run: python3 scripts/art_manifest.py`);
    assert.equal(entry.plate, true, `${url} is not registered as a heroine plate`);
  }
});

test('day 9 assets do not drag gameplay in', async () => {
  // the module is data: importing it must not need a window, a fetch or the engine
  assert.equal((globalThis as { window?: unknown }).window, undefined);
  const mod = (await import('../src/domain/day9Assets.ts')) as Record<string, unknown>;
  const gameplay = Object.keys(mod).filter(k => /^(startDay9|DAY9_SUB_GOAL_STAGES|DAY9_FINALE_SUBS|DAY9_STEP_LABELS)$/.test(k));
  assert.deepEqual(gameplay, [], 'no day 9 gameplay in this step — assets only');
  const source = readFileSync('src/domain/day9Assets.ts', 'utf8');
  assert.ok(!/from ["'][^"']*(engine|chat|heroine)/.test(source), 'day 9 assets must not import the engine, the chat or the stage yet');
});
