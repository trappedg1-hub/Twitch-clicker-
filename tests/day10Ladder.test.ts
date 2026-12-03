import assert from 'node:assert/strict';
import test from 'node:test';
import {
  DAY10_BADGE,
  DAY10_COMPOSURE_BANDS,
  DAY10_FINALE_SUBS,
  DAY10_OPENING_SUBS,
  DAY10_SHORT_STEP_LABELS,
  DAY10_SUB_GOAL_STAGES,
  day10Composure,
} from '../src/domain/day10Ladder.ts';

/**
 * Day 10 is authored logic-first.
 *
 * The art for the day is blocked behind the generator, so the only thing this file can promise is
 * the shape of the day: six stages, targets that only ever go up, and — the point of the whole day —
 * a finale where she has nothing to say to chat. Those are contracts, not opinions, and they are
 * cheap to keep honest while the plates are still being drawn.
 */

test('day 10 opens where day 9 closed and ends higher', () => {
  assert.equal(DAY10_OPENING_SUBS, 132000, 'day 10 continues from the day-9 finale');
  assert.equal(DAY10_FINALE_SUBS, 172000);
  assert.deepEqual(
    DAY10_SUB_GOAL_STAGES.map((stage) => stage.subsRequired),
    [132000, 140000, 148000, 156000, 172000],
  );
  assert.equal(DAY10_SHORT_STEP_LABELS.length, 4, 'four steps inside a five-stage day');
});

test('every stage of day 10 is playable: a plate, a description, chat to answer, a line to say', () => {
  // The engine gives every day five stages (`SubGoalStageIndex`), so a sixth would never render.
  assert.equal(DAY10_SUB_GOAL_STAGES.length, 5, 's0 is the anniversary opening, s5 the finale');
  DAY10_SUB_GOAL_STAGES.forEach((stage, index) => {
    assert.equal(stage.stage, index, 'stages are numbered in order');
    assert.match(stage.plateUrl, /^\/art\/heroine_t10_s[0-5]\.webp$/, `stage ${index} plate`);
    assert.ok(stage.plateUrl.includes(`_s${stage.stage === 4 ? 5 : stage.stage}.`), `stage ${index} points at its own plate`);
    assert.ok(stage.storyDesc.length > 120, `s${index} describes the frame`);
    assert.ok(stage.outfitName.length > 40, `s${index} names the wardrobe`);
    assert.ok(stage.chatCascade.length >= 3, `s${index} has a chat worth reading`);
    assert.ok(stage.incomeMultiplier >= 1, `s${index} pays at least the base rate`);
  });
});

test('the finale is silence: no replies to chat, and nobody quietly added a joke back', () => {
  const finale = DAY10_SUB_GOAL_STAGES.at(-1)!;
  assert.equal(finale.shyApproachLines.length, 0, 'the whole point: she stops answering');
  assert.equal(finale.unlockLine, '');
  assert.ok(
    finale.storyDesc.includes('не разговаривает'),
    'the description has to carry the beat the empty array encodes',
  );
  // Every earlier stage still talks, so the silence is a change and not a gap.
  for (const stage of DAY10_SUB_GOAL_STAGES.slice(0, -1)) {
    assert.ok(stage.shyApproachLines.length >= 3, `s${stage.stage} still speaks`);
  }
});

test('composure falls as the room fills, and the bands are ordered', () => {
  const mins = DAY10_COMPOSURE_BANDS.map((band) => band.minViewers);
  assert.deepEqual(mins, [...mins].sort((a, b) => a - b), 'bands are declared in order');

  assert.equal(day10Composure(0).key, 'holds');
  assert.equal(day10Composure(7999).key, 'holds');
  assert.equal(day10Composure(8000).key, 'rattled');
  assert.equal(day10Composure(13999).key, 'rattled');
  assert.equal(day10Composure(14000).key, 'drifting');
  assert.equal(day10Composure(19999).key, 'drifting');
  assert.equal(day10Composure(20000).key, 'gone');
  assert.equal(day10Composure(1_000_000).key, 'gone', 'a runaway room never comes back up');
});

test('the badge is a change of profession, not a day of the week', () => {
  assert.equal(DAY10_BADGE.short, '★ КАМ');
  assert.match(DAY10_BADGE.title, /юбилей/);
});
