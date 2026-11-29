import assert from 'node:assert/strict';
import test from 'node:test';

import { GAZE_AT_LENS, GAZE_AWAY, HEAT_HOLD, holdAtCamera } from '../src/heroine/gaze.ts';

test('a warm heroine stops following the mouse and looks at you', () => {
  // Cold: the pointer wins, she is just tracking it.
  const cold = holdAtCamera({ x: -0.8, y: 0.4 }, 0);
  assert.deepEqual(cold, { x: -0.8, y: 0.4 });
  // Warm: her gaze is pulled toward the lens, but not all the way — the pointer still has weight.
  const warm = holdAtCamera({ x: -0.8, y: 0.4 }, (HEAT_HOLD.from + HEAT_HOLD.full) / 2);
  assert.ok(warm.x > -0.8 && warm.x < HEAT_HOLD.targetX, `x ${warm.x}`);
  // Hot: she is holding eye contact whatever the cursor does.
  const hot = holdAtCamera({ x: -0.8, y: 0.4 }, 1);
  assert.ok(Math.abs(hot.x - HEAT_HOLD.targetX) < 1e-9);
  assert.ok(Math.abs(hot.y - HEAT_HOLD.targetY) < 1e-9);
});

test('the hold has no corner in it', () => {
  // Smoothstep, sampled fine across the band: the move must scale with the sample size. A linear
  // ramp would pass any single-step threshold; what this catches is a *jump*, which does not shrink
  // when the samples get closer together.
  const step = 0.001;
  let worst = 0;
  let prev = holdAtCamera({ x: 1, y: 0 }, HEAT_HOLD.from);
  for (let h = HEAT_HOLD.from; h <= HEAT_HOLD.full; h += step) {
    const now = holdAtCamera({ x: 1, y: 0 }, h);
    worst = Math.max(worst, Math.abs(now.x - prev.x));
    prev = now;
  }
  assert.ok(worst < 0.004, `a ${worst.toFixed(4)} jump in 0.001 of heat — that is a corner`);
});

test('the named aims are the aims the scene actually wanted', () => {
  // `GAZE_AT_LENS` is the heat hold's own target, not a second copy of it: an eye contact that lands
  // somewhere else depending on whether it was summoned by blush or by the loop would read as two
  // different people. `GAZE_AWAY` has to be far enough off the lens to be legible as a refusal.
  assert.deepEqual(GAZE_AT_LENS, { x: HEAT_HOLD.targetX, y: HEAT_HOLD.targetY });
  assert.ok(GAZE_AWAY.x < -0.5, `away at ${GAZE_AWAY.x} still reads as looking at you`);
  for (const aim of [GAZE_AT_LENS, GAZE_AWAY]) {
    assert.ok(Math.abs(aim.x) <= 1 && Math.abs(aim.y) <= 1, `aim ${aim.x},${aim.y} is outside the pointer range`);
  }
});
