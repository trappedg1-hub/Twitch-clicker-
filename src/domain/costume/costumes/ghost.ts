/**
 * Day 3, «призрачная стримерша»: a bed sheet over a glossy bodysuit and full fishnets, and the sheet is the
 * reveal mechanic, so its state is tracked like a garment.
 *
 * Two halves on purpose: the sheet rules run BEFORE the shared garment rules (the sheet's own verdicts win on
 * words they share), and the fishnet rules run AFTER them. That split is the only thing the costume needs from
 * the engine — see `CostumeGuards` in `types.ts`.
 */
import type { CostumeDefinition, CostumeGuard } from "../types.ts";

/** Everything the sheet can be accused of, plus the three garments this costume does not own. */
export const ghostSheetRule: CostumeGuard = (line, w, ctx): string | null => {
  if (/худи/i.test(line)) return "the ghost costume has no hoodie";
  if (/гольф/i.test(line) && !ctx.removal)
    return "the ghost costume has fishnets, not golf socks";
  if (
    /^(?!(.*\bне\b)).*(платье|платьиц|юбк|сарафан|халат|пижам)/i.test(line) &&
    !ctx.removal
  ) {
    return "calls the cut-down sheet a dress";
  }
  const sheet = w.sheet ?? "veil";
  const sheetTalk = /простын|полотенц|ткан|дырк/i.test(line);
  // "Полностью" only counts as a coverage claim next to a covering verb - "живот открыт полностью"
  // is a reveal claim, and must not be filtered as if she said the opposite.
  const claimsCovered =
    /(полност\w*|целиком|абсолютно)[^.!?]{0,18}(закрыт|закрыв|спрятан|спрятал|скрыт|скрыва|укутан|закутан|под ткан|под простын)|(ничего не видно|не видно соверш|вся скрыт|полностью скрыт)/i.test(
      line,
    );
  // Three states belonged to the old sliced ladder (a slipped shoulder, a drum-taut sheet, a hem
  // cut short on one side). None of the five frames shows them, so no line may claim them.
  const claimsShoulderSlip =
    /сполз[^.!?]{0,16}(плеч|набок)|с одного плеча|оголи[^.!?]{0,12}плечо|голое плечо|открыто плечо|плечо открыто/i.test(
      line,
    );
  const claimsTaut =
    /обтяж|натянута как чехол|натянул[аи]? (ткан|простын)|затянул[аи]? (ткан|простын)|силуэт под ткан/i.test(
      line,
    );
  const claimsCape = /как плащ|плащ\b|накидк\w* на плеч/i.test(line);
  const claimsHemLift =
    /подол|задрал|задерл|поднял[аи]? (ткан|простын)/i.test(line);
  // Previewing the next goal ("дальше будет плащ") is not a claim about the current plate.
  const futureTalk =
    /дальше|следующ|будет|будем|будут|станет|станут|потом|скоро|обеща|до финал|ждём|ждите|цел[ьию] (до|на)/i.test(
      line,
    );
  if (sheetTalk && !ctx.removal && !futureTalk) {
    if (sheet === "veil" && claimsHemLift) {
      return "claims a lifted hem while the sheet still hangs at her chest";
    }
    if (
      sheet !== "veil" &&
      sheet !== "hemLift" &&
      claimsHemLift &&
      sheet !== "off"
    ) {
      return "claims the hem is still held up after the sheet left her body";
    }
    if (sheet !== "veil" && claimsCovered)
      return "claims the sheet still hides her after it moved";
    if (claimsShoulderSlip)
      return "the sheet never slips off one shoulder on this ladder";
    if (claimsTaut)
      return "claims a stretched-tight sheet these frames never show";
    if (sheet !== "cape" && claimsCape)
      return "the sheet only becomes a cape at the finale";
    if (
      sheet === "off" &&
      /простын\w*[^.!?]{0,18}(на мне|надета|одет|накинут|на плечах)/i.test(
        line,
      )
    ) {
      return "claims to wear the sheet in the frame where it is in the air";
    }
    if (
      sheet === "hood" &&
      /простын\w*[^.!?]{0,14}(торс|тело|груд|живот|бёдра|бедра)/i.test(line)
    ) {
      return "claims the sheet covers her body while it is only a hood";
    }
  }
  return null;
};

