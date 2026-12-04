/**
 * Day 4, «Растяжка с Мией»: one knit kit for the whole stream. Nothing comes off — the ladder escalates the
 * POSE (chair → open hip → vertical split → sunk into the chair), never the wardrobe. The guard's job is to
 * refuse the vocabulary of the earlier days (sheets, fishnets, socks, bodysuits) and any claim that a garment
 * left her body, while letting a promise about a later day and the chat's own negation through.
 */
import type { CostumeDefinition, CostumeGuard } from "../types.ts";

export const yogaRule: CostumeGuard = (line): string | null => {
  if (/простын|сетк|чулк|боди|гольф/i.test(line)) {
    return "names a Day-2/Day-3 garment the yoga kit does not have";
  }
  /**
   * The whole design rule of the yoga day, in code: heat comes from the POSE, so no line may report a
   * garment leaving her body - not the shorts, not the knit top, not "just for a second". Only two
   * escapes are legal: a promise about a later day, and the negation the chat keeps repeating ("ни одной
   * снятой вещи"). This check is deliberately stricter than the shared REMOVAL_TALK hedge above, which
   * exists for the earlier days where undressing IS the ladder.
   */
  const yogaFutureTalk =
    /дальше|следующ|будет|будем|будут|станет|станут|потом|скоро|обеща|до финал|ждём|ждите|не надо|не нужно|не просим|не ждём|если добьёт|когда добьёте|завтра/i.test(
      line,
    );
  const yogaNegation =
    /(ни одной|ни единой|ни одна|ни одного|ноль снят|без единой|ничего не|не снят|не улетел|не улетает|не съехал|не сполз|не сполза|никак не|не раздев|не просим|так и стоит|так и сидит|остаёт|остается|держится)/i.test(
      line,
    );
  const yogaRemovalClaim =
    /(снял[аи]?\b|снята|снято|сняты|сняла|стянул[аи]?\b|стянут|раздел[аи]?\b|раздева|обнажил[аи]?|оголи[аи]?|сорвал[аи]?|сбросил[аи]?|улетел[аи]?|улетает|унесла|полетел[аи]?|остал[аи]?сь? в (одних|одном|одну|белье|трусиках|чулках|носком|носки)|останусь в (одних|одном|белье|трусиках)|в (одних|белье)|без трусиков|без (верх|низа|шорт|топа))/i.test(
      line,
    );
  if (!yogaFutureTalk && !yogaNegation && yogaRemovalClaim) {
    return "claims a garment left her body — the yoga day changes poses, not clothes";
  }
  if (
    !yogaFutureTalk &&
    /шорт\w*[^.!?]{0,16}(снят|снял|сняла|нет|ушл|улетел|долой)|без шорт/i.test(
      line,
    )
  ) {
    return "claims the micro shorts came off — they stay on for the whole yoga day";
  }
  // Bare toes belong to Day 1 and the Day 2 finale; on the mat she stays in her socks.
  if (!yogaNegation && /босиком|босые|голые ступн|голые пальц/i.test(line)) {
    return "claims bare feet while she is in socks on the yoga mat";
  }
  return null;
};

export const YOGA_COSTUME: CostumeDefinition = {
  day: 4,
  key: "yoga",
  name: "растяжка с Мией",
  flags: { yogaKit: true },
  rows: [
    { stage: 0, slots: { outer: "off", top: "tube", legwear: "up", straps: "none", torso: "bare" } },
    { stage: 1, slots: { outer: "off", top: "tube", legwear: "up", straps: "none", torso: "bare" } },
    { stage: 2, slots: { outer: "off", top: "tube", legwear: "up", straps: "none", torso: "bare" } },
    { stage: 3, slots: { outer: "off", top: "tube", legwear: "up", straps: "none", torso: "bare" } },
    // The day ends at stage 3 (26000). Stage 4 is an alias so any code that still indexes 0..4 on a short
    // ladder reads the finale plate instead of crashing into `undefined`.
    { stage: 4, slots: { outer: "off", top: "tube", legwear: "up", straps: "none", torso: "bare" } },
  ],
  safeLines: [
    [
      "Вязаный топ без бретелей, шорты на два размера меньше, носочки — весь мой йога-набор на сегодня, чат~",
      "Разминка началась: я в кресле, руки над головой, и ни одна деталь костюма с меня не сползла~",
    ],
    [
      "Вязаный топ без бретелей, шорты на два размера меньше, руки в замок над головой. Это разминка, чат, а не приглашение~",
      "Кресло под собой я не отпускаю: на нём и будем стоять. Подбородок вверх, спина длинная, дальше — ваши сабы.",
    ],
    [
      "Колено на сиденье, вторая нога вытянута в пол. Это поза на открывание бедра, любой учебник подтвердит. Я просто разминаюсь~",
      "Шорты на месте, носочки тоже, я откинулась назад и смеюсь — потому что вижу, что вы написали в чате.",
    ],
    [
      "Вертикальный шпагат, носочек у волос, две пальца в камеру. Я встала именно так, чтобы вам было видно всё, чат~",
      "Ногу держу руками, спина прогнута, топ натянут до предела. Ни одна резинка никуда не денется до 26000.",
    ],
    [
      "Финал: я в кресле, голени лежат на подлокотниках, ладони у меня на животе. Никуда не встаю — свою часть договора вы выполнили~ ♥",
      "Ноги на подлокотниках, носочки на месте, топ держится на честном натяжении. Смотрите сколько хотите, это ваш стрим~ ★ ♥",
    ],
  ],
  guards: { after: [yogaRule] },
};
