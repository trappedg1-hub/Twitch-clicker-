/**
 * Days 8 and 9, end to end on the data side.
 *
 * The art is approved and the ladders are written; what this test pins down is the WIRING, the part that is
 * invisible in a screenshot:
 *
 *   1. the wardrobe table really has an outfit for both days, and it changes the way the plates change
 *      (Day 8 slides down one stage at a time, Day 9 never moves a garment at all);
 *   2. every line the game can say on those days survives the guard — her unlock lines, the shy approach
 *      lines, the idle pools, the tape reactions, the costume safe lines. A line that describes a hoodie at a
 *      stage where the jersey is at her hips is the exact failure the guard exists for;
 *   3. the engine's own gates: Day 8 opens off the Day-6 finale, Day 9 off the Day-8 one, and a save written
 *      on either day loads back as that day instead of falling to Day 1.
 */
import assert from 'node:assert/strict';
import test from 'node:test';

import {
  DAY8_IDLE_BY_STAGE,
  DAY8_OPENING_LINE,
  DAY8_STAGE_ZONE_LINES,
  DAY9_IDLE_BY_STAGE,
  DAY9_OPENING_LINE,
  DAY9_STAGE_ZONE_LINES,
  getStreamTitle,
  pickIdleTeaseLine,
  pickStageTapLine,
} from '../src/domain/dialogue.ts';
import { getDayBadge, getStoryChapter } from '../src/domain/progression.ts';
import {
  AMBIENT_DAY8,
  AMBIENT_DAY8_BY_STAGE,
  AMBIENT_DAY9,
  AMBIENT_DAY9_BY_STAGE,
  DONATION_TTS_LINES_DAY8,
  DONATION_TTS_LINES_DAY9,
  ZONE_CHAT_REACTIONS_DAY8,
  ZONE_CHAT_REACTIONS_DAY9,
} from '../src/chat/day89Chat.ts';
import { contradictsWardrobe, getWardrobe } from '../src/domain/costume/index.ts';
import { COSTUMES } from '../src/domain/costume/costumes.ts';
import {
  DAY8_FINALE_SUBS,
  DAY8_OPENING_SUBS,
  DAY8_STEP_LABELS,
  DAY8_SUB_GOAL_STAGES,
} from '../src/domain/day8Ladder.ts';
import {
  DAY9_FINALE_SUBS,
  DAY9_OPENING_SUBS,
  DAY9_STEP_LABELS,
  DAY9_SUB_GOAL_STAGES,
} from '../src/domain/day9Ladder.ts';
import {
  createInitialState,
  deserializeState,
  isDay6FinaleReached,
  isDay8FinaleReached,
  isDay9FinaleReached,
  serializeState,
  startDay6,
  startDay8,
  startDay9,
} from '../src/domain/engine.ts';
import type { GameState, SubGoalStageIndex, TapZoneId } from '../src/domain/types.ts';

const STAGES: SubGoalStageIndex[] = [0, 1, 2, 3, 4];
const ZONES: TapZoneId[] = ['head', 'chest', 'belly', 'legs', 'feet'];

test('the wardrobe table has an outfit for both new days, and it moves with the plates', () => {
  // Day 8 opens shut (jersey on, chest covered) and ends with the jersey off her shoulders and the lace open.
  const day8 = STAGES.map((s) => getWardrobe(8, s));
  assert.deepEqual(day8.map((w) => w.day), [8, 8, 8, 8, 8]);
  assert.equal(day8[0]!.hoodie, 'on');
  assert.equal(day8[0]!.midriff, false);
  assert.equal(day8[0]!.top, 'underHoodie');
  assert.equal(day8[1]!.top, 'bra');
  assert.equal(day8[1]!.midriff, true);
  assert.equal(day8[4]!.hoodie, 'off');
  // Bare feet on every frame, which is what lets the copy talk about soles and toes at all.
  for (const w of day8) assert.equal(w.socks, 'gone', 'day 8 is barefoot on every plate');

  // Day 9's wardrobe does not move: the day is a pose ladder, exactly like Day 5's.
  const day9 = STAGES.map((s) => getWardrobe(9, s));
  assert.deepEqual(day9.map((w) => w.day), [9, 9, 9, 9, 9]);
  assert.equal(new Set(day9.map((w) => `${w.hoodie}|${w.top}|${w.midriff}|${w.socks}|${w.footwear}`)).size, 1);
  assert.equal(day9[0]!.footwear, 'none');
  assert.equal(day9[0]!.socks, 'gone', 'the office day is barefoot, which is the whole joke');
});

