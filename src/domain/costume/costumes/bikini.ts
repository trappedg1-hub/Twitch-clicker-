/**
 * Day 5, «5 бикини стрим»: микро-бикини на завязках и прозрачные шпильки, и это весь костюм. Ни одна деталь не
 * едет — эскалирует поза и близость к вебке. Поэтому гард — это whitelist отсутствий: назвать чужую вещь
 * нельзя, сказать, что её нет, — это и есть премиса дня.
 */
import { bikiniNegation, SHOE_TOE } from "../vocabulary.ts";
import type { CostumeDefinition, CostumeGuard } from "../types.ts";

export const bikiniRule: CostumeGuard = (line, w): string | null => {
  // His standing rule for this costume: bare legs in clear neon heels. Any legwear word contradicts
  // the plate, including the Day-3 fishnets and the Day-4 socks that the earlier days made familiar.
  // Saying the garment is ABSENT is the day's premise ("на мне только бикини и шпильки"), so it is
  // allowed; naming one as if it were on her is what the plate contradicts.
  const bikiniAbsence =
    /(нет|не на|без|ни одной|ни единой|только)[^.!?]{0,20}(чулк|гольф|носк|сетк|колгот|подвязк|легинс|шорт|худи|простын|боди|вязан)|(чулк|гольф|носк|сетк|колгот|подвязк|легинс|шорт|худи)[^.!?]{0,14}(нет|не было|не будет|не надета|не надела|сняты не будут)/i;
  if (
    /чулк|гольф|носк|сетк|колгот|подвязк|легинс|шорт|худи|простын|боди|вязан/i.test(
      line,
    ) &&
    !bikiniAbsence.test(line) &&
    !(SHOE_TOE.test(line) && /шпильк|туфл|босоножк/i.test(line))
  ) {
    return "names a garment the micro bikini does not have — bare legs, clear heels, nothing else";
  }
  // She is heeled in all four frames; at the finale one sandal only hangs from her toes by its strap.
  if (
    !bikiniNegation(w, line) &&
    /босиком|босые|голые ступн|голые пальц|без обуви/i.test(line)
  ) {
    return "claims bare feet while she is wearing the clear vinyl heels";
  }
  // Nothing leaves her body on this day either — the ladder is the pose, like Day 4. Two escapes:
  // future talk about the next stream, and the negation the chat keeps repeating.
  const bikiniFutureTalk =
    /дальше|следующ|будет|будем|будут|станет|станут|потом|скоро|обеща|до финал|ждём|ждите|не надо|не нужно|не просим|если добьё|когда добьёте|завтра|в другой стрим|в другой раз/i.test(
      line,
    );
  // "Ни одной детали не сняла", "узелки не развязались", "всё на месте" — these are statements that
  // nothing moved, which is exactly the truth of this day, so they must not be filtered as claims.
  const bikiniNegationHere =
    /(ни одной|ни единой|ни одна|ни одного|ноль снят|без единой|ничего не|не снял|не снят|не улетел|не съехал|не сполз|не развяз|никак не|не раздев|не просим|так и сидит|так и стоит|остаёт|остается|держится|не сдвину)/i.test(
      line,
    );
  /**
   * No `\b` and a Cyrillic lookbehind, both on purpose: JS word boundaries are ASCII, so `снял\b`
   * never matches inside a Cyrillic word — that is how the Day-4 list quietly relies on its bare-stem
   * alternatives, and why a bare stem alone would also flag «стеснялась». The lookbehind keeps the
   * stem at a word start, and every branch stays a claim that a panel left her body, which no Day-5
   * plate shows.
   */
  const bikiniRemovalClaim =
    /(?<![а-яё])(снял|снята|снято|сняты|стянул|стянут|стянула|раздева|раздел[аи]|обнажи|оголи|сорва|сбросил|улетел|улетает|расстегн|развяз|распустил|унесла|полетел)/i.test(
      line,
    );
  if (!bikiniFutureTalk && !bikiniNegationHere && bikiniRemovalClaim) {
    return "claims a bikini panel moved or came off — Day 5 escalates the pose, not the wardrobe";
  }
  // The straps are the whole costume, so "my straps slipped" is a plate contradiction, not flavor.
  if (
    /бретел|лямк/i.test(line) &&
    !/(без|нет|ни одной|ни единой)[^.!?]{0,14}(бретел|лямк)/i.test(line)
  ) {
    return "claims strap trouble on a bikini whose shoulder ties are tied tight in the plate";
  }
  return null;
};

export const BIKINI_COSTUME: CostumeDefinition = {
  day: 5,
  key: "bikini",
  name: "5 бикини стрим",
  flags: { bikiniKit: true },
  rows: [
    { stage: 0, slots: { outer: "off", top: "bikini", legwear: "bare", straps: "up", torso: "bare" } },
    { stage: 1, slots: { outer: "off", top: "bikini", legwear: "bare", straps: "up", torso: "bare" } },
    { stage: 2, slots: { outer: "off", top: "bikini", legwear: "bare", straps: "up", torso: "bare" } },
    { stage: 3, slots: { outer: "off", top: "bikini", legwear: "bare", straps: "up", torso: "bare" } },
    // The day ends at stage 3 (47000); stage 4 aliases the finale frame for anything indexing 0..4.
    { stage: 4, slots: { outer: "off", top: "bikini", legwear: "bare", straps: "up", torso: "bare" } },
  ],
  safeLines: [
    [
      "Микро-бикини, прозрачные шпильки — вот и весь костюм, и я в нём сижу ровно так, как вы просили, чат~",
      "Стрим начался, и двигается только поза: камера ближе, чем вчера, а костюм ровно тот же~",
    ],
    [
      "Микро-бикини — и это весь костюм, чат. Снимать нечего, поэтому дальше двигается только поза и ваша полоска сабов~",
      "Нога вытянута в вебку, стопа крупнее головы, ладони на своих бёдрах. Я сидела так специально, не надо делать вид, что случайно.",
    ],
    [
      "Обе ноги на подлокотнике, ступни у самой линзы, руки у меня на лодыжке. Тридцать три тысячи, чат, и я их отработала~",
      "Шпильки прозрачные, каблуки неоновые, нога держится на ремешке. Ни одна деталь никуда не денется до сорока тысяч.",
    ],
    [
      "Я на коленях в собственном кресле, спиной к камере, смотрю через плечо. Это поза, а не приглашение — приглашение будет дороже.",
      "Спина длинная, ткань натянута, румянец есть, стыда нет. Сорок тысяч сабов, и я только разогрелась~ ★",
    ],
    [
      "Финал: я наклонилась через спинку кресла. Спасибо за подписки, чат~",
      "Финал: разворот квадратно к вебке, и ближе всего к линзе то, что чат просил с первого дня. Вы дошли, я дошла, все молодцы~ ★ ♥",
    ],
  ],
  guards: { after: [bikiniRule] },
};
