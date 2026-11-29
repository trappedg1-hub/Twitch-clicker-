/**
 * The public surface of the costume system.
 *
 * `src/domain/wardrobe.ts` re-exports all of it under the names the game has always used, so the split is
 * invisible to the two dozen modules that import from there. New code should import from here.
 */
export { COSTUMES, costumeFor } from "./costumes.ts";
export { WARDROBES, getWardrobe } from "./wardrobes.ts";
export { contradictsWardrobe, createGuard, filterWardrobeLines, rulesFor } from "./guard.ts";
export { COSTUME_SLOTS, SLOT_DEFAULTS, SLOT_ORDER } from "./slots.ts";
export { compileCostume, compileRow, slotsOf } from "./compile.ts";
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
} from "./types.ts";
