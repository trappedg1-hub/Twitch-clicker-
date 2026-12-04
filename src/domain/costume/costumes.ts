/**
 * The costume registry: eight outfits, five plates each, and not one line of engine between them.
 *
 * This array is the answer to "how does a seventh costume get into the game". It appears here as one entry — its
 * slot states per plate, its flags, its rules — and everything else follows: `WARDROBES` is compiled from it,
 * `getWardrobe` looks it up, `contradictsWardrobe` runs its rules around the shared ones, and
 * `tests/costumeSlots.test.ts` proves its rows stay inside the slot grammar the day the entry lands.
 *
 * Day order is the stream order, and it is the only ordering fact the game keeps: day 1 is the first stream,
 * day 6 the last.
 */
import type { CostumeDefinition } from "./types.ts";
import { BIKINI_COSTUME } from "./costumes/bikini.ts";
import { GHOST_COSTUME } from "./costumes/ghost.ts";
import { HOODIE_DAY_1, HOODIE_DAY_2 } from "./costumes/hoodie.ts";
import { KIGURUMI_COSTUME } from "./costumes/kigurumi.ts";
import { OFFICE_SIREN_COSTUME } from "./costumes/officeSiren.ts";
import { VILLAGE_COSTUME } from "./costumes/village.ts";
import { YOGA_COSTUME } from "./costumes/yoga.ts";

export const COSTUMES: readonly CostumeDefinition[] = [
  HOODIE_DAY_1,
  HOODIE_DAY_2,
  GHOST_COSTUME,
  YOGA_COSTUME,
  BIKINI_COSTUME,
  VILLAGE_COSTUME,
  KIGURUMI_COSTUME,
  OFFICE_SIREN_COSTUME,
];

/** Lookup by stream day, with the day-1 fallback that the shipped game relies on for stray inputs. */
export function costumeFor(streamDay: number): CostumeDefinition {
  return COSTUMES.find((def) => def.day === streamDay) ?? COSTUMES[0]!;
}
