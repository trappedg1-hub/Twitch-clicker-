/**
 * The engine: a loop over three rule lists.
 *
 * Everything that used to be a six-branch function with four hundred lines of `if (w.day === 3)` inside it is now
 * data walking through here: the costume's `before` rules, then the shared garment rules, then the costume's
 * `after` rules. The first rule that rejects a line wins, and its reason is the answer — which is why the order
 * is spelled out rather than implied.
 *
 * A new costume is a new entry in `costumes.ts`; this file does not change. If a future costume needs a verdict
 * to beat a shared one, it puts its rule in `before` — the ghost costume's sheet rules do exactly that.
 */
import type { TapZoneId } from "../types.ts";
import type { CostumeDefinition, CostumeGuard, Wardrobe } from "./types.ts";
import { COSTUMES } from "./costumes.ts";
import { SHARED_RULES } from "./shared.ts";
import { REMOVAL_TALK } from "./vocabulary.ts";

/**
 * A guard over a registry of costumes.
 *
 * The registry is a parameter, not a module-level constant, for one reason: `tests/costumeSlots.test.ts` builds a
 * guard over the six shipped costumes PLUS a seventh written entirely as data, and that is how the claim "a
 * costume is data" is checked instead of believed. The shipped guard is the same function over `COSTUMES`.
 */
export function createGuard(registry: readonly CostumeDefinition[]) {
  const find = (day: number): CostumeDefinition => registry.find((def) => def.day === day) ?? registry[0]!;

  const contradictsWardrobe = (line: string, w: Wardrobe, zone?: TapZoneId): string | null => {
    const ctx = { removal: REMOVAL_TALK.test(line), zone };
    const { before = [], after = [] } = find(w.day).guards;
    for (const rule of before) {
      const reason = rule(line, w, ctx);
      if (reason) return reason;
    }
    for (const rule of SHARED_RULES) {
      const reason = rule(line, w, ctx);
      if (reason) return reason;
    }
    for (const rule of after) {
      const reason = rule(line, w, ctx);
      if (reason) return reason;
    }
    return null;
  };

  /** The rules that will judge this outfit, in the order they run. Docs and debugging, not the game loop. */
  const rulesFor = (w: Wardrobe): CostumeGuard[] => {
    const { before = [], after = [] } = find(w.day).guards;
    return [...before, ...SHARED_RULES, ...after];
  };

  return { contradictsWardrobe, rulesFor, costumes: registry };
}

const shipped = createGuard(COSTUMES);

/** The shipped guard: the six costumes in `costumes.ts`, the shared rules in the middle, first reason wins. */
export const contradictsWardrobe = shipped.contradictsWardrobe;

/** The rules a wardrobe is judged by, in order. */
export const rulesFor = shipped.rulesFor;

/**
 * Drop the lines that cannot be true right now. Never invents a replacement: if everything is filtered out the
 * caller falls back to `safeWardrobeLine`, which is the one guarantee the live stream needs.
 */
export function filterWardrobeLines(
  lines: readonly string[],
  w: Wardrobe,
  zone?: TapZoneId,
): string[] {
  return lines.filter((line) => contradictsWardrobe(line, w, zone) === null);
}