test('the two ladders are five plates each, and every plate is a file the game ships', () => {
  for (const [name, stages, labels] of [
    ['day 8', DAY8_SUB_GOAL_STAGES, DAY8_STEP_LABELS],
    ['day 9', DAY9_SUB_GOAL_STAGES, DAY9_STEP_LABELS],
  ] as const) {
    assert.equal(stages.length, 5, `${name}: five stages`);
    assert.deepEqual(stages.map((s) => s.stage), STAGES, `${name}: stages 0..4 in order`);
    assert.equal(stages[0]!.subsRequired, name === 'day 8' ? DAY8_OPENING_SUBS : DAY9_OPENING_SUBS);
    assert.equal(stages[4]!.subsRequired, name === 'day 8' ? DAY8_FINALE_SUBS : DAY9_FINALE_SUBS);
    // The step labels name the four steps AFTER the opener, because the opener is the day card's job.
    assert.equal(labels.length, 4, `${name}: four labelled steps`);
    for (const [i, stage] of stages.entries()) {
      assert.match(stage.plateUrl, new RegExp(`/art/heroine_t${name === 'day 8' ? 8 : 9}_s${i + 1}\\.webp$`));
      assert.ok(stage.storyDesc.length > 120, `${name} stage ${i}: the story panel needs a real paragraph`);
      assert.ok(stage.chatCascade.length >= 2, `${name} stage ${i}: the chat needs a cascade`);
    }
  }
});

test('every line the two days can say survives the guard', () => {
  const check = (day: 8 | 9, stage: SubGoalStageIndex, line: string, where: string) => {
    const wardrobe = getWardrobe(day, stage);
    const verdict = contradictsWardrobe(line, wardrobe);
    assert.equal(verdict, null, `day ${day} stage ${stage} (${where}): «${line}» — ${verdict}`);
  };

  for (const [day, stages, idle, zones, opening] of [
    [8, DAY8_SUB_GOAL_STAGES, DAY8_IDLE_BY_STAGE, DAY8_STAGE_ZONE_LINES, DAY8_OPENING_LINE],
    [9, DAY9_SUB_GOAL_STAGES, DAY9_IDLE_BY_STAGE, DAY9_STAGE_ZONE_LINES, DAY9_OPENING_LINE],
  ] as const) {
    check(day, 0, opening, 'opening line');
    for (const stage of stages) {
      const s = stage.stage;
      check(day, s, stage.unlockLine || 'День начинается.', 'unlock');
      for (const line of stage.shyApproachLines) check(day, s, line, 'shy approach');
      for (const line of idle[s]) check(day, s, line, 'idle');
      for (const [author, cascade] of stage.chatCascade.entries()) {
        // The chat is judged too: a viewer narrating a garment that is not on the plate is the same lie.
        check(day, s, cascade.text, `chat cascade ${author}`);
      }
      for (const zone of ZONES) {
        for (const line of zones[s][zone] ?? []) check(day, s, line, `zone ${zone}`);
        check(day, s, pickStageTapLine(zone, 7, s, day), `tap ${zone}`);
        check(day, s, pickIdleTeaseLine(s, 3, day), 'idle tease');
      }
    }
    // The costume's own safe lines are what the guard falls back to when a line is refused — so they have to
    // pass the guard in the first place, or the fallback is the same lie in a quieter voice.
    const costume = COSTUMES.find((c) => c.day === day);
    assert.ok(costume, `day ${day} has no costume in the registry`);
    for (const [stage, pool] of costume.safeLines.entries()) {
      for (const line of pool) check(day, stage as SubGoalStageIndex, line, 'costume safe line');
    }
    // Zone lines only exist for a partial set of zones on purpose; the day-wide idle pool covers the rest.
    assert.ok(Object.keys(zones).length >= 5);
  }
});

test('the chat pools for the two days survive the same guard', () => {
  // A tap burst is not filtered at runtime (unlike the ambient pool), so a viewer line that describes a
  // garment she is not wearing would reach the screen as written. This is the only place it can be caught.
  for (const [day, byStage, dayWide, zones, donations] of [
    [8, AMBIENT_DAY8_BY_STAGE, AMBIENT_DAY8, ZONE_CHAT_REACTIONS_DAY8, DONATION_TTS_LINES_DAY8],
    [9, AMBIENT_DAY9_BY_STAGE, AMBIENT_DAY9, ZONE_CHAT_REACTIONS_DAY9, DONATION_TTS_LINES_DAY9],
  ] as const) {
    for (const stage of STAGES) {
      const wardrobe = getWardrobe(day, stage);
      for (const line of [...byStage[stage], ...dayWide]) {
        assert.equal(contradictsWardrobe(line, wardrobe), null, `day ${day} stage ${stage}: «${line}»`);
      }
      for (const zone of ZONES) {
        for (const line of zones[zone]) {
          assert.equal(contradictsWardrobe(line, wardrobe, zone), null, `day ${day} stage ${stage} ${zone}: «${line}»`);
        }
      }
    }
    for (const line of donations) {
      assert.equal(contradictsWardrobe(line, getWardrobe(day, 0)), null, `day ${day} donation: «${line}»`);
    }
  }
});

