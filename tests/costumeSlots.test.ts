/**
 * The slot architecture: a costume is data, and the data has a grammar.
 *
 * `src/domain/costume/` was built so that a seventh costume is an entry in a list rather than an edit to an
 * engine. That claim is worth exactly as much as the tests that check it, so:
 *
 *   1. the six shipped costumes stay inside the slot grammar (a row naming a state no slot declares would compile
 *      into a wrong plate — a sentence about fishnets over bare legs);
 *   2. every field of `Wardrobe` is owned by exactly one slot or is a declared costume flag, so nothing in the
 *      flat row can appear from nowhere;
 *   3. a seventh costume, written here as a plain object with five rows and one rule, compiles, is judged by the
 *      shared rules and by its own, and reaches the guard through the registry — with no change to the engine.
 */
import assert from "node:assert/strict";
import test from "node:test";

import { COSTUMES, costumeFor } from "../src/domain/costume/costumes.ts";
import { compileCostume, compileRow, slotsOf } from "../src/domain/costume/compile.ts";
import { contradictsWardrobe, createGuard } from "../src/domain/costume/guard.ts";
import { COSTUME_SLOTS, SLOT_ORDER } from "../src/domain/costume/slots.ts";
import type { CostumeDefinition } from "../src/domain/costume/types.ts";
import { WARDROBES } from "../src/domain/costume/wardrobes.ts";

test('every shipped costume stays inside the slot grammar', () => {
  for (const def of COSTUMES) {
    assert.deepEqual(
      def.rows.map((row) => row.stage),
      [0, 1, 2, 3, 4],
      `${def.key}: five plates, stages 0..4`,
    );
    for (const row of def.rows) {
      for (const [slotId, state] of Object.entries(row.slots)) {
        const slot = COSTUME_SLOTS[slotId as keyof typeof COSTUME_SLOTS];
        assert.ok(slot, `${def.key} stage ${row.stage}: slot "${slotId}" is not a declared slot`);
        assert.ok(
          slot.states[state as string],
          `${def.key} stage ${row.stage}: slot "${slotId}" has no state "${state}"`,
        );
      }
      // Compiling must not throw and must produce a complete row: `compileRow` is the only translation.
      const compiled = compileRow(def, row);
      assert.equal(compiled.day, def.day);
      assert.equal(compiled.stage, row.stage);
      assert.ok(compiled.top, `${def.key} stage ${row.stage}: no top`);
    }
    // The costume's own slots are the ones its rows mention, in canonical order.
    assert.ok(slotsOf(def).length >= 4, `${def.key}: an outfit of fewer than four slots is a costume bug`);
  }
});

test('every field of an outfit is owned by exactly one slot, or declared as a costume flag', () => {
  const owned = new Map<string, string>();
  for (const slotId of SLOT_ORDER) {
    for (const field of COSTUME_SLOTS[slotId].fields) {
      assert.ok(!owned.has(field), `field "${field}" is owned by both ${owned.get(field)} and ${slotId}`);
      owned.set(field, slotId);
    }
  }
  const flags = new Set<string>();
  for (const def of COSTUMES) for (const key of Object.keys(def.flags)) flags.add(key);
  const structural = new Set(["day", "stage"]);
  for (const key of Object.keys(WARDROBES[1][0])) {
    assert.ok(
      structural.has(key) || owned.has(key) || flags.has(key),
      `"${key}" appears in a compiled outfit but no slot owns it and no costume declares it as a flag`,
    );
  }
  // And the reverse: a slot that owns nothing would be documentation pretending to be structure.
  for (const slotId of SLOT_ORDER) {
    assert.ok(COSTUME_SLOTS[slotId].fields.length > 0, `slot "${slotId}" owns no field`);
    assert.ok(COSTUME_SLOTS[slotId].vocabulary.length > 0, `slot "${slotId}" has no vocabulary the guard could be written in`);
    assert.ok(Object.keys(COSTUME_SLOTS[slotId].states).length > 0, `slot "${slotId}" declares no states`);
  }
});

/**
 * The seventh costume, written as data and nothing else.
 *
 * It is not shipped: it is not in `costumes.ts` and the game cannot reach it. That is the point — this object is
 * the shape a new costume has to be, and the test proves the pipeline accepts it end to end.
 */
