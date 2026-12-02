import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import test from 'node:test';
import { readWebpDims } from './helpers/plateGeometry.ts';
import {
  DAY8_ID,
  DAY8_PLATES,
  DAY8_PLATE_URLS,
  getDay8Gold,
  getDay8Plate,
  getDay8PlateById,
} from '../src/domain/day8Assets.ts';

/**
 * День 8 записан в игру как АССЕТЫ, и только так — та же дисциплина, что у дня 9.
 *
 * Тесты держат ровно обещанное: шесть кадров лестницы существуют, лежат в каноничной коробке
 * 1024×1526 с альфой, совпадают с реестром и с записью в `deliverables/day8/redraw/approved.json`,
 * и золотым кадром остаётся s4. Они намеренно не трогают движок: дня 8 в игровой логике нет.
 */

const ART = 'public/art';
const APPROVED = JSON.parse(readFileSync('deliverables/day8/redraw/approved.json', 'utf8')) as {
  day: number;
  stages: Record<string, { file: string; plate: string; look: string; metrics: Record<string, unknown> }>;
};

test('day 8 ladder is six plates, in order, s0..s5', () => {
  assert.equal(DAY8_ID, 8);
  assert.deepEqual(DAY8_PLATES.map(p => p.id), ['s0', 's1', 's2', 's3', 's4', 's5']);
  assert.deepEqual(DAY8_PLATES.map(p => p.index), [0, 1, 2, 3, 4, 5]);
  assert.equal(getDay8Plate(4)?.id, 's4');
  assert.equal(getDay8PlateById('s5')?.wardrobe, 'kigurumi_at_one_hip_legs_to_the_lens');
  assert.equal(getDay8Plate(8), undefined);
  assert.equal(new Set(DAY8_PLATE_URLS).size, 6, 'two stages share a plate url');
});

test('every day 8 plate ships at the canonical 1024x1526 box with alpha', () => {
  for (const plate of DAY8_PLATES) {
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
  for (const plate of DAY8_PLATES) {
    const approved = APPROVED.stages[plate.id];
    assert.ok(approved, `approved.json has no ${plate.id}`);
    assert.equal('/' + approved.plate.replace(/^public\//, ''), plate.plateUrl, plate.id);
    assert.ok(approved.look.length > 20, `${plate.id} needs the look line`);
    assert.ok(plate.note.length > 20, `${plate.id} needs a note`);
    assert.ok(plate.light.length > 5, `${plate.id} needs its one hot element — rule §22`);
    assert.ok(approved.file.endsWith('_848.png'), `${plate.id} must be keyed from an 848 render`);
  }
  assert.equal(APPROVED.day, 8);
  assert.equal(Object.keys(APPROVED.stages).length, 6);
});

test('s4 carries the gold frame of the day and s5 closes it with the legs to the lens', () => {
  // Пользователь потребовал (s21z41), чтобы s4 был золотом. Финальный s5 утверждён в s21z77:
  // она лежит в кресле, ноги вытянуты прямо в объектив, ближняя ступня крупнее второй (§112, §113).
  assert.equal(getDay8Gold().id, 's4');
  assert.equal(DAY8_PLATES.filter(p => p.gold).length, 1);
  assert.equal(getDay8PlateById('s5')?.gold, false);
  assert.match(getDay8PlateById('s5')!.note, /объектив/i);
  assert.match(getDay8PlateById('s5')!.light, /ступня/i);
});

test('day 8 never claims a hood it lost at s4', () => {
  // На s4 капюшон опущен: две уха лежат вдоль шеи, это принято пользователем (s21z57, выбор D).
  // Реестр не должен обещать поднятый капюшон там, где его нет.
  assert.match(getDay8PlateById('s1')!.wardrobe, /hood_up/);
  assert.doesNotMatch(getDay8PlateById('s4')!.wardrobe, /hood/);
  assert.doesNotMatch(getDay8PlateById('s5')!.wardrobe, /hood/);
});
