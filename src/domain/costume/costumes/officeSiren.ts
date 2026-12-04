/**
 * День 9, «офисная сирена»: белая блузка, юбка на молнии, один чулок-сетка и босиком. Обуви нет ни на
 * одном кадре — она ушла из офиса ровно в том виде, в котором чат её и застал.
 *
 * Как день 5, этот день ничего не снимает: гардероб один и тот же на всех пяти кадрах, растёт только
 * поза — ноги на подлокотнике → таз за краем → колени на сиденье (золото) → задний три-четверти →
 * подошва в углу. Поэтому строки в защите — про позу и обувь, а не про вещи.
 *
 * Кадры идут от s1 к s5; s0 — заставка эфира (`DAY9_OPEN_PLATE`).
 */
import type { CostumeDefinition, CostumeGuard } from "../types.ts";

/**
 * Правило дня.
 *
 * 1. Обуви нет: любая фраза о туфлях, шпильках или «я обулась» описывает кадр, которого не рисовали.
 * 2. Вещи остаются: блузка и юбка на ней во всех пяти кадрах, поэтому «юбка улетела» — ложь о кадре.
 *    Прошлое («я расстегнула юбку») — рассказ о движении, и он разрешён.
 */
export const officeRule: CostumeGuard = (line, _w, ctx): string | null => {
  const futureTalk =
    /дальше|следующ|будет|будем|будут|станет|станут|потом|скоро|обеща|до финал|ждём|ждите|если добь|когда добьёте|завтра|в другой стрим/i.test(
      line,
    );
  const negation = /(ни разу|ни одной|не снял|не снимал|не снята|босиком|без обуви|не обувал|разута|не надева)/i.test(line);
  if (!negation && /туфл|шпильк|босоножк|кроссовк|каблук|обулась|на каблуках/i.test(line)) {
    return "names footwear on a day whose every plate is barefoot — she left the office without shoes";
  }
  if (ctx.removal || futureTalk || negation) return null;
  if (
    /юбк\w*[^.!?]{0,20}(улетел|снят|сорвал|скинул|в углу|на полу)|блузк\w*[^.!?]{0,20}(улетел|снят|сорвал|скинул|в углу|на полу)/i.test(
      line,
    )
  ) {
    return "claims a garment left her body — the office blouse and skirt stay on for all five frames, only lower";
  }
  return null;
};

export const OFFICE_SIREN_COSTUME: CostumeDefinition = {
  day: 9,
  key: "office_siren",
  name: "офисная сирена",
  flags: {},
  rows: [
    // s1: bare foot on the seat, blouse off one side, skirt zipped — the office uniform, already open.
    { stage: 0, slots: { outer: "off", top: "camisole", legwear: "bare", torso: "bare", footwear: "none" } },
    // s2: legs over the armrest, both soles in the frame.
    { stage: 1, slots: { outer: "off", top: "camisole", legwear: "bare", torso: "bare", footwear: "none" } },
    // s3: hips off the cushion, shoulder blades down, both soles to the lens.
    { stage: 2, slots: { outer: "off", top: "camisole", legwear: "bare", torso: "bare", footwear: "none" } },
    // s4: the gold frame — knees on the seat, hips back on the heels, face over the shoulder.
    { stage: 3, slots: { outer: "off", top: "camisole", legwear: "bare", torso: "bare", footwear: "none" } },
    // s5: the finale — back three-quarters, hips up, the near sole big in the low corner.
    { stage: 4, slots: { outer: "off", top: "camisole", legwear: "bare", torso: "bare", footwear: "none" } },
  ],
  safeLines: [
    [
      "Откинулась, руки за головой, ноги заброшены — обуви на мне нет, я из офиса так и ушла~",
      "Блузка на одном боку, юбка на молнии, сетка на одной ноге. Перерыв, который вы мне оплатили~",
    ],
    [
      "Обе ноги в V, босые ступни в объектив, блузка раскрыта — и юбку я не поправила~",
      "Сетка только на одной ноге, вторая босая. Так и задумано, чат~",
    ],
    [
      "Колени на сиденье, наклон к самой камере, спина в дугу — золото дня~",
      "Ладонь на подлокотнике, блузка раскрыта, и я всё ещё в ней~",
    ],
    [
      "Развернулась спиной, лицо через плечо, блузка на локтях — и я её не поправляю~",
      "Спина открыта целиком, юбка на молнии на бёдрах. Кадр держится на одном повороте головы~",
    ],
    [
      "Лежу поперёк кресла, голова на подлокотнике, обе подошвы в камеру — и я молчу~",
      "Юбка выше бёдер, сетка на дальнем подлокотнике. Всё, что вы видите, я сделала сама~",
    ],
  ],
  guards: { after: [officeRule] },
};
