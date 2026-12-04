// QA: the chat's pressure, in a real browser, because every part of it is a thing you have to see.
//
// The domain rules are covered by `tests/chatPressure.test.ts` — the meter, her guard and the two
// payouts are pure and tested at node speed. What only a browser can answer:
//
//   1. Does the meter appear on the screen the player is looking at, and does it fill under taps?
//   2. Does a full meter actually turn into an ask — the chip, with the wish kicker, over her face?
//   3. Does the window end in an answer, with the chip gone, a line on screen and money (or heat)
//      moved in the direction the rules say?
//   4. Do all three answers run in the live graph — a refusal must not throw, and the clip must land
//      after a performance.
//
// The taps are real taps on her body: 30 of them would be a slow, flaky test, so the meter is set
// from outside and only the last tap is a pointer event. Everything after that is the real loop.
//
// Run with the dev server up: `node scripts/qa_pressure.mjs` (QA_BASE overrides, default 5174).
import chromium from '@sparticuz/chromium';
import { chromium as pwChromium } from 'playwright-core';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { brotliDecompressSync } from 'node:zlib';

const LIBS = '/tmp/al2023';
if (!existsSync(`${LIBS}/lib/libnss3.so`)) {
  const require = createRequire(import.meta.url);
  const packed = require.resolve('@sparticuz/chromium/bin/al2023.tar.br');
  const tar = '/tmp/al2023.tar';
  writeFileSync(tar, brotliDecompressSync(require('node:fs').readFileSync(packed)));
  mkdirSync(LIBS, { recursive: true });
  execFileSync('tar', ['-xf', tar, '-C', LIBS]);
}
process.env.LD_LIBRARY_PATH = `${LIBS}/lib:/tmp${process.env.LD_LIBRARY_PATH ? `:${process.env.LD_LIBRARY_PATH}` : ''}`;

const BASE = process.env.QA_BASE ?? 'http://localhost:5174';
const SHOTS = process.env.QA_PRESSURE_SHOTS ?? '/tmp/qa_pressure';
mkdirSync(SHOTS, { recursive: true });

const problems = [];

const browser = await pwChromium.launch({
  executablePath: await chromium.executablePath(),
  args: [...chromium.args, '--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'],
  headless: true,
});
const context = await browser.newContext({ viewport: { width: 1366, height: 820 } });
const page = await context.newPage();
page.on('pageerror', (error) => problems.push(`pageerror ${error.message}`));
await page.goto(`${BASE}/?qa`, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => Boolean(window.__qaScene && window.__sfx), { timeout: 40000 });
await page.waitForTimeout(900);

const readMeter = () =>
  page.evaluate(() => {
    const el = document.getElementById('chat-pressure');
    const fill = document.getElementById('chat-pressure-fill');
    return {
      hidden: el ? el.hidden : null,
      width: fill ? fill.style.width : null,
      hot: el ? el.classList.contains('hot') : null,
      warm: el ? el.classList.contains('warm') : null,
      debug: window.__qaScene.pressureDebug(),
    };
  });

const readChip = () =>
  page.evaluate(() => {
    const chip = document.getElementById('chat-dare');
    const kicker = document.querySelector('.chat-dare-kicker');
    return {
      hidden: chip ? chip.hidden : null,
      wish: chip ? chip.classList.contains('wish') : null,
      kicker: kicker ? kicker.textContent : null,
      hint: document.getElementById('chat-dare-hint')?.textContent ?? null,
      count: document.getElementById('chat-dare-count')?.textContent ?? null,
      // The chip is amber and not pink, and that is the only difference the player reads in the
      // corner of their eye — so it is checked as a colour, not by squinting at a screenshot.
      border: chip ? getComputedStyle(chip).borderLeftColor : null,
      kickerColor: kicker ? getComputedStyle(kicker).color : null,
    };
  });

// 1. The meter exists, starts empty and hidden, and fills under a pointer tap.
const initial = await readMeter();
if (initial.hidden !== true) problems.push('the meter was on screen before any pressure existed');

