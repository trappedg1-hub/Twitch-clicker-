/**
 * The regex bank: the words and hedges every rule shares.
 *
 * These lived at the top of `wardrobe.ts` as module constants and did not change in the move — a regex that
 * decides what Miya may say is not something to reword for the sake of tidiness. What changed is who can see
 * them: a costume module imports the hedge it needs instead of reaching into one nine-hundred-line file.
 */
import type { Wardrobe } from "./types.ts";

/**
 * Talking about removing something (past, promised, or as a goal title) is always fine - only
 * present-tense claims about what is on her body right now get checked.
 */
export const REMOVAL_TALK =
  /(снят|снял|снять|сниму|снимай|стянул|стяну|стянет|стягива|убра|убер|улетел|уш[ио]л[иа]?|ушли|ушло|уносил|уносит|полетел|осталась|остался|уже не|больше не|никак|без этого|дожд|заставил|попрос|прятал|цел\b|сабов|вчера|вчерашни|раньше|до этого)/i;

/**
 * A slouch claim only counts when it is about the knee-highs themselves. "Худи сползло с плеч, а
 * гольфы натянуты" must stay legal - the two clauses are about different garments.
 */
export const GOLF_SLOUCH =
  /гольф[ыаоеу]?[^.!?]{0,26}(сполз|съехал|спустил|спущен|спуска|собран|гармошк|свалил|ослаб)/i;
export const GOLF_TIGHT =
  /гольф[ыаоеу]?[^.!?]{0,26}(натянут|натянул|туго|по колено|до колена)/i;

/**
 * The toe part of a shoe, in Russian literally the same word family as "sock" (носок туфли = the vamp
 * of a pump). Day 5's plates show a clear heel hanging from her toes by one strap, so a line about the
 * "носок шпильки" describes the art; only a hosiery claim would contradict it. Scope: this is consulted
 * on the bikini day and nowhere else, so Day 1/Day 2 cannot use it as an excuse to talk about socks.
 */
export const SHOE_TOE =
  /носк\w*[^.!?]{0,40}(шпильк|туфл|босоножк|ремешк)|(шпильк|туфл|босоножк)[^.!?]{0,40}носк\w*/i;

/** "Бретелек тут нет", "без единой бретельки" - saying the straps are ABSENT is the whole gag. */
export const NEGATED_STRAP_TALK =
  /(без|не|нет|никак\w*|ни одной|ни единой)[^.!?]{0,18}(бретел|лямк)|(бретел|лямк)\w*[^.!?]{0,10}(нет|не было|не будет|не было видно)/i;

/** Saying her feet are COVERED is the opposite claim — always allowed, even with socks on. */
export const COVERS_FEET =
  /(закрыт|спрятал|укутан|в гольфах|в носк|в сетк|под сетк|в чулк|под чулк|не голы)/i;

/** Talk about bare feet, soles, heels or toes: the one claim that needs `socks === "gone"`. */
export const BARE_FEET = /бос[ыеиком]+|ступн|пяточк|пятьк|пальц\w* (ног|ступен)/i;

/** Wiggling bare toes — a gesture, so it only makes sense on a plate that shows bare feet. */
export const TOES = /пальчик|пальц[еуы]/i;


/** "Без чехла", "не сняла ни одной вещи" — a negation is a statement about the outfit, not a change. */
export function bikiniNegation(_w: Wardrobe, line: string): boolean {
  return /(без|не|ни одной|ни единой|ничего)[^.!?]{0,16}(обуви|туфель|шпилек|босоножк)|(обувь|шпажки?|туфли|босоножки)[^.!?]{0,12}(на месте|надеты|на ней|не сним)/i.test(
    line,
  );
}
