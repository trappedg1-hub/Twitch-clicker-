/**
 * The wardrobe guard, as the rest of the game has always imported it: `contradictsWardrobe`, `WARDROBES`,
 * `getWardrobe`, `filterWardrobeLines`, the safe-line fallbacks, and every state type.
 *
 * This file is now a facade. The outfit used to be one 936-line module that held the type table, the thirty
 * plates, the six costumes' worth of rules and the fallback lines in the same scope; it now lives in
 * `src/domain/costume/` as slot states plus rule lists, and this module keeps the import paths stable so that
 * forty call sites did not have to change while the architecture did.
 *
 * Start reading at `costume/types.ts` (what a costume is), then `costume/costumes.ts` (the six of them).
 */
import type { SubGoalStageIndex } from "./types.ts";
import type { DayIndex, Wardrobe } from "./costume/types.ts";
import { COSTUMES } from "./costume/costumes.ts";

export {
  COSTUME_SLOTS,
  SLOT_DEFAULTS,
  SLOT_ORDER,
  compileCostume,
  compileRow,
  contradictsWardrobe,
  costumeFor,
  filterWardrobeLines,
  getWardrobe,
  rulesFor,
  slotsOf,
  WARDROBES,
} from "./costume/index.ts";
export type {
  CostumeDefinition,
  CostumeGuard,
  CostumeGuards,
  CostumeRow,
  CostumeSlotDefinition,
  CostumeSlotId,
  DayIndex,
  FootwearState,
  GuardContext,
  HoodieState,
  SheetState,
  SockState,
  TopState,
  Wardrobe,
} from "./costume/index.ts";

/**
 * Guaranteed-correct reactions per day + stage, used when a whole pool contradicts the outfit.
 *
 * Compiled from the costumes (see `CostumeDefinition.safeLines`) instead of written here: the fallback line is part
 * of the costume, and a costume that forgot to write one is a test failure rather than a quiet borrow of day one.
 */
export const WARDROBE_SAFE_LINES: Record<
  DayIndex,
  Record<SubGoalStageIndex, readonly string[]>
> = Object.fromEntries(
  COSTUMES.map((def) => [
    def.day,
    Object.fromEntries(def.safeLines.map((lines, stage) => [stage, lines])),
  ]),
) as Record<DayIndex, Record<SubGoalStageIndex, readonly string[]>>;

/**
 * The one line the game can always say.
 *
 * No special cases and no day-dependent offset any more: the pools are indexed by stage for every day, exactly like
 * the rows are. The old version shifted days 4–6 by one (pools used to be keyed by plate, and stage 0 is the day's
 * opening card, not `s0`) and then patched two stages by hand — which is precisely how a fallback ended up offering
 * the cucumber at a stage where the plate has no cucumber. `tests/costumeSlots.test.ts` now checks every entry of
 * every pool against its own plate, so the offset cannot come back quietly.
 */
export function safeWardrobeLine(w: Wardrobe, seed: number): string {
  const pool = WARDROBE_SAFE_LINES[w.day][w.stage] ?? WARDROBE_SAFE_LINES[w.day][0]!;
  return pool[Math.abs(seed) % pool.length]!;
}