await page.mouse.click(683, 369); // the gesture that lets audio start
await page.mouse.click(683, 369); // a real tap on her, which is what feeds the meter
await page.waitForTimeout(120);
const afterTap = await readMeter();
if (!(afterTap.debug.value > 0)) problems.push(`a tap did not feed the meter (${afterTap.debug.value})`);
if (afterTap.hidden !== false) problems.push('the meter stayed hidden while it had pressure in it');
if (!afterTap.width || afterTap.width === '0%') problems.push(`the meter did not draw its fill (${afterTap.width})`);

// 2. A full meter is spent on the spot, by the last tap of it.
//
// The room is held off for the first twenty seconds of a session (the first ask should never be the
// first thing that happens), so the check waits for that gate instead of writing around it — the
// tap-to-ask path is the thing being tested, and a hook that skipped the gate would skip it too.
const gate = (await readMeter()).debug.nextAskInMs;
if (gate > 0) await page.waitForTimeout(gate + 250);
// Her answer is decided the moment the room asks, by how bold she is *and* how worn down her guard
// is, so both are set first. A shy girl at the top of her guard cannot be forced into a performance
// by a hook — that is the rule, not a limitation, so the bold one is set up on purpose.
await page.evaluate(() => window.__qaScene.setBoldness(92));
await page.evaluate(() => window.__qaScene.setResistance(0.02));
await page.evaluate(() => window.__qaScene.stokePressure(1));
const bankBefore = await page.evaluate(() => window.__qaScene.getState().balance);
await page.mouse.click(683, 369);
await page.waitForTimeout(150);
const asked = await readChip();
if (!asked.hidden) {
  // Expected: the chip is up, amber, and it is not the chat handing the player a task.
  if (asked.wish !== true) problems.push('the ask chip was not marked as a wish');
  if (asked.kicker !== 'ЧАТ ДАВИТ') problems.push(`the ask kicker said "${asked.kicker}"`);
  if (asked.border !== 'rgb(255, 176, 77)') problems.push(`the wish chip is not amber (${asked.border})`);
  if (asked.kickerColor !== 'rgb(255, 196, 107)') {
    problems.push(`the wish kicker is not amber (${asked.kickerColor})`);
  }
} else {
  problems.push('a full meter did not turn into an ask');
}