/** The fishnets stay on for the whole day, over the legs AND the instep — so is the sole. */
export const ghostFishnetsRule: CostumeGuard = (line, w, ctx): string | null => {
  // The fishnets are this costume's permanent legwear: never claim they came off, never claim bare legs.
  // The rule runs only on the ghost costume, so the `w.day === 3` guard it used to carry is gone — that is one
  // fewer place where adding a costume could mean editing a rule.
  if (w.fishnets && /сетк|чулк|ступн|пальц|пяток|носок/i.test(line)) {
    if (
      /без сетк|сетк[ауи]? (снят|нет|ушл|улетел)|голые ноги|ноги без/i.test(
        line,
      ) &&
      !ctx.removal
    ) {
      return "claims the fishnets are off while they are on all day";
    }
    // Full stockings: the net runs over the instep to the toes. "Голая стопа" contradicts the plate.
    if (
      /(ступн|пяток|пальц\w* (ног|ступен)|подошв)[^.!?]{0,18}(голы|без сетк|нат\b)/i.test(
        line,
      )
    ) {
      return "claims a bare foot while the fishnet covers it down to the toes";
    }
  }
  return null;
};

export const GHOST_COSTUME: CostumeDefinition = {
  day: 3,
  key: "ghost",
  name: "призрачная стримерша",
  flags: { fishnets: true },
  rows: [
    { stage: 0, slots: { outer: "off", top: "bodysuit", legwear: "fishnets", straps: "none", torso: "bare", drape: "veil" } },
    { stage: 1, slots: { outer: "off", top: "bodysuit", legwear: "fishnets", straps: "none", torso: "bare", drape: "hemLift" } },
    { stage: 2, slots: { outer: "off", top: "bodysuit", legwear: "fishnets", straps: "none", torso: "bare", drape: "hood" } },
    { stage: 3, slots: { outer: "off", top: "bodysuit", legwear: "fishnets", straps: "none", torso: "bare", drape: "off" } },
    { stage: 4, slots: { outer: "off", top: "bodysuit", legwear: "fishnets", straps: "none", torso: "bare", drape: "cape" } },
  ],
  safeLines: [
    [
      "Белая простыня, две кривые дырки для глаз и улыбка в одной из них. Бу! — и всё, костюм готов~",
      "Ткань на голове и на плечах, а живот и ноги в сетке вы видите сами. Я не пряталась, я стилизовалась~",
    ],
    [
      "Я подняла подол, потому что шуршит и мешается. Ну и живот открыт, да, я вижу, чат, я не слепая~",
      "Смотрите ниже ткани: боди, талия, сетка. Это не случайность, это монтаж кадра, я его специально сделала.",
    ],
    [
      "Ткань осталась только на голове, поэтому видно всё. Я взрослая и не скажу «случайно», я скажу «костюм».",
      "Ножки на столе, капюшон из простыни, ступни в сетке целиком. Призрак выехал на позу, чат~",
    ],
    [
      "Бу! — и простыня в воздухе. Да, я её сама сорвала. Нет, я её не потеряла, она была у меня в руках.",
      "Ткань улетела вверх, костюм остался на мне. Лучший кадр стрима, и вы его уже нарезали на клипы~",
    ],
    [
      "Финал: простыня уехала за спину как плащ, боди и сетка — на камеру. Я красивая, и мне не страшно~ ★ ♥",
      "Корточки на кресле, колени врозь, ступни в сетке целиком. Дразнюсь официально, по договору с эфиром~ ♥",
    ],
  ],
  guards: { before: [ghostSheetRule], after: [ghostFishnetsRule] },
};
