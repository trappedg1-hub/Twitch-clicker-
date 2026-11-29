/**
 * Day 6, «Деревенская девочка»: one pair of shrunken denim overalls (four sizes too small, hers from childhood)
 * and a straw hat, worn for the entire stream. Nothing comes off — the escalation is the OBJECT in the frame
 * (cucumber in hands → cucumber in the mouth → an ear of corn in butter) and how close her feet get to the lens.
 *
 * This is the costume that proved the point of the split: its rules are long, specific and live entirely in this
 * file, and the engine does not contain a single line that knows a village exists.
 */
import type { CostumeDefinition, CostumeGuard } from "../types.ts";

export const villageRule: CostumeGuard = (line, w): string | null => {
  const denimFutureTalk =
    /дальше|следующ|будет|будем|будут|станет|станут|потом|скоро|обеща|до финал|ждём|ждите|не надо|не нужно|не просим|если добь|когда добьёте|завтра|в другой стрим|в другой раз|вчера|раньше|в детстве|ранее/i.test(
      line,
    );
  const denimPastTalk =
    /(?<![а-яё])(съел|ел[аи]?|был[аио]?|остал|помню|до стрима|до эфира|начал)/i.test(
      line,
    );
  /**
   * "Ни одной вещи не сняла", "шляпа никуда не делась", "лямию не рву" — saying the outfit is INTACT is
   * the truth of this day, so a negation is never a removal claim.
   */
  const denimNegation =
    /(ни одной|ни единой|ни одна|ни одного|ноль снят|без единой|ничего не|не снял|не снят|не улетел|не съехал|не сполз|не развяз|не расстег|никак не|не раздев|не просим|не трогаю|не рву|так и сидит|так и стоит|остаёт|остается|держится|не сдвину|никуда не|нечего)/i.test(
      line,
    );
  const denimRemovalClaim =
    /(?<![а-яё])(снял|снята|снято|сняты|снима|снимай|стянул|стянут|стягива|раздева|раздел[аи]|обнажи|оголи|сорва|сорв[ау]|сбросил|улетел|улетает|расстегн|развяз|распустил|унесла|полетел|скинь|скидывай|разут|обува)/i.test(
      line,
    );
  if (denimRemovalClaim && !denimNegation && !denimFutureTalk) {
    return "claims a garment left her body — the village day never takes the overalls off, the straps let go by themselves";
  }
  // A second garment is the one thing the plates rule out by absence: she is in the overalls and the
  // hat, over nothing, under nothing. Naming the garment is illegal, saying it is NOT there is the
  // day's whole premise ("под комбинезоном у меня ничего нет, чат"), so an absence clause passes.
  const denimAbsence =
    /(нет|не на|не под|без|ни одной|ни единой|только|не ношу|не надену)[^.!?]{0,22}(футболк|маек|маик|топ|бралет|бра-?топ|бюстг|лифчик|рубашк|кофт|свитер|водолазк|чулк|гольф|сетк|колгот|легинс|куртк|пиджак|жакет|платье|юбк|халат|пижам|бель[ие]|трусик|босоножк|туфл|шпильк|кроссовк|носк)|(футболк|маек|маик|топ|бралет|бюстг|лифчик|рубашк|кофт|чулк|гольф|сетк|колгот|легинс|куртк|платье|юбк|бель[ие]|трусик|шпильк|туфл|носк)[^.!?]{0,16}(нет|не было|не будет|не надета|не надела|не ношу|не ношу|сняты не будут)/i;
  if (
    /(?<![а-яё])(футболк|маек|маик|топ|бралет|бра-?топ|бюстг|лифчик|рубашк|кофт|свитер|водолазк|чулк|гольф|сетк|колгот|легинс|куртк|пиджак|жакет|платье|юбк|халат|пижам|бель[ие]|трусик|босоножк|туфл|шпильк|кроссовк)|(?<![а-яё])(бра|ток)[^.!?]{0,10}(на мне|надета)/i.test(
      line,
    ) &&
    !denimAbsence.test(line)
  ) {
    return "names a garment the village plate does not have — one pair of overalls, one straw hat, nothing else";
  }
  // The hat is on her head in all four frames (pushed back on the crown, over one eye at the gate), so
  // any line that reports it leaving is a lie about the art.
  if (
    /шляп\w*[^.!?]{0,20}(снял|сбросил|улетел|уехала|девается|не на|нет на|дожд|жд|съехал[аи]? с головы)|без шляп|(?<![а-яё])снял[аи]? шляп/i.test(
      line,
    ) &&
    !denimNegation &&
    !denimFutureTalk
  ) {
    return "claims the straw hat left her head — it stays on for every village frame";
  }
  // Strap truth is per frame, and the two states are opposite: at s1/s2 the buckles are closed and the
  // straps sit on her shoulders, at s0/s3 both hang on her forearms. (The shared rule above already
  // vetoes "лямки на месте" while `strapsDown` is true; this half vetoes the opposite direction.)
  if (
    !w.strapsDown &&
    /(?<![а-яё])(лямк|бретел)\w*[^.!?]{0,22}(сполз|съехал|спустил|спущен|висит на предплеч|на предплеч|сорван|оторван|отошли)/i.test(
      line,
    ) &&
    !denimNegation &&
    !denimFutureTalk
  ) {
    return "claims the straps slipped down at a frame where both are buckled on her shoulders";
  }
  // Flip-flops: a stage fact. Copy may only claim bare feet once the plate has none, and may not claim
  // both sandals on while one of them hangs off a single foot.
  const footwear = w.footwear ?? "none";
  if (
    /шлепк|вьетнамк|тапочк|сланц|обут|разут/i.test(line) &&
    !denimNegation &&
    !denimPastTalk
  ) {
    if (footwear === "none" && !denimFutureTalk) {
      return "mentions the flip-flops in the finale frame, where they are out of the picture";
    }
    if (
      footwear === "one" &&
      /обе (ноги|ступни|лапки)|на обеих|оба шлепк|обе шлепк/i.test(line)
    ) {
      return "claims both flip-flops are on while one of them hangs from a single foot";
    }
  }
  if (
    footwear !== "none" &&
    /(?<![а-яё])босиком|босые ноги|босые ступн|голые ступн|голые пальц|без обуви/i.test(
      line,
    ) &&
    !denimNegation
  ) {
    return "claims bare feet while the red flip-flops are still on her feet in this frame";
  }
  // The prop ladder is the day, so a prop may only be named on the plate that carries it. The cucumber
  // is in her hands at 54000 and in her mouth at 61000; the corn and the butter belong to 68000 alone.
  const cucumberHere = w.stage === 0 || w.stage === 2 || w.stage === 3;
  if (
    /огур[еёцч]/i.test(line) &&
    !cucumberHere &&
    !denimPastTalk &&
    !denimFutureTalk &&
    !denimNegation
  ) {
    return `names the cucumber on a village frame that does not hold it (stage ${w.stage})`;
  }
  if (
    /огур[еёцч][^.!?]{0,20}(во рту|в рту)|(?<![а-яё])(во рту|в рту)[^.!?]{0,20}огур[еёцч]/i.test(
      line,
    ) &&
    w.stage !== 3
  ) {
    return "claims the cucumber is in her mouth — only the 61000 frame shows it between her teeth";
  }
  if (
    /(кукуруз|початк|зере[нм]|зёрн)/i.test(line) &&
    w.stage !== 0 && w.stage !== 4 &&
    !denimFutureTalk &&
    !denimNegation
  ) {
    return "names the ear of corn before the finale frame, where it first appears";
  }
  if (
    /масл/i.test(line) &&
    w.stage !== 4 &&
    !denimFutureTalk &&
    !denimNegation &&
    !denimPastTalk
  ) {
    return "claims the butter mess on a frame that has none — the spill is the finale plate only";
  }
  // The bib closes her torso in every frame, so the midriff rule is not enough: overalls talk must stay
  // about the fabric, the seams, the buckles and the buttons (his Rule 7 — strain lives in the stitch).
  if (
    /комбинезон[^.!?]{0,24}(рванул|разорвал|лопнул|треснул)/i.test(line) &&
    !denimNegation
  ) {
    return "claims the denim tore — on these plates every seam holds and only the stitching is stretched";
  }
  return null;
};

