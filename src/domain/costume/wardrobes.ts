/**
 * The thirty compiled plates, and the getter the game reads them through.
 *
 * `WARDROBES` is no longer a hand-written table: it is compiled from the slot states in `costumes.ts`, which is
 * what makes "a costume is data" true rather than aspirational. The parity fixture in
 * `tests/fixtures/wardrobe.guard.json` holds the data digest of the compiled table, so any accidental change to
 * an outfit — a slot state typo, a swapped stage — fails the build instead of quietly moving a garment.
 */
import type { SubGoalStageIndex } from "../types.ts";
import type { DayIndex, Wardrobe } from "./types.ts";
import { COSTUMES } from "./costumes.ts";
import { compileCostume } from "./compile.ts";

export const WARDROBES: Record<DayIndex, Record<SubGoalStageIndex, Wardrobe>> = Object.fromEntries(
  COSTUMES.map((def) => [def.day, compileCostume(def)]),
) as Record<DayIndex, Record<SubGoalStageIndex, Wardrobe>>;

/**
 * The live day, as the costume table keys it.
 *
 * `DayIndex` still spells out the shipped union (1..6), because the save format and a dozen typed tables
 * depend on it. Days 8 and 9 are keyed by NUMBER here for the same reason `CostumeDefinition.day` is a
 * number: their costumes are data in the same registry, and widening the union would ripple through the
 * save reader for no gain. Day 7 has no costume — it exists as a canon sheet, not as a stream.
 */
const costumeDayKey = (streamDay: number): number =>
  streamDay === 9 ? 9 : streamDay === 8 ? 8 : streamDay === 6 ? 6 : streamDay === 5 ? 5 : streamDay === 4 ? 4 : streamDay === 3 ? 3 : streamDay === 2 ? 2 : 1;

export function getWardrobe(streamDay: number, stage: number): Wardrobe {
  const table = WARDROBES as unknown as Record<number, Record<SubGoalStageIndex, Wardrobe>>;
  const day = costumeDayKey(streamDay);
  const row = table[day] ?? table[1]!;
  const clamped = Math.max(0, Math.min(4, Math.floor(stage))) as SubGoalStageIndex;
  return row[clamped] ?? row[0]!;
}
