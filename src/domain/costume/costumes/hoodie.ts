/**
 * Days 1 and 2, the hoodie family: the original stream. Sexy here is a bottle episode — one oversize hoodie, one
 * pair of leggings, one pair of socks, and a ladder that takes them down one at a time. Neither day has a rule
 * of its own: every word these costumes can be accused of is judged by the shared rules in `shared.ts`,
 * which is exactly the shape a costume with no gimmick should have.
 *
 * Day 1: hoodie + leggings + crew socks → socks off → leggings off → crop tee → bralette.
 * Day 2: hoodie → tee (knee-highs still pulled up) → camisole + hoodie tied on the waist → straps down and the
 *        hoodie hanging behind her → bra-top finale with bare feet.
 */
import type { CostumeDefinition } from "../types.ts";

export const HOODIE_DAY_1: CostumeDefinition = {
  day: 1,
  key: "hoodie",
  name: "первый стрим",
  flags: {},
  rows: [
    { stage: 0, slots: { outer: "on", top: "underHoodie", legwear: "leggings+up", straps: "up", torso: "covered" } },
    { stage: 1, slots: { outer: "on", top: "underHoodie", legwear: "leggings+gone", straps: "up", torso: "covered" } },
    { stage: 2, slots: { outer: "on", top: "underHoodie", legwear: "bare", straps: "up", torso: "covered" } },
    { stage: 3, slots: { outer: "off", top: "tee", legwear: "bare", straps: "up", torso: "bare" } },
    { stage: 4, slots: { outer: "off", top: "bra", legwear: "bare", straps: "down", torso: "bare" } },
  ],
  safeLines: [
    [
      "Ой!.. Я пока вся в этом огромном худи, поэтому краснею просто от взгляда в камеру, а не от смелости~",
      "Не-не, в худи меня трогать нельзя — я в нём как в коконе, и мне так спокойнее!",
    ],
    [
      "Х-холодно... босые ноги свешиваю с кресла и делаю вид, что мне совсем не волнительно~",
      "Ступни спрятала под себя, худи натянула — и всё равно чувствую, что чат смотрит именно туда!",
    ],
    [
      "В одном худи и с голыми ногами... чат, вы точно не планируете заставлять меня снимать и его?!",
      "Ноги совсем голые, я их вжала в кресло — так, по крайней мере, меньше горит~",
    ],
    [
      "Кроп-тишка, голый живот и весь чат в объективе... я дышу, всё хорошо, это просто эфир!",
      "Ткань короткая, поэтому каждое ваше «милая» ощущается как сквозняк~",
    ],
    [
      "В одном чёрном бралетте, наклонилась к вебке — и, кажется, мне это нравится. Страшно, но нравится~",
      "Я сама так села и сама смотрю в камеру. Никаких носочков, никаких отговорок, чатик~ ★ ♥",
    ],
  ],
  guards: {},
};

export const HOODIE_DAY_2: CostumeDefinition = {
  day: 2,
  key: "hoodie",
  name: "второй стрим",
  flags: {},
  rows: [
    { stage: 0, slots: { outer: "on", top: "underHoodie", legwear: "up", straps: "up", torso: "covered" } },
    { stage: 1, slots: { outer: "off", top: "tee", legwear: "up", straps: "up", torso: "covered" } },
    { stage: 2, slots: { outer: "waist", top: "camisole", legwear: "gathered", straps: "up", torso: "covered" } },
    // She yanked the knee-highs back up at 2500 (see t2_day2_s3_v3) — the only thing she could rescue.
    { stage: 3, slots: { outer: "behind", top: "camisole", legwear: "up", straps: "down", torso: "bare" } },
    { stage: 4, slots: { outer: "behind", top: "bra", legwear: "bare", straps: "down", torso: "bare" } },
  ],
  safeLines: [
    [
      "Я в оверсайз худи через голову, и гольфы натянуты до колена — сегодня так просто ничего не спадёт!",
      "Худи на мне, гольфы натянуты, руки в рукавах... чат, вы серьёзно собираетесь всё это снять?",
    ],
    [
      "Худи уехало за кадр, осталась серая майка — и гольфы я натянула как надо, специально для вас... то есть для тепла!",
      "Майка коротковата, гольфы туго натянуты, и я делаю вид, что совершенно не волнуюсь~",
    ],
    [
      "Худи завязано на талии, топ на бретелях, гольфы собраны внизу — чат, вы же не думали, что я всё это просто так надела?",
      "Узел на талии затянула сама, а я держу лицо. Топ на бретелях, гольфы у щиколоток — всё по вашему коварному плану~",
    ],
    [
      "Обе лямки съехали на плечи, худи висит за спиной... и я сижу так близко к камере, как сама захотела~",
      "Лямки я не подниму. Гольфы пока на месте — и это единственное, что ещё стоит между вами и финалом~",
    ],
    [
      "Всё: топ снят, гольфы улетели, я на коленях у самой камеры. Пять тысяч сабов, чат — ты получил меня раскрепощённую~ ★ ♥",
      "Босые ступни на сиденье, худи на локтях, и я улыбаюсь в объектив. Вчера бы сгорела — сегодня прошу смотреть~ ♥",
    ],
  ],
  guards: {},
};
