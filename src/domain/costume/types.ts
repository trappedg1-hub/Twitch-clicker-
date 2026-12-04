/**
 * What a costume IS, as opposed to what she says about it.
 *
 * `Wardrobe` is the flat truth table the guard and the dialogue read: five booleans and a few enums, one row
 * per plate. It is deliberately flat — a guard should not walk a graph to answer "are her socks on" — but a
 * costume designer does not think in booleans, and a seventh costume should not mean editing the engine. So
 * the flat row is COMPILED from slot states: `costume/slots.ts` declares what the slots are and which fields
 * they own, `costume/costumes.ts` says which state each slot is in on each plate, and `compile.ts` turns that
 * into the row the rest of the game already understands.
 */
import type { SubGoalStageIndex, TapZoneId } from "../types.ts";


export type HoodieState = "on" | "tied" | "hanging" | "off";
export type TopState =
  | "underHoodie"
  | "tee"
  | "camisole"
  | "bra"
  | "bodysuit"
  | "tube"
  | "bikini"
  | "overalls";
export type SockState = "up" | "gathered" | "gone";
/**
 * Day 3 (ghost cosplay): the sheet IS the reveal mechanic, so its state is tracked like a garment.
 * Each stage of the day is a separate finished frame now, so these five states are literally the
 * five drawings: sheet clinging over her whole body with only the legs out (`veil`), front of the
 * sheet pulled off the torso and held up in one hand (`hemLift`), sheet left only as a hood while
 * her legs rest crossed on the desk plank (`hood`), sheet torn into the air (`off`), sheet slipped
 * back off her shoulders and hanging behind her like a cape over the finale squat (`cape`).
 */
export type SheetState = "veil" | "hemLift" | "hood" | "off" | "cape";

/**
 * Day 5 «5 бикини стрим»: the whole outfit is two triangular panels and a pair of clear-vinyl heels, so
 * the day has no garment state to track at all — the bikini never moves. What still has to be tracked is
 * what is NOT on her: no legwear of any kind (his standing rule for this costume), no bare feet either
 * (she is in heels; at the finale one of them only hangs from her toes by the strap).
 */
export type DayIndex = 1 | 2 | 3 | 4 | 5 | 6;

/**
 * Day 6 «Деревенская девочка»: the flip-flops are a STAGE fact, not a day fact. The gate frame and the
 * cucumber frame show them on both feet, the finale of the bite shows one of them hanging off her lowered
 * foot by the toe, and the butter finale has none at all (they are out of the picture, not removed on
 * camera). `contradictsWardrobe` reads this instead of `socks`, because the shared sock rule would either
 * allow "босиком" on all four frames or forbid it on all four.
 */
export type FootwearState = "both" | "one" | "none";

export interface Wardrobe {
  day: DayIndex;
  stage: SubGoalStageIndex;
  hoodie: HoodieState;
  top: TopState;
  leggings: boolean;
  socks: SockState;
  strapsDown: boolean;
  midriff: boolean;
  /** Day 3 only: how much of the bodysuit the sheet still hides. */
  sheet?: SheetState;
  /** Day 3 only: fishnet stockings stay on all day - they are the punchline, not a goal. */
  fishnets?: boolean;
  /**
   * Day 4 only: the yoga kit is strapless, sleeveless and permanent — no hoodie, no straps, no
   * bare feet, no removed shorts, for every stage of the day. Copy that claims otherwise
   * contradicts the plate even though the words themselves look harmless.
   */
  yogaKit?: boolean;
  /**
   * Day 5 only: the micro bikini is the entire outfit for all four frames. Nothing is worn over it and
   * nothing is taken off it, so the guard's job is to veto legwear/sock vocabulary (which the plate
   * contradicts) and any present-tense claim that a panel moved.
   */
  bikiniKit?: boolean;
  /**
   * Day 6 only: the too-small childhood denim overalls + the straw hat are the WHOLE outfit, so like the
   * bikini kit the day has nothing to track except what is NOT there. Two extra facts are per-stage and
   * both are visible on the plate: which way the straps hang, and whether the flip-flops are on.
   */
  denimKit?: boolean;
  /** Day 6 only: how much of the flip-flop pair is still on her feet in this frame. */
  footwear?: FootwearState;
}