export const VILLAGE_COSTUME: CostumeDefinition = {
  day: 6,
  key: "village",
  name: "деревенская девочка",
  flags: { denimKit: true },
  // Each row is written off HIS approved plate, not off the idea:
  //   s0 t136  straps off the shoulders, hat over one eye, flip-flops ON both feet
  //   s1 t141  straps buckled back up, the cucumber held in both hands against her cheek
  //   s2 t147  straps buckled, half a cucumber between her front teeth, ONE flip-flop hanging
  //   s3 t207  straps off again, corn in both hands at her chest, both feet bare and in butter
  //
  // Mind the offset between stage numbers and plate names: stage 0 is the day's opening card (`t6_start_hq`), so
  // stage 1 is `t6_s0` and stage 4 is `t6_s3`. The strap states below follow the plates, not the row order — at
  // stage 1 and stage 4 the straps hang, at stages 2 and 3 they are buckled.
  rows: [
    { stage: 0, slots: { outer: "off", top: "overalls", legwear: "bare", straps: "up", torso: "covered", footwear: "both" } },
    { stage: 1, slots: { outer: "off", top: "overalls", legwear: "bare", straps: "down", torso: "covered", footwear: "both" } },
    { stage: 2, slots: { outer: "off", top: "overalls", legwear: "bare", straps: "up", torso: "covered", footwear: "both" } },
    { stage: 3, slots: { outer: "off", top: "overalls", legwear: "bare", straps: "up", torso: "covered", footwear: "one" } },
    { stage: 4, slots: { outer: "off", top: "overalls", legwear: "bare", straps: "down", torso: "covered", footwear: "none" } },
  ],
  safeLines: [
    [
      "Огурец и кукуруза уже готовы, чат. Начинаем деревенский эфир~",
      "Комбинезон застёгнут, шляпа на голове, шлепки на обеих ногах — деревенский дресс-код соблюдён, чат~",
    ],
    [
      "Лямки висят на предплечьях, шляпа съехала на глаз — вот и весь мой деревенский образ, чат~",
      "Шлепки на обеих ногах, швы натянуты так, что белая строчка читается штрихами. Это мой рабочий вид, чат~",
    ],
    [
      "Огурец держу в обеих руках у самой щеки — лямки застёгнуты, шляпа на месте, и это максимум деревенской смелости, чат~",
      "Огурец в двух руках у щеки, взгляд у меня деловой. Дальше будет дороже, и это не угроза, а расписание~",
    ],
    [
      "Один шлепок висит на ноге, вторая ступня свободна, огурец во рту. Шестьдесят одна тысяча сабов, и я вела этот счёт, а не вы.",
      "Лямки застёгнуты, шляпа на голове, огурец я держу так, как вы просили. Смотрите внимательно, чат~",
    ],
    [
      "Финал: обе ступни в масле, початок у меня в двух руках, комбинезон натянут до последней строчки. Ни одной вещи я не сняла, чат~ ★ ♥",
      "Масло на ногах — это ваша подписка на шестьдесят восемь тысяч, а не авария. Я её честно отработала, теперь смотрите и молча считайте.",
    ],
  ],
  guards: { after: [villageRule] },
};
