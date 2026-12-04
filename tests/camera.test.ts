import assert from 'node:assert/strict';
import test from 'node:test';

import {
  CAMERA,
  CAMERA_EMPHASIS,
  cameraDrift,
  cameraPose,
  emphasisDuration,
  emphasisEnvelope,
  punchAdd,
  punchDecay,
} from '../src/heroine/camera.ts';

test('the camera drifts, but never further than the budget', () => {
  let maxX = 0;
  let maxY = 0;
  for (let t = 0; t < 600; t += 0.05) {
    const d = cameraDrift(t);
    maxX = Math.max(maxX, Math.abs(d.x));
    maxY = Math.max(maxY, Math.abs(d.y));
  }
  // Zero at t=0, and the sum of the two legs never exceeds the stated budget.
  assert.deepEqual(cameraDrift(0), { x: 0, y: 0 });
  assert.ok(maxX <= CAMERA.driftX + 1e-9, `x drift ${maxX.toFixed(2)}`);
  assert.ok(maxY <= CAMERA.driftY + 1e-9, `y drift ${maxY.toFixed(2)}`);
  // ...and it actually moves: a drift under half a pixel is a still frame with extra code.
  assert.ok(maxX > CAMERA.driftX * 0.6, `x drift ${maxX.toFixed(2)} is too small to see`);
});

test('the drift does not repeat inside a stream', () => {
  // Two incommensurate legs beat into a visible figure-eight; the third breaks it. Sampled at the
  // start and 20 minutes in, the frame must not be in the same place.
  const a = cameraDrift(1.0);
  const b = cameraDrift(1.0 + 1200);
  assert.ok(Math.hypot(a.x - b.x, a.y - b.y) > 0.5, 'the frame came back to the same spot');
});

test('a punch pushes in and comes back', () => {
  let punch = punchAdd(0, CAMERA.tapPunch);
  assert.ok(Math.abs(punch - CAMERA.tapPunch) < 1e-12);
  let at = 0;
  while (punch > CAMERA.tapPunch * 0.02 && at < 10) {
    punch = punchDecay(punch, 1 / 60);
    at += 1 / 60;
  }
  // Under a second: an event, not a change of framing.
  assert.ok(at < 1.6, `the punch took ${at.toFixed(2)} s to come back`);
  assert.ok(at > 0.3, `the punch vanished in ${at.toFixed(2)} s`);
});

test('hammering the tap cannot fly the camera', () => {
  let punch = 0;
  for (let i = 0; i < 200; i += 1) punch = punchAdd(punch, CAMERA.donationPunch);
  assert.equal(punch, CAMERA.maxPunch);
  const pose = cameraPose(12, punch);
  assert.ok(Math.abs(pose.zoom) <= CAMERA.maxPunch + 1e-9);
});

test('a stalled frame cannot teleport it', () => {
  const punch = CAMERA.maxPunch;
  // A tab that was asleep for a second wakes up with one huge dt: it must not overshoot.
  const after = punchDecay(punch, 30);
  assert.ok(after >= 0 && after <= punch);
});

test('reduced motion is a still frame, not a small one', () => {
  assert.deepEqual(cameraPose(123.4, CAMERA.maxPunch, true), { x: 0, y: 0, zoom: 0 });
  const moving = cameraPose(3.7, 0, false);
  assert.ok(Math.abs(moving.zoom) > 0, 'the breathing push is missing');
});

test('a close-up is a lean, a hold and a release — not an impulse', () => {
  const shape = CAMERA_EMPHASIS.closeUp;
  const total = emphasisDuration(shape);
  assert.ok(Math.abs(total - (shape.attack + shape.hold + shape.release)) < 1e-9);
  // Nothing before it starts, nothing after it ends: a stale lean must not be able to pin the frame.
  assert.equal(emphasisEnvelope(0, shape), 0);
  assert.equal(emphasisEnvelope(-1, shape), 0);
  assert.equal(emphasisEnvelope(total, shape), 0);
  assert.equal(emphasisEnvelope(total + 10, shape), 0);
  // It arrives at full depth, and stays there for the whole hold.
  assert.ok(emphasisEnvelope(shape.attack, shape) > 0.99);
  assert.ok(emphasisEnvelope(shape.attack + shape.hold * 0.5, shape) > 0.99);
  // ...and it grabs faster than it lets go, which is how a camera operator behaves.
  const grabbed = shape.attack;
  const letGo = shape.release;
  assert.ok(letGo > grabbed, 'the release is slower than the attack');
  // Halfway through a smoothstep attack the value is the smoothstep, not the linear ramp.
  assert.ok(Math.abs(emphasisEnvelope(shape.attack / 2, shape) - 0.5) < 1e-9);
  // Broken input parks at zero rather than throwing or returning NaN into a transform.
  for (const bad of [Number.NaN, Number.POSITIVE_INFINITY, -Number.POSITIVE_INFINITY]) {
    assert.equal(emphasisEnvelope(bad, shape), 0);
  }
});

test('the lean is small, capped, and the shy one is smaller than the sure one', () => {
  const { closeUp, halfAgreed, asking } = CAMERA_EMPHASIS;
  // The cap on the frame is the rule both the punch and the lean obey.
  for (const shape of [closeUp, halfAgreed, asking]) {
    assert.ok(shape.depth > 0 && shape.depth <= CAMERA.maxPunch, `${shape.depth} is outside the cap`);
  }
  // The order of the three moves is the order of the feelings: the ask is a hint, a half-yes is a
  // nearly, the close-up is the whole thing.
  assert.ok(asking.depth < halfAgreed.depth);
  assert.ok(halfAgreed.depth < closeUp.depth);
  assert.ok(emphasisDuration(asking) > emphasisDuration(closeUp));
  assert.ok(emphasisDuration(halfAgreed) < emphasisDuration(closeUp));
  // A half-yes has no hold: it never gets to stay.
  assert.equal(halfAgreed.hold, 0);
  // And the whole lean, added to a full punch, still cannot fly the camera past the cap.
  const pos = cameraPose(3, CAMERA.maxPunch + closeUp.depth);
  assert.ok(Math.abs(pos.zoom) <= CAMERA.maxPunch + 1e-9);
});