/**
 * One rule of the guard: the reason this line contradicts the plate, or `null` when it is fine.
 *
 * The signature is the whole extension point. A new costume brings its own rules as data — a list of these
 * functions next to its slot states — and neither the engine nor the other costumes change.
 */
export type CostumeGuard = (line: string, w: Wardrobe, ctx: GuardContext) => string | null;

/**
 * What every rule needs and none of them should recompute.
 *
 * `removal` is the hedge that keeps the earlier days legal: "я сняла носки" is a sentence about the past, and
 * no plate contradicts the past. It is computed once per line, because every rule asks about it.
 */
export interface GuardContext {
  readonly removal: boolean;
  readonly zone?: TapZoneId;
}

/** A slot: one layer of a costume, the flat fields it owns, and the states it can be in. */
export interface CostumeSlotDefinition {
  readonly id: CostumeSlotId;
  /** Human name, used by the docs and by error messages when a row names a state the slot does not have. */
  readonly label: string;
  /** Which fields of `Wardrobe` the slot writes when it is compiled. Empty for slots that only document. */
  readonly fields: readonly (keyof Wardrobe)[];
  /** Every state the slot can be in, and exactly what it sets. This is the slot's grammar. */
  readonly states: Readonly<Record<string, Partial<Wardrobe>>>;
  /** The Russian words the copy uses for this slot. The guard's regexes are written in this vocabulary. */
  readonly vocabulary: readonly string[];
}

export type CostumeSlotId =
  | "outer"
  | "top"
  | "legwear"
  | "straps"
  | "torso"
  | "drape"
  | "footwear";

/** One plate of a costume: a stage index and the state of every slot on that plate. */
export interface CostumeRow {
  readonly stage: SubGoalStageIndex;
  readonly slots: Readonly<Partial<Record<CostumeSlotId, string>>>;
}

/**
 * The rules a costume brings, split around the shared ones.
 *
 * The shared garment rules (knee-highs, socks, bare feet, hoodie, tops, straps, leggings, midriff) run in the
 * middle, because the reason a line is rejected decides the message the player never sees but the logs and the
 * tests do. A costume that wants its own verdict to win on a shared word puts the rule in `before`; a costume
 * that only adds rules for words nobody else judges puts them in `after`.
 */
export interface CostumeGuards {
  readonly before?: readonly CostumeGuard[];
  readonly after?: readonly CostumeGuard[];
}

/** A whole costume: its identity, its plates as slot states, and its rules. */
export interface CostumeDefinition {
  /**
   * The stream day this costume belongs to.
   *
   * Typed as a plain number on purpose: the shipped game plays days 1..6 (`DayIndex`), and a costume the game
   * cannot reach yet — a preview, a seventh night in the works — is still a costume by every rule in this file.
   * The cast to `DayIndex` happens exactly once, in `compileRow`, where the row is shaped for the game; keeping it
   * there means adding a costume never means widening a union that the save format also depends on.
   */
  readonly day: number;
  /** Short stable key — the plate-prefix family and the name the docs use. */
  readonly key: string;
  readonly name: string;
  /** Costume-wide facts merged into every compiled row (the kit flags the guard branches on). */
  readonly flags: Readonly<Partial<Wardrobe>>;
  /** Five rows, stage 0..4. Days whose ladder is shorter alias their last plate in row 4. */
  readonly rows: readonly CostumeRow[];
  /**
   * Guaranteed-correct reactions per stage: the lines used when every pool the NPC wanted contradicts the plate.
   *
   * They live on the costume and not in the guard because they are WRITING about this outfit, not rules about it —
   * and because a costume that does not carry them would silently borrow another day's fallback, which is how a
   * bikini day ends up apologising for a hoodie. `tests/costumeSlots.test.ts` checks every line here against the
   * plate it is attached to.
   */
  readonly safeLines: readonly (readonly string[])[];
  readonly guards: CostumeGuards;
}
