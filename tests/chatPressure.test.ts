import assert from 'node:assert/strict';
import test from 'node:test';

import {
  PRESSURE,
  WISHES,
  WISH_CLIP_TITLES,
  WISH_LINES,
  WISH_WINDOW_MS,
  initialPressure,
  nextAskGapMs,
  nextCarry,
  nextResistance,
  pickWish,
  pressureDecay,
  pressureLevel,
  pressureReady,
  pressureTap,
  resolveWish,
  startResistance,
  wishPayoff,
  type PressureState,
  type WishKind,
  type WishOutcome,
} from '../src/domain/chatPressure.ts';
import { IDLE_BEATS } from '../src/heroine/reactionDirector.ts';

/** Feed the meter `n` taps at a steady hype, which is what the player does anyway. */
const taps = (n: number, hype = 0, from = initialPressure(50)): PressureState => {
  let s = from;
  for (let i = 0; i < n; i += 1) s = pressureTap(s, hype);
  return s;
};

test('taps fill the meter, and a hot room fills it faster', () => {
  const cold = taps(25);
  assert.ok(cold.value > 0.95, `25 cold taps should just about fill it, got ${cold.value}`);
  const hot = taps(16, 1);
  assert.ok(hot.value >= 1, `16 taps in a hot room should be enough, got ${hot.value}`);
  // One tap is never worth the whole ask: the loop has to be fed.
  assert.ok(taps(1).value < 0.06);
  // The headline number in the doc-comment is the real one.
  assert.equal(PRESSURE.perTap, 0.04);
});

test('the room cools while nobody feeds it, and never below empty', () => {
  const full = { value: 1, carry: 0, resistance: 0.5 };
  const half = pressureDecay(full, 25000);
  assert.ok(Math.abs(half.value - 0.5) < 1e-9, `25 s should halve it, got ${half.value}`);
  // 50 s of stillness is the documented empty, and a long absence cannot go negative.
  assert.equal(pressureDecay(full, 50000).value, 0);
  assert.equal(pressureDecay(full, 60 * 60 * 1000).value, 0);
  // Broken timers park instead of producing NaN, which would poison the meter forever.
  for (const bad of [Number.NaN, -1000, Number.POSITIVE_INFINITY]) {
    const value = pressureDecay(full, bad).value;
    assert.ok(Number.isFinite(value) && value >= 0 && value <= 1, `dt ${bad} → ${value}`);
  }
  // Nothing to cool: the same object comes back, so the frame loop allocates nothing at rest.
  const empty = { value: 0, carry: 0, resistance: 0.5 };
  assert.equal(pressureDecay(empty, 16), empty);
});

test('a refusal buys the room speed, agreement pays it back', () => {
  const base: PressureState = { value: 0, carry: 0, resistance: 0.5 };
  const angry = nextCarry(base.carry, 'refuses');
  assert.equal(angry, PRESSURE.carryStep);
  assert.ok(taps(10, 0, { ...base, carry: angry }).value > taps(10, 0, base).value * 1.3);
  // Two refusals double the fill rate, and the carry is capped instead of running away.
  let c = 0;
  for (let i = 0; i < 10; i += 1) c = nextCarry(c, 'refuses');
  assert.ok(c <= 1);
  // She gave in: the room cools by exactly what one refusal bought it.
  assert.equal(nextCarry(PRESSURE.carryStep, 'performs'), 0);
  assert.ok(nextCarry(0.5, 'performs') < 0.5);
});

test('three bands, because the meter needs a colour and a line', () => {
  assert.equal(pressureLevel({ value: 0, carry: 0, resistance: 0.5 }), 'quiet');
  assert.equal(pressureLevel({ value: 0.19, carry: 0, resistance: 0.5 }), 'quiet');
  assert.equal(pressureLevel({ value: 0.2, carry: 0, resistance: 0.5 }), 'warm');
  assert.equal(pressureLevel({ value: 0.6, carry: 0, resistance: 0.5 }), 'hot');
  assert.equal(pressureReady({ value: 0.99, carry: 0, resistance: 0.5 }), false);
  assert.equal(pressureReady({ value: 1, carry: 0, resistance: 0.5 }), true);
});

test('every push past her lowers the guard, and she is never fully unguarded', () => {
  // A shy girl starts with almost everything in place; a bold one with half of it already gone.
  assert.ok(startResistance(0) > 0.9);
  assert.ok(startResistance(100) < 0.6);
  assert.ok(startResistance(100) > 0.3, 'nobody starts a stream with nothing left to protect');
  assert.ok(startResistance(80) < startResistance(20));
  // A refusal wears her down, a half-answer wears her down less, performing puts a step back.
  assert.ok(nextResistance(0.8, 'refuses') < nextResistance(0.8, 'shy'));
  assert.ok(nextResistance(0.8, 'shy') < 0.8);
  assert.ok(nextResistance(0.8, 'performs') > 0.8);
  assert.equal(nextResistance(1, 'performs'), 1);
  assert.equal(nextResistance(0.05, 'refuses'), 0);
});

test('a shy girl refuses first and caves after the room keeps pushing', () => {
  const resolve = (resistance: number, boldness = 22, day = 1) =>
    resolveWish({ boldness, resistance, day, random: () => 0.5 });
  let guard = startResistance(22);
  assert.equal(resolve(guard), 'refuses');
  // Three refusals later she is still saying no, but the room is getting somewhere.
  const answers: WishOutcome[] = [];
  for (let i = 0; i < 6; i += 1) {
    const outcome = resolve(guard);
    answers.push(outcome);
    guard = nextResistance(guard, outcome);
  }
  assert.equal(answers[0], 'refuses');
  assert.ok(answers.includes('shy'), `she should half-agree at some point: ${answers.join(',')}`);
  assert.ok(answers.indexOf('shy') > 0, 'never on the first ask');
});