// The answer is a clock away, so it is sampled rather than waited for: the close-up is 2.3 seconds
// and a single read after the fact would catch the frame back at rest and prove nothing. Sampling
// starts here, not after a screenshot — a screenshot of this stage takes seconds on a software
// renderer, which is longer than the whole beat.
const performed = await page.evaluate(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  let peakEmphasis = 0;
  // Eye contact is sampled on the same clock as the lean: the claim is that during the close-up she
  // looks at the lens, and a single read after the fact proves nothing about a 2.3 s beat.
  let lensFrames = 0;
  let awayFrames = 0;
  let samples = 0;
  // The invariant is about one instant, not an average: at the peak of the close-up she is looking at
  // the lens. The aim is recorded at the sample with the strongest lean, which is frame-rate proof.
  let peakAim = null;
  // Every sample, kept only so that a failure can show the shape of the beat instead of one number. A close-up
  // that peaked without eye contact is a story about timing, and the story needs the neighbouring samples.
  const series = [];
  // Sampling is driven by the answer itself, not by a fixed count: on a software renderer a frame can
  // take longer than the beat it is being sampled for, so the loop follows `performed` and keeps
  // watching for 2.5 s after it — the length of the close-up — instead of assuming a frame rate.
  const before = window.__qaScene.pressureDebug().performed;
  let sinceAnswer = -1;
  let aimAtAnswer = null;
  for (let i = 0; i < 120; i += 1) {
    samples += 1;
    const frame = window.__qaScene.cameraDebug();
    const aim = window.__qaScene.gazeAimDebug();
    if (frame.emphasis >= peakEmphasis) {
      peakEmphasis = frame.emphasis;
      peakAim = aim ? { x: aim.x, y: aim.y } : null;
    }
    const force = window.__qaScene.gazeForceDebug();
    const counters = window.__qaScene.gazeCountersDebug();
    series.push({
      t: samples * 100,
      e: Number(frame.emphasis.toFixed(4)),
      aim: aim ? `${aim.x.toFixed(2)},${aim.y.toFixed(2)}` : 'null',
      force: force ? `${force.x.toFixed(2)},${force.y.toFixed(2)} (${force.leftMs}ms left)` : 'none',
      frames: counters.frames,
      forced: counters.forcedFrames,
    });
    if (aim && Math.abs(aim.x - 0.1) < 0.05 && Math.abs(aim.y + 0.05) < 0.05) lensFrames += 1;
    if (aim && aim.x < -0.5) awayFrames += 1;
    if (sinceAnswer < 0 && window.__qaScene.pressureDebug().performed > before) {
      sinceAnswer = 0;
      // The answer and the forced gaze are set in the same synchronous call, so this is the moment the claim can be
      // checked without waiting for a frame: ask the scene where she is looking right now.
      aimAtAnswer = window.__qaScene.applyGazeNow();
    }
    if (sinceAnswer >= 0) {
      sinceAnswer += 1;
      if (sinceAnswer > 25) break;
    }
    await sleep(100);
  }
  const settled = await (async () => {
    await sleep(1600);
    return window.__qaScene.cameraDebug();
  })();
  return {
    debug: window.__qaScene.pressureDebug(),
    balance: window.__qaScene.getState().balance,
    speech: document.getElementById('speech-text')?.textContent ?? '',
    chip: document.getElementById('chat-dare')?.hidden,
    peakEmphasis,
    peakAim,
    aimAtAnswer,
    samples,
    series,
    lensFrames,
    awayFrames,
    cam: settled,
    heat: window.__sfx.debugState().heat,
    hype: window.__qaScene.getState().hype,
  };
});
// A close-up is 1.6 % of the fitted scale at its peak, and it must actually be reached.
if (!(performed.peakEmphasis > 0.012)) {
  problems.push(`the performance got no close-up (peak emphasis ${performed.peakEmphasis.toFixed(4)})`);
}
// Eye contact, not a zoom on someone watching the cursor.
//
// The gate is the on-demand verdict taken at the answer, not the sampled series: under SwiftShader this page renders
// at well under one frame a second, so a 2.3 s close-up can pass with no frame in it at all, and a test that
// sampled frames would be testing the machine. `applyGazeNow` runs the gaze decision synchronously — the same code
// the frame loop runs — so the claim "she looked at the lens when she did it" is checked, and the samples below are
// printed as evidence rather than scored.
const atLens = (aim) => aim && Math.abs(aim.x - 0.1) < 0.06 && Math.abs(aim.y + 0.05) < 0.06;
if (!atLens(performed.aimAtAnswer)) {
  const peakIndex = performed.series.reduce((best, row, i) => (row.e >= performed.series[best].e ? i : best), 0);
  const window = performed.series.slice(Math.max(0, peakIndex - 6), peakIndex + 7);
  problems.push(
    `at the answer she was looking at ${performed.aimAtAnswer ? `${performed.aimAtAnswer.x},${performed.aimAtAnswer.y}` : 'nothing'}\n` +
      window
        .map(
          (row) =>
            `      ${row.t}ms  emphasis ${row.e}  aim ${row.aim}  force ${row.force}  ` +
            `frames ${row.frames}  forced ${row.forced}`,
        )
        .join('\n'),
  );
}
if (performed.debug.last?.outcome !== 'performs') {
  problems.push(`the strong answer was "${performed.debug.last?.outcome}" instead of performs`);
}
if (performed.speech.trim().length < 10) problems.push('she performed and said nothing');
if (performed.debug.wish !== null) problems.push('the ask never closed');
if (performed.chip !== true) problems.push('the chip stayed on screen after the answer');
if (performed.debug.value > 0.05) problems.push(`the room did not spend its pressure (${performed.debug.value})`);
if (!(performed.balance > bankBefore)) problems.push('a performance paid nothing');
// And it has to let go: the answer is a moment, not a new framing.
if (performed.cam.emphasis > 0.0005) {
  problems.push(`the camera stayed in the close-up (${performed.cam.emphasis.toFixed(4)})`);
}
// Heat reaches the room's breath: the mix reads the same hype the HUD does.
if (Math.abs(performed.heat - performed.hype / 100) > 0.02) {
  problems.push(`the room is at heat ${performed.heat} while the stream is at ${performed.hype}`);
}
await page.screenshot({ path: `${SHOTS}/after.png` });

