/**
 * The slot vocabulary: what a costume is made of.
 *
 * A slot is one layer of the outfit, and it owns a fixed set of flat `Wardrobe` fields. The point of writing
 * them down is that a costume row stops being five loose booleans and becomes a sentence a designer can read:
 *
 *     { outer: "off", top: "bikini", legwear: "bare", straps: "tied", torso: "bare", footwear: "heeled" }
 *
 * and every one of those states compiles to known fields through the table below. A state that is not in a
 * slot's `states` is a bug the compiler catches at module load (`compile.ts` throws), and the tests in
 * `tests/costumeSlots.test.ts` prove that every row of every shipped costume stays inside this grammar.
 *
 * `vocabulary` is documentation with teeth: it is the Russian vocabulary the guard's regexes are written in,
 * so a reviewer can see at a glance which words a slot is judged by. It is not used to build the regexes —
 * those are frozen behaviour and live where they always did.
 */
import type { CostumeSlotDefinition, CostumeSlotId } from "./types.ts";

export const COSTUME_SLOTS: Readonly<Record<CostumeSlotId, CostumeSlotDefinition>> = {
  outer: {
    id: "outer",
    label: "верхний слой (худи)",
    fields: ["hoodie"],
    states: {
      on: { hoodie: "on" },
      waist: { hoodie: "tied" },
      behind: { hoodie: "hanging" },
      off: { hoodie: "off" },
    },
    vocabulary: ["худи", "капюшон", "оверсайз", "молния"],
  },
  top: {
    id: "top",
    label: "верх",
    fields: ["top"],
    states: {
      underHoodie: { top: "underHoodie" },
      tee: { top: "tee" },
      camisole: { top: "camisole" },
      bra: { top: "bra" },
      bodysuit: { top: "bodysuit" },
      tube: { top: "tube" },
      bikini: { top: "bikini" },
      overalls: { top: "overalls" },
    },
    vocabulary: ["майка", "тишка", "кроп", "бралетка", "бюстгальтер", "боди", "бикини", "комбинезон"],
  },
  legwear: {
    id: "legwear",
    label: "леггинсы, носки, чулки",
    fields: ["leggings", "socks", "fishnets"],
    states: {
      // Day 1 opens in leggings with crew socks pulled up, and the ladder takes them down one at a time.
      "leggings+up": { leggings: true, socks: "up" },
      "leggings+gone": { leggings: true, socks: "gone" },
      // Day 2 never has leggings, only the knee-highs — pulled up, gathered at the ankle, then gone.
      "up": { socks: "up" },
      "gathered": { socks: "gathered" },
      // Bare legs and bare feet: Day 1 from the bralette, the Day 2 finale, the bikini and the village day.
      "bare": { socks: "gone" },
      // Day 3: full fishnets over the legs AND the instep, which never come off. They read as socks for the
      // "is a foot covered" question, and as their own garment for everything else.
      "fishnets": { socks: "up", fishnets: true },
    },
    vocabulary: ["легинсы", "носки", "носочки", "гольфы", "чулки", "сетка", "колготки", "щиколотка"],
  },
  straps: {
    id: "straps",
    label: "бретельки",
    fields: ["strapsDown"],
    states: {
      up: { strapsDown: false },
      down: { strapsDown: true },
      // A strapless top has no straps to be up or down; the guard refuses strap talk on it by `top`, and this
      // state exists so the row can say so out loud instead of leaving it implied.
      none: { strapsDown: false },
    },
    vocabulary: ["бретельки", "бретели", "лямки", "лямка"],
  },
  torso: {
    id: "torso",
    label: "живот",
    fields: ["midriff"],
    states: {
      bare: { midriff: true },
      covered: { midriff: false },
    },
    vocabulary: ["живот", "пупок", "талия"],
  },
  drape: {
    id: "drape",
    label: "простыня (день 3)",
    fields: ["sheet"],
    states: {
      veil: { sheet: "veil" },
      hemLift: { sheet: "hemLift" },
      hood: { sheet: "hood" },
      off: { sheet: "off" },
      cape: { sheet: "cape" },
    },
    vocabulary: ["простыня", "ткань", "подол", "капюшон", "плащ"],
  },
  footwear: {
    id: "footwear",
    label: "обувь",
    fields: ["footwear"],
    states: {
      both: { footwear: "both" },
      one: { footwear: "one" },
      none: { footwear: "none" },
    },
    vocabulary: ["шлёпки", "вьетнамки", "сандалии", "шпильки", "босиком"],
  },
};

/** Slots compile in this order, so two slots touching the same field can never disagree silently. */
export const SLOT_ORDER: readonly CostumeSlotId[] = [
  "outer",
  "top",
  "legwear",
  "straps",
  "torso",
  "drape",
  "footwear",
];

/** The fields a compiled row gets when the costume does not mention the slot at all. */
export const SLOT_DEFAULTS = {
  hoodie: "off",
  leggings: false,
  socks: "gone",
  strapsDown: false,
  midriff: false,
} as const;