test('a bold girl on a late night performs, and the day has its own heat', () => {
  const early = resolveWish({ boldness: 92, resistance: startResistance(92), day: 1, random: () => 0.5 });
  assert.equal(early, 'performs');
  // The same girl, the same guard, a later day: never a colder answer.
  const order: WishOutcome[] = ['refuses', 'shy', 'performs'];
  for (let boldness = 0; boldness <= 100; boldness += 5) {
    const guard = startResistance(boldness);
    const d1 = order.indexOf(resolveWish({ boldness, resistance: guard, day: 1, random: () => 0.5 }));
    const d6 = order.indexOf(resolveWish({ boldness, resistance: guard, day: 6, random: () => 0.5 }));
    assert.ok(d6 >= d1, `boldness ${boldness}: day 6 answered colder than day 1`);
  }
  // And the answer is monotone in boldness, so a stronger heroine is never a shyer one.
  let last = -1;
  for (let boldness = 0; boldness <= 100; boldness += 5) {
    const idx = order.indexOf(
      resolveWish({ boldness, resistance: startResistance(boldness), day: 3, random: () => 0.5 }),
    );
    assert.ok(idx >= last, `boldness ${boldness} answered colder than a shier girl`);
    last = idx;
  }
});

test('the nudge is a nudge: it cannot flip a decisive moment', () => {
  // Right next to a threshold the two draws may differ; nowhere else may they.
  const band = (boldness: number, resistance: number, r: number) =>
    resolveWish({ boldness, resistance, day: 1, random: () => r });
  for (const [boldness, resistance] of [
    [95, 0.2],
    [10, 0.95],
    [60, 0.6],
  ] as const) {
    assert.equal(band(boldness, resistance, 0), band(boldness, resistance, 1));
  }
  // A broken rng parks in the middle instead of throwing or flipping to a coin toss.
  for (const bad of [Number.NaN, Number.POSITIVE_INFINITY, -5]) {
    const outcome = resolveWish({ boldness: 50, resistance: 0.5, day: 2, random: () => bad });
    assert.ok(['performs', 'shy', 'refuses'].includes(outcome));
  }
});

test('an answer pays what it is worth, and a no still heats the room', () => {
  const performs = wishPayoff('performs', 1);
  const shy = wishPayoff('shy', 1);
  const refuses = wishPayoff('refuses', 1);
  assert.ok(performs.balance > shy.balance);
  assert.equal(refuses.balance, 0);
  // Drama is content: a refusal moves the room even though nobody paid for it.
  assert.ok(refuses.hype > 0);
  assert.ok(performs.hype > shy.hype && shy.hype > refuses.hype);
  // Later days pay more, and a no makes the room ask again sooner.
  assert.ok(wishPayoff('performs', 6).balance > performs.balance);
  assert.ok(nextAskGapMs('refuses') < nextAskGapMs('shy'));
  assert.ok(nextAskGapMs('shy') < nextAskGapMs('performs'));
  assert.ok(WISH_WINDOW_MS >= 2500 && WISH_WINDOW_MS <= 5000, 'suspense, not a loading screen');
});

test('the chat only asks for what the day has shipped, and never the same twice', () => {
  const day1 = new Set<WishKind>();
  for (let i = 0; i < 200; i += 1) {
    const kind = pickWish(null, 70, 1, () => i / 200);
    day1.add(kind);
    assert.ok(WISHES[kind].fromDay === 1, `${kind} needs an outfit day 1 does not have`);
  }
  assert.ok(day1.size >= 3, 'day 1 still has enough to ask for');
  // Day 2 adds the strap, day 3 the camera; the gate is the whole point.
  const seen = new Set<WishKind>();
  for (let i = 0; i < 400; i += 1) seen.add(pickWish(null, 70, 6, () => i / 400));
  assert.ok(seen.has('strap') && seen.has('closer'), 'later days open the bolder asks');
  // A shy girl's chat leaves the camera alone.
  for (let i = 0; i < 200; i += 1) assert.notEqual(pickWish(null, 20, 6, () => i / 200), 'closer');
  // Never the previous one, unless it is the only one left.
  for (let i = 0; i < 200; i += 1) assert.notEqual(pickWish('turn', 70, 6, () => i / 200), 'turn');
  // A broken rng lands on the first wish instead of `undefined`.
  assert.ok((Object.keys(WISHES) as WishKind[]).includes(pickWish(null, 70, 6, () => Number.NaN)));
});

test('every wish asks for something the plates can actually do', () => {
  // The rule the dare system already follows: never ask for a beat no plate carries. The rigs are
  // built from `IDLE_BEATS`, so this is the check that keeps a new wish from being a HUD lie.
  const beats = new Set<string>(IDLE_BEATS);
  for (const wish of Object.values(WISHES)) {
    assert.ok(beats.has(wish.beat), `${wish.kind} asks for the beat "${wish.beat}", which no plate has`);
    for (const text of [wish.ask, wish.hint, wish.perform, wish.shy, wish.refuse]) {
      assert.ok(text.trim().length > 12, `${wish.kind} has a line too short to read: "${text}"`);
    }
    // Within the shipped register: a strap, a turn, a stretch — never a claim about skin.
    assert.ok(!/раздевай|голая|снимай/i.test(`${wish.ask} ${wish.hint} ${wish.perform}`));
  }
  // The verdicts exist for all three answers, and the clip line only for the one that earns it.
  for (const outcome of ['performs', 'shy', 'refuses'] as const) {
    assert.ok(WISH_LINES[outcome].length >= 3, `${outcome} needs a few voices`);
  }
  assert.ok(WISH_CLIP_TITLES.length >= 3);
});