// The clip is the point of the loop: it lands half a second after the answer. Counted in the app,
// not read off the DOM — the chat evicts rows, and a row that was pushed and then evicted is still a
// clip the player saw.
const clips = (await page.evaluate(() => window.__qaScene.pressureDebug())).clips;
if (!(clips > 0)) problems.push('a performance did not get its clip line');

// 4. A refusal: same loop, opposite answer, and it has to be content rather than an error. This one
// asks directly — the room has its own cooldown after a performance and the refusal path does not
// depend on it.
// The shy end of the same girl: nothing bold to lean on and her guard all the way up.
await page.evaluate(() => {
  window.__qaScene.setBoldness(8);
  window.__qaScene.setResistance(1);
  window.__qaScene.askWishNow();
});
await page.waitForTimeout(3900);
const refused = await page.evaluate(() => ({
  debug: window.__qaScene.pressureDebug(),
  speech: document.getElementById('speech-text')?.textContent ?? '',
}));
if (refused.debug.last?.outcome !== 'refuses') {
  problems.push(`a fully guarded girl answered "${refused.debug.last?.outcome}" instead of refusing`);
}
if (refused.speech.trim().length < 10) problems.push('she refused and said nothing');
if (!(refused.debug.carry > 0)) problems.push('a refusal did not make the room angrier');

// 5. A player who asked for no motion is not leaned at. The lean still *runs* — the game keeps its
// own clock — but the pose is a still frame, which is a promise rather than a preference.
await page.emulateMedia({ reducedMotion: 'reduce' });
await page.evaluate(() => {
  window.__qaScene.setBoldness(92);
  window.__qaScene.setResistance(0.02);
  window.__qaScene.askWishNow();
});
await page.waitForTimeout(4200);
const reduced = await page.evaluate(() => window.__qaScene.cameraDebug());
if (reduced.reduced !== true) problems.push('reduced motion was not picked up by the camera');
if (reduced.zoom !== 0 || reduced.x !== 0 || reduced.y !== 0) {
  problems.push(`the frame moved for a player who asked it not to (${reduced.zoom})`);
}
await page.emulateMedia({ reducedMotion: 'no-preference' });

const summary = await readMeter();
console.log(
  `meter  full → chip "${asked.kicker}" on ${asked.hint ? '…' : 'nothing'}  ` +
    `answers performed ${summary.debug.performed} shy ${summary.debug.shy} refused ${summary.debug.refused} ` +
    `of ${summary.debug.asked}  balance ${bankBefore} → ${performed.balance}  ` +
    `gaze at answer ${performed.aimAtAnswer ? `${performed.aimAtAnswer.x.toFixed(2)},${performed.aimAtAnswer.y.toFixed(2)}` : 'null'} ` +
    `(sampled lens ${performed.lensFrames}/${performed.samples}, frames in the beat ${performed.series.at(-1)?.forced ?? 0})`,
);
await context.close();
await browser.close();

if (problems.length) {
  console.error(`\n${problems.length} problem(s):`);
  for (const problem of problems) console.error(`  - ${problem}`);
  process.exit(1);
}
console.log(`\nok — screenshots in ${SHOTS}`);
