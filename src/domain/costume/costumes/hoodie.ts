/**
 * Days 1 and 2, the hoodie family: the original stream. Sexy here is a bottle episode — one oversize hoodie, one
 * pair of leggings, one pair of socks, and a ladder that takes them down one at a time. Neither day has a rule
 * of its own: every word these costumes can be accused of is judged by the shared rules in `shared.ts`,
 * which is exactly the shape a costume with no gimmick should have.
 *
 * Day 1: hoodie + leggings + crew socks → socks off → leggings off → crop tee → bralette.
 * Day 2: hoodie → tee (knee-highs still pulled up) → camisole + hoodie tied on the waist → straps down and the
 *        hoodie hanging behind her → bra-top finale with bare feet.
 */
import type { CostumeDefinition } from "../types.ts";

export const HOODIE_DAY_1: CostumeDefinition = {
  day: 1,
  key: "hoodie",
  name: "первый стрим",
  flags: {},
  rows: [
    { stage: 0, slots: { outer: "on", top: "underHoodie", legwear: "leggings+up", straps: "up", torso: "covered" } },
    { stage: 1, slots: { outer: "on", top: "underHoodie", legwear: "leggings+gone", straps: "up", torso: "covered" } },
    { stage: 2, slots: { outer: "on", top: "underHoodie", legwear: "bare", straps: "up", torso: "covered" } },
    { stage: 3, slots: { outer: "off", top: "tee", legwear: "bare", straps: "up", torso: "bare" } },
    { stage: 4, slots: { outer: "off", top: "bra", legwear: "bare", straps: "down", torso: "bare" } },
  ],
  guards: {},
};

export const HOODIE_DAY_2: CostumeDefinition = {
  day: 2,
  key: "hoodie",
  name: "второй стрим",
  flags: {},
  rows: [
    { stage: 0, slots: { outer: "on", top: "underHoodie", legwear: "up", straps: "up", torso: "covered" } },
    { stage: 1, slots: { outer: "off", top: "tee", legwear: "up", straps: "up", torso: "covered" } },
    { stage: 2, slots: { outer: "waist", top: "camisole", legwear: "gathered", straps: "up", torso: "covered" } },
    // She yanked the knee-highs back up at 2500 (see t2_day2_s3_v3) — the only thing she could rescue.
    { stage: 3, slots: { outer: "behind", top: "camisole", legwear: "up", straps: "down", torso: "bare" } },
    { stage: 4, slots: { outer: "behind", top: "bra", legwear: "bare", straps: "down", torso: "bare" } },
  ],
  guards: {},
};
