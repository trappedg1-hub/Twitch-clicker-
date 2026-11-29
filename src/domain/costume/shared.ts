/**
 * The shared garment rules, in the order they have always run.
 *
 * These judge words every costume shares — socks, hoodie, straps, leggings, the bare stomach — and know nothing
 * about which day it is. Where a rule used to say "day 3 or day 4" it now says what it actually means: a
 * strapless top, identified by `w.top`, so the next strapless costume inherits the protection for free.
 *
 * The order is load-bearing. Two rules can both reject the same line, and the first reason wins: it is the
 * message the tests and the logs carry. This array is that order, in one place, instead of implied by the
 * position of six `if` blocks in a nine-hundred-line function.
 */
import type { CostumeGuard } from "./types.ts";
import {
  BARE_FEET,
  COVERS_FEET,
  GOLF_SLOUCH,
  GOLF_TIGHT,
  NEGATED_STRAP_TALK,
  SHOE_TOE,
  TOES,
} from "./vocabulary.ts";

/** Knee-highs: only "gathered/slouched" is true at the gathered stage; never while pulled up. */
export const kneeRule: CostumeGuard = (line, w, ctx): string | null => {
  if (/гольф/i.test(line)) {
    if (w.socks === "gone" && !ctx.removal)
      return "mentions golf socks she already took off";
    if (w.socks === "up" && GOLF_SLOUCH.test(line)) {
      return "claims the golf socks slipped while they are pulled up";
    }
    if (w.socks === "gathered" && GOLF_TIGHT.test(line)) {
      return "claims the golf socks are pulled up while they are gathered at the ankles";
    }
  }
  return null;
};

/** Crew and ankle socks. Day 2 and Day 3 never have them at all (only knee-highs and fishnets); Day 4 comes back to the ivory ankle sock with the red band and keeps it on for the whole stream. */
export const socksRule: CostumeGuard = (line, w, ctx): string | null => {
  if (/носок|носочк|носк[иеов]/i.test(line)) {
    if (w.day === 2 || w.day === 3)
      return `day ${w.day} outfit has knee-highs, not ankle socks`;
    if (
      w.socks === "gone" &&
      !ctx.removal &&
      !(w.bikiniKit && SHOE_TOE.test(line))
    ) {
      return "mentions socks she already removed";
    }
    if (
      w.socks === "up" &&
      /носк[а-я]*[^.!?]{0,26}(сполз|съехал|спустил|спущен|собран|гармошк)/i.test(
        line,
      )
    ) {
      return "claims her socks slipped while they are on";
    }
  }
  return null;
};

/** Bare feet and bare toes: the one claim that needs `socks === "gone"`. */
export const feetRule: CostumeGuard = (line, w, ctx): string | null => {
  // Saying the feet are COVERED is the opposite claim and always legal; only a bare-foot claim is judged.
  const coversFeet = COVERS_FEET.test(line);
  if (!coversFeet && BARE_FEET.test(line) && w.socks !== "gone") {
    return "describes bare feet/soles while her feet are covered";
  }
  // Toes are a gesture, not a garment: it only makes sense on the plate that shows bare feet.
  if (ctx.zone === "feet" && w.socks !== "gone" && TOES.test(line)) {
    return "wiggles bare toes while her feet are still inside socks";
  }
  return null;
};

/** Where the hoodie is, whenever the line is not talking about it coming off. */
export const hoodieRule: CostumeGuard = (line, w, ctx): string | null => {
  if (/худи/i.test(line) && !ctx.removal) {
    if (
      /(в|под|внутри) (оверсайз )?худи|худи (на мне|не спадёт|не спадает|закрывает|держит)/i.test(
        line,
      )
    ) {
      if (w.hoodie !== "on")
        return "says she is wearing the hoodie while it is not on her shoulders";
    }
    if (
      /худи[^.!?]{0,22}(на талии|повязан|завязан)/i.test(line) &&
      w.hoodie !== "tied"
    ) {
      return "says the hoodie is tied on her waist at the wrong stage";
    }
    if (
      /худи[^.!?]{0,22}(за спиной|на локтях|спадает с плеч|сполз с плеч)/i.test(
        line,
      )
    ) {
      if (w.hoodie !== "hanging" && w.hoodie !== "off")
        return "claims the hoodie is hanging behind her too early";
    }
  }
  return null;
};

/** Tops, straps, and the strapless joke (`NEGATED_STRAP_TALK` lets "бретелек тут нет" through, because that is the gag). */
export const topsRule: CostumeGuard = (line, w, ctx): string | null => {
  if (/майк|тишк|кроп/i.test(line) && !ctx.removal && w.top !== "tee") {
    return "talks about the t-shirt while she is not wearing one";
  }
  if (/бралет|бра-?топ|бюст/i.test(line) && !ctx.removal && w.top !== "bra") {
    return "talks about the bralette while she is wearing something else";
  }
  if (/ретелях|лямк/i.test(line) && !ctx.removal && w.top === "underHoodie") {
    return "mentions thin straps while she is bundled in the hoodie";
  }
  // The Day 3 bodysuit has no straps at all - that is the whole joke of «сползает само». Only a
  // line that says so out loud ("бретелек тут нет") is allowed through.
  if (
    (w.day === 3 || w.day === 4) &&
    /бретел|лямк/i.test(line) &&
    !NEGATED_STRAP_TALK.test(line)
  ) {
    return "mentions a strap on a strapless top";
  }
  if (
    /лямк[^.!?]{0,18}(?<!не )(подня|на месте|верну)/i.test(line) &&
    w.strapsDown
  ) {
    return "claims the straps are up while they are already down";
  }
  return null;
};

/** Leggings, then the bare stomach. */
export const legsRule: CostumeGuard = (line, w, ctx): string | null => {
  if (/легинс/i.test(line)) {
    if (
      /без легинс|легинс(ы|ов)? (снят|нет|ушел|улетел|долой)|долой легинсы/i.test(
        line,
      )
    ) {
      if (w.leggings)
        return "says the leggings are off while she still wears them";
    } else if (!ctx.removal && w.leggings === false) {
      return "talks about leggings she has already taken off";
    }
  }

  if (
    /живот[^.!?]{0,16}(открыт|голый|мёрзнет|мерзнет|холодит)/i.test(line) &&
    !w.midriff
  ) {
    return "claims a bare stomach while her top covers it";
  }
  return null;
};

/** Every shared rule, in the order the guard runs them. Nothing here knows the day. */
export const SHARED_RULES: readonly CostumeGuard[] = [
  kneeRule,
  socksRule,
  feetRule,
  hoodieRule,
  topsRule,
  legsRule,
];