const LATEX_COSTUME: CostumeDefinition = {
  day: 7,
  key: "latex",
  name: "латексный вечер",
  flags: {},
  rows: [
    { stage: 0, slots: { outer: "off", top: "bodysuit", legwear: "bare", straps: "none", torso: "bare" } },
    { stage: 1, slots: { outer: "off", top: "bodysuit", legwear: "bare", straps: "none", torso: "bare" } },
    { stage: 2, slots: { outer: "off", top: "bodysuit", legwear: "bare", straps: "none", torso: "bare" } },
    { stage: 3, slots: { outer: "off", top: "bodysuit", legwear: "bare", straps: "none", torso: "bare" } },
    { stage: 4, slots: { outer: "off", top: "bodysuit", legwear: "bare", straps: "none", torso: "bare" } },
  ],
  // A costume carries its own fallback lines; the test below checks each one against the plate it is attached to.
  safeLines: [
    ["Латекс блестит, и я делаю вид, что не замечаю, куда вы смотрите~"],
    ["Латекс блестит, и я делаю вид, что не замечаю, куда вы смотрите~"],
    ["Латекс блестит, и я делаю вид, что не замечаю, куда вы смотрите~"],
    ["Латекс блестит, и я делаю вид, что не замечаю, куда вы смотрите~"],
    ["Латекс блестит, и я делаю вид, что не замечаю, куда вы смотрите~"],
  ],
  guards: {
    after: [(line) => (/хлопок|вязан|трикотаж/i.test(line) ? "the latex evening has no cotton in it" : null)],
  },
};

test('a seventh costume is data: it compiles, it is guarded, and the engine does not know it exists', () => {
  const rows = compileCostume(LATEX_COSTUME);
  assert.deepEqual(rows[2], {
    day: 7,
    stage: 2,
    hoodie: "off",
    top: "bodysuit",
    leggings: false,
    socks: "gone",
    strapsDown: false,
    midriff: true,
  });
  // The shipped guard has never heard of day 7 — that is what "no engine edits" means. Days 8 and 9 are
  // the two later costumes, and they arrived the way this test promised: a file, a row list, a registry
  // entry, and no engine edit at all.
  const shipped = createGuard(COSTUMES);
  assert.equal(shipped.costumes.length, 8);
  assert.equal(costumeFor(7).day, 1, "the shipped registry falls back rather than inventing a costume");

  // Registered as data, the same guard judges it: the costume's own rule, and the shared ones, in that order.
  const withLatex = createGuard([...COSTUMES, LATEX_COSTUME]);
  assert.equal(withLatex.contradictsWardrobe("латекс блестит от света", rows[0]!), null);
  assert.equal(
    withLatex.contradictsWardrobe("хлопок был бы мягче", rows[0]!),
    "the latex evening has no cotton in it",
  );
  // ...and the shared rules still apply to it without anyone wiring them up per costume.
  assert.equal(
    withLatex.contradictsWardrobe("в гольфах теплее", rows[0]!),
    "mentions golf socks she already took off",
  );
  assert.equal(
    withLatex.contradictsWardrobe("живот открыт, и мне холодно", rows[0]!),
    null,
  );
  // The rule list is the costume's rules around the shared ones, which is the whole engine contract.
  const rules = withLatex.rulesFor(rows[0]!);
  assert.ok(rules.length > shipped.rulesFor(rows[0]!).length);
});

test('every costume carries fallback lines, and every fallback line is true for its own plate', () => {
  // The fallback is the one line the game can always say. If a costume forgets it, the day borrows another day's
  // apology — a bikini night apologising for a hoodie. If a fallback line contradicts its own plate, the guard would
  // drop the only line that was supposed to be undroppable.
  for (const def of COSTUMES) {
    assert.equal(def.safeLines.length, 5, `${def.key}: five stages of fallback lines`);
    def.safeLines.forEach((pool, stage) => {
      assert.ok(pool.length >= 2, `${def.key} stage ${stage}: fewer than two fallback lines`);
      for (const line of pool) {
        const w = compileRow(def, def.rows[stage]!);
        assert.equal(contradictsWardrobe(line, w), null, `${def.key} stage ${stage}: fallback contradicts the plate — «${line}»`);
      }
    });
  }
});

test('a costume row that names a state nobody declared fails at compile, not on screen', () => {
  const broken: CostumeDefinition = {
    ...LATEX_COSTUME,
    day: 8,
    key: "broken",
    rows: [{ stage: 0, slots: { top: "nonexistent" } }],
  };
  // A silent fallback here would put a wrong sentence over a wrong plate; the compile refuses instead.
  assert.throws(() => compileRow(broken, broken.rows[0]!), /has no state "nonexistent"/);
  assert.throws(() => compileCostume({ ...LATEX_COSTUME, rows: [] }), /no row for stage 0/);
});
