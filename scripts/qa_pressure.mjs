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
await page.screenshot({ path: `${SHOTS}/ask.png` });

// 3. The window ends in an answer.
await page.waitForTimeout(3600);
const performed = await page.evaluate(() => ({
  debug: window.__qaScene.pressureDebug(),
  balance: window.__qaScene.getState().balance,
  speech: document.getElementById('speech-text')?.textContent ?? '',
  chip: document.getElementById('chat-dare')?.hidden,
}));
if (performed.debug.last?.outcome !== 'performs') {
  problems.push(`the strong answer was "${performed.debug.last?.outcome}" instead of performs`);
}
if (performed.speech.trim().length < 10) problems.push('she performed and said nothing');
if (performed.debug.wish !== null) problems.push('the ask never closed');
if (performed.chip !== true) problems.push('the chip stayed on screen after the answer');
if (performed.debug.value > 0.05) problems.push(`the room did not spend its pressure (${performed.debug.value})`);
if (!(performed.balance > bankBefore)) problems.push('a performance paid nothing');
// The clip is the point of the loop: it lands half a second after the answer. Counted in the app,
// not read off the DOM — the chat evicts rows, and a row that was pushed and then evicted is still a
// clip the player saw.
await page.waitForTimeout(900);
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

const summary = await readMeter();
console.log(
  `meter  full → chip "${asked.kicker}" on ${asked.hint ? '…' : 'nothing'}  ` +
    `answers performed ${summary.debug.performed} shy ${summary.debug.shy} refused ${summary.debug.refused} ` +
    `of ${summary.debug.asked}  balance ${bankBefore} → ${performed.balance}`,
);
await page.screenshot({ path: `${SHOTS}/after.png` });

await context.close();
await browser.close();

if (problems.length) {
  console.error(`\n${problems.length} problem(s):`);
  for (const problem of problems) console.error(`  - ${problem}`);
  process.exit(1);
}
console.log(`\nok — screenshots in ${SHOTS}`);
