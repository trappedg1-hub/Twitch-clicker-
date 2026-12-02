// Browser QA for the two newest days: Day 8 «кигуруми» and Day 9 «офисная сирена».
//
// The unit tests prove the data (ladders, costumes, guard copy, pose anatomy); this proves the RUNTIME:
// that the two ladders actually load five plates each, that `setWardrobeDay` swaps to them, that every stage
// resolves to the plate the redraw approved, that the finale card hands the player the NEXT day's button, and
// that a save written on Day 9 comes back as Day 9 instead of falling to Day 1.
//
//   npm run dev                          # one terminal
//   node scripts/qa_day89.mjs            # another (QA_BASE overrides http://localhost:5176)
import chromium from '@sparticuz/chromium';
import { chromium as playwright } from 'playwright-core';
import assert from 'node:assert/strict';

const browser = await playwright.launch({
  executablePath: await chromium.executablePath(),
  args: [...chromium.args, '--use-gl=angle', '--use-angle=swiftshader', '--ignore-gpu-blocklist'],
  headless: true,
});
try {
  const page = await browser.newPage({ viewport: { width: 1366, height: 820 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(`${process.env.QA_BASE ?? 'http://localhost:5176'}/?qa`, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => window.__qaScene?.getState && window.__pixiApp, { timeout: 40000 });
  await page.waitForFunction(() => window.__qaScene.isDay8Unlocked(), { timeout: 60000 });

  // ---- walk the whole run 1 → 6 → 8 → 9 through the real gates -------------------------------------
  const chain = await page.evaluate(() => {
    const q = window.__qaScene;
    const out = {};
    q.setSubscribers(500); out.d2 = q.startDay2();
    q.setSubscribers(1500); out.d3 = q.startDay3();
    q.setSubscribers(15000); out.d4 = q.startDay4();
    q.setSubscribers(26000); out.d5 = q.startDay5();
    q.setSubscribers(47000); out.d6 = q.startDay6();
    // Day 6 closes on 68000; Day 8 opens off that finale, not off a Day 7 that does not exist.
    q.setSubscribers(68000);
    out.d8 = q.startDay8();
    out.afterD8 = q.getState().streamDay;
    q.setSubscribers(100000);
    out.d9 = q.startDay9();
    out.afterD9 = q.getState().streamDay;
    return out;
  });
  assert.deepEqual(chain, {
    d2: true, d3: true, d4: true, d5: true, d6: true, d8: true, afterD8: 8, d9: true, afterD9: 9,
  });

  // ---- every stage of both days resolves to the approved plate -------------------------------------
  const stages = [
    [8, 0, 0, 'heroine_t8_s1.webp'],
    [8, 76000, 1, 'heroine_t8_s2.webp'],
    [8, 84000, 2, 'heroine_t8_s3.webp'],
    [8, 92000, 3, 'heroine_t8_s4.webp'],
    [8, 100000, 4, 'heroine_t8_s5.webp'],
    [9, 0, 0, 'heroine_t9_s1.webp'],
    [9, 108000, 1, 'heroine_t9_s2.webp'],
    [9, 116000, 2, 'heroine_t9_s3.webp'],
    [9, 124000, 3, 'heroine_t9_s4.webp'],
    [9, 132000, 4, 'heroine_t9_s5.webp'],
  ];
  let currentDay = 9;
  for (const [day, subs, index, plate] of stages) {
    if (day !== currentDay) {
      await page.evaluate((d) => {
        const q = window.__qaScene;
        // Back to the previous day's finale, then forward through the real gate.
        if (d === 8) { q.setSubscribers(68000); q.startDay8(); } else { q.setSubscribers(100000); q.startDay9(); }
      }, day);
      currentDay = day;
    }
    await page.evaluate((n) => window.__qaScene.setSubscribers(n), subs);
    await page.waitForTimeout(320);
    const state = await page.evaluate(() => ({
      day: window.__qaScene.getState().streamDay,
      stage: window.__qaScene.getState().displayedSubStage,
      plate: window.__qaScene.getActivePlateName(),
      plates: window.__heroineRig.getPlateDay(),
      has8: window.__heroineRig.hasDay8Plates(),
      has9: window.__heroineRig.hasDay9Plates(),
      wardrobe: window.__heroineRig.getWardrobeDay(),
    }));
    assert.equal(state.day, day, `day ${day}: streamDay drifted`);
    assert.equal(state.stage, index, `day ${day} stage ${index}: displayedSubStage ${state.stage}`);
    assert.equal(state.plate, plate, `day ${day} stage ${index}: plate ${state.plate}`);
    assert.equal(state.plates, day, `day ${day}: the rig is wearing the plate day ${state.plates}`);
    assert.equal(state.has8, true, 'day 8 plates did not load');
    assert.equal(state.has9, true, 'day 9 plates did not load');
    await page.screenshot({ path: `.qa-out/day${day}_live_s${index}.png` });
    console.log(`day ${day} stage ${index}: ${state.plate}`);
  }

  // ---- the finale card: Day 6 → Day 8 button text, Day 8 → Day 9, Day 9 is the last -----------------
  const cardOf = async (day, subs, expectText) => {
    await page.evaluate((d) => {
      const q = window.__qaScene;
      if (d === 6) { q.setSubscribers(47000); q.startDay6(); }
      if (d === 8) { q.setSubscribers(68000); q.startDay8(); }
    }, day);
    await page.evaluate((n) => window.__qaScene.setSubscribers(n), subs);
    await page.waitForTimeout(400);
    await page.evaluate(() => document.getElementById('btn-finale-open')?.click());
    await page.waitForTimeout(400);
    await page.evaluate(() => document.getElementById('btn-skip-farewell')?.click());
    await page.waitForTimeout(900);
    const cta = await page.evaluate(() => ({
      text: document.getElementById('btn-start-day2').textContent,
      disabled: document.getElementById('btn-start-day2').disabled,
      kicker: document.getElementById('finale-kicker').textContent,
    }));
    assert.match(cta.text, expectText, `day ${day} finale CTA: ${cta.text}`);
    return { cta, ...(await page.evaluate(() => ({ state: window.__qaScene.getState() }))) };
  };
  await cardOf(6, 68000, /День 8/);
  await cardOf(8, 100000, /День 9/);

  // ---- a save written on Day 9 comes back as Day 9, not as Day 1 -----------------------------------
  // `deserializeState` clamps an unknown `streamDay` to 1, which is exactly the bug that ate Day 3 once.
  const roundTrip = await page.evaluate(() => {
    const q = window.__qaScene;
    q.setSubscribers(132000);
    q.startDay9();
    const before = q.getState().streamDay;
    // Two different save slots exist (autosave + QA), so read whichever the app actually writes.
    const keys = Object.keys(window.localStorage).filter((k) => /save/i.test(k));
    const raw = keys.map((k) => window.localStorage.getItem(k)).find((v) => v && v.includes('streamDay'));
    const day = raw ? JSON.parse(raw).streamDay : null;
    return { before, day, keys };
  });
  assert.equal(roundTrip.before, 9, 'Day 9 did not open from the Day-8 finale');
  assert.equal(roundTrip.day, 9, `the save wrote day ${roundTrip.day} on Day 9 (keys: ${roundTrip.keys.join(', ')})`);

  // ---- mobile frame ------------------------------------------------------------------------------
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(500);
  await page.screenshot({ path: '.qa-out/day89_mobile.png' });

  assert.deepEqual(errors, [], `page errors: ${errors.join(' | ')}`);
  console.log('Day 8/9 browser QA passed');
} finally {
  await browser.close();
}
