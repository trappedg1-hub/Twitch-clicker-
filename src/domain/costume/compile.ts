/**
 * Slot states in, one flat `Wardrobe` row out.
 *
 * The compile is boring on purpose: defaults, then the costume's flags, then each slot in `SLOT_ORDER`. What it
 * buys is that a costume row is written in the language of the outfit ("legwear: fishnets") and the game keeps
 * reading the language of booleans it already speaks, with exactly one place where the translation happens.
 *
 * It throws. A row naming a state its slot does not declare, or a costume whose rows disagree about which slots
 * they use, is a costume that would otherwise be silently compiled into a wrong plate — a sentence about
 * fishnets spoken over bare legs. Loud at module load is the right failure for that.
 */
import type { CostumeDefinition, CostumeRow, Wardrobe } from "./types.ts";
import type { SubGoalStageIndex } from "../types.ts";
import { COSTUME_SLOTS, SLOT_DEFAULTS, SLOT_ORDER } from "./slots.ts";

export function compileRow(def: CostumeDefinition, row: CostumeRow): Wardrobe {
  const compiled: Wardrobe = {
    // The one cast in the costume system: a row is always shaped for the game, even when the costume it came from
    // is a preview the game does not play yet. See `CostumeDefinition.day`.
    day: def.day as Wardrobe["day"],
    stage: row.stage,
    top: undefined as never,
    ...SLOT_DEFAULTS,
    ...def.flags,
  };
  for (const slotId of SLOT_ORDER) {
    const state = row.slots[slotId];
    if (state === undefined) continue;
    const slot = COSTUME_SLOTS[slotId];
    const fields = slot.states[state];
    if (!fields) {
      throw new Error(
        `costume ${def.key} stage ${row.stage}: slot "${slotId}" has no state "${state}" ` +
          `(known: ${Object.keys(slot.states).join(", ")})`,
      );
    }
    Object.assign(compiled, fields);
  }
  if (compiled.top === undefined) {
    throw new Error(`costume ${def.key} stage ${row.stage}: no top slot — every plate has to say what she wears`);
  }
  for (const field of ["hoodie", "leggings", "socks", "strapsDown", "midriff"] as const) {
    if (compiled[field] === undefined) {
      throw new Error(`costume ${def.key} stage ${row.stage}: slot compile left "${field}" undefined`);
    }
  }
  return compiled;
}

/** All five rows of a costume, keyed by stage. Row 4 is the finale (or an alias of it on the short ladders). */
export function compileCostume(def: CostumeDefinition): Record<SubGoalStageIndex, Wardrobe> {
  const rows: Record<number, Wardrobe> = {};
  for (const row of def.rows) rows[row.stage] = compileRow(def, row);
  for (const stage of [0, 1, 2, 3, 4]) {
    if (!rows[stage]) throw new Error(`costume ${def.key}: no row for stage ${stage}`);
  }
  return rows as Record<SubGoalStageIndex, Wardrobe>;
}

/** The slots a costume actually uses, in canonical order — the whole of "what is this outfit made of". */
export function slotsOf(def: CostumeDefinition): string[] {
  const used = new Set<string>();
  for (const row of def.rows) for (const slotId of Object.keys(row.slots)) used.add(slotId);
  return SLOT_ORDER.filter((slotId) => used.has(slotId));
}