test('the title and the diary chapter follow the day', () => {
  for (const day of [8, 9] as const) {
    for (const stage of STAGES) {
      const title = getStreamTitle(stage, 0, day);
      // Only the opener names the day (same shape as Days 5-6: the HUD carries the day, the title the mood).
      if (stage === 0) assert.match(title, new RegExp(`День ${day}`), `day ${day} opener: ${title}`);
      assert.match(title, /SUB GOAL/, `day ${day} stage ${stage}: ${title}`);
      const chapter = getStoryChapter(90, day);
      assert.match(chapter.badgeTitle, new RegExp(`День ${day}`));
    }
  }
  assert.match(getStoryChapter(0, 8).badgeTitle, /День 8/);
  assert.match(getStoryChapter(0, 9).badgeTitle, /День 9/);
});

test('the HUD badge names the right day, once per day', () => {
  // The badge used to be a ternary chain inside the UI, and adding Day 9 there produced two `=== 5` branches:
  // Day 5 read "День 9" and Day 9 fell through to "День 1". This is that bug, pinned.
  const badges = [1, 2, 3, 4, 5, 6, 8, 9].map(getDayBadge);
  assert.deepEqual(badges, [
    'День 1',
    'День 2 ★',
    'День 3 ★ ПРИЗРАК',
    'День 4 ★ ЙОГА',
    'День 5 ★ БИКИНИ',
    'День 6 ★ ДЕРЕВНЯ',
    'День 8 ★ КИГУРУМИ',
    'День 9 ★ ОФИС',
  ]);
  assert.equal(new Set(badges).size, badges.length, 'two days share a badge');
  // There is no seventh stream, and an unknown day must not borrow someone else's name.
  assert.equal(getDayBadge(7), 'День 1');
});

test('the engine opens 8 off 6 and 9 off 8, and refuses otherwise', () => {
  const oldWindow = globalThis.window;
  try {
    const force = (day8: boolean | undefined, day9: boolean | undefined) => {
      globalThis.window = {} as Window & typeof globalThis;
      const w = globalThis.window as unknown as {
        __day8Unlocked?: boolean;
        __day9Unlocked?: boolean;
        __day6Unlocked?: boolean;
      };
      if (day8 !== undefined) w.__day8Unlocked = day8;
      if (day9 !== undefined) w.__day9Unlocked = day9;
      // Day 6 is long shipped, so its art probe is not what this test is about.
      w.__day6Unlocked = true;
    };

    let state: GameState = { ...createInitialState(0), streamDay: 6, subscribers: 68000 };
    force(false, undefined);
    assert.equal(startDay8(state).ok, false, 'Day 8 must not open while its art is unprobed');

    force(true, undefined);
    assert.equal(isDay6FinaleReached(state), true);
    const opened8 = startDay8(state);
    assert.equal(opened8.ok, true);
    assert.equal(opened8.state.streamDay, 8);
    assert.equal(opened8.state.displayedSubStage, 0, 'the jersey opens at stage 0, not at the last plate');

    // Day 9 needs the Day-8 finale (100000), not the Day-6 one.
    assert.equal(isDay8FinaleReached({ ...opened8.state, subscribers: 99999 }), false);
    force(true, false);
    assert.equal(startDay9({ ...opened8.state, subscribers: 100000 }).ok, false, 'Day 9 needs its own probe');
    force(true, true);
    const opened9 = startDay9({ ...opened8.state, subscribers: 100000 });
    assert.equal(opened9.ok, true);
    assert.equal(opened9.state.streamDay, 9);
    assert.equal(isDay9FinaleReached({ ...opened9.state, subscribers: DAY9_FINALE_SUBS }), true);
    assert.equal(isDay9FinaleReached({ ...opened9.state, subscribers: DAY9_FINALE_SUBS - 1 }), false);

    // Day 6 is still a gate: a state that never closed the village day cannot jump to Day 8.
    state = { ...state, subscribers: 67999 };
    assert.equal(startDay8(state).ok, false);
    assert.equal(startDay6({ ...state, streamDay: 5, subscribers: 47000 }).ok, true, 'the old gates still work');
  } finally {
    globalThis.window = oldWindow;
  }
});

test('a save written on Day 8 or Day 9 loads back as that day', () => {
  for (const day of [8, 9] as const) {
    const state: GameState = {
      ...createInitialState(0),
      streamDay: day,
      subscribers: day === 8 ? 92000 : 124000,
      balance: 12345,
      boldness: 77,
    };
    const restored = deserializeState(serializeState(state), 1000);
    assert.equal(restored.streamDay, day, `day ${day} fell back to day ${restored.streamDay} on load`);
    assert.equal(restored.balance, 12345);
    assert.equal(restored.subscribers, day === 8 ? 92000 : 124000);
    // The ladder stage has to come back too, or the player reloads into the opening plate with the subs of
    // the finale and has to re-watch four unlocks.
    assert.equal(restored.unlockedSubStage, 3, `day ${day}: stage ${restored.unlockedSubStage}`);
  }
});
