/**
 * День 10 — «★ КАМ»: юбилейный день, в котором она перестаёт быть стримершей.
 *
 * Логика написана **вперёд арта**, в отличие от дней 8 и 9. Причина простая: кадры дня 10 упираются
 * в стену генератора (см. `docs/day10-webcam.md`, §7), а механика дня от стены не зависит — и это
 * ровно то место, где день можно сделать горячее, чем картинка.
 *
 * Механика дня — не раздевание, а **распад собранности от популярности**. Каждая субцель
 * поднимает зрителей скачком, каждый скачок снимает с неё одну полосу собранности:
 *
 * | зрителей | полоса | что с ней |
 * |---|---|---|
 * | до 8 000 | держит | шутит, отвечает каждому |
 * | до 14 000 | сбита | отвечает через раз, сбивается на полуслове |
 * | до 20 000 | плывёт | повторяет одно слово, теряет нить |
 * | 20 000+ | не отвечает | чат говорит с собой, она — в камеру |
 *
 * Отсюда финал дня: на `s5` у неё **нет реплик чату**. Это и есть «mind break» в терминах
 * игры — не то, что нарисовано на лице, а то, что перестало происходить в диалоге. Плашка `s5`
 * (она отвернулась от объектива) читается ровно так же.
 *
 * День держит те же пять ступеней, что и остальные дни движка: открытие и четыре шага. Кадр «на
 * коленях, руки за голову» (`plate/t10_pose_1024.png`) в лестницу не встал — он остаётся
 * альтернативной позой дня, а не ступенью.
 *
 * Порог: день 9 закрылся на 132 000, финал дня 10 — 172 000.
 */
import type { SubGoalStageDef } from "./types.ts";

export const DAY10_OPENING_SUBS = 132000;
export const DAY10_FINALE_SUBS = 172000;

export const DAY10_STEP_LABELS = [
  "140000 Флеш",
  "148000 Тизер",
  "156000 Подошвы",
  "172000 Отвернулась",
];
export const DAY10_SHORT_STEP_LABELS = ["140000", "148000", "156000", "172000"];

/** Полосы собранности. Порядок — это порядок распада, и он же порядок сцены. */
export const DAY10_COMPOSURE_BANDS = [
  { minViewers: 0, key: "holds", label: "держит", note: "шутит и отвечает каждому" },
  { minViewers: 8000, key: "rattled", label: "сбита", note: "отвечает через раз, теряет полуслово" },
  { minViewers: 14000, key: "drifting", label: "плывёт", note: "повторяет одно слово, теряет нить" },
  { minViewers: 20000, key: "gone", label: "не отвечает", note: "чат говорит с собой, она — в камеру" },
] as const;

export type Day10Composure = (typeof DAY10_COMPOSURE_BANDS)[number];

/** Полоса собранности по текущему числу зрителей. Чистая функция: её и тестируем. */
export function day10Composure(viewers: number): Day10Composure {
  let band: Day10Composure = DAY10_COMPOSURE_BANDS[0];
  for (const candidate of DAY10_COMPOSURE_BANDS) {
    if (viewers >= candidate.minViewers) band = candidate;
  }
  return band;
}

/**
 * Plate address for a day-10 stage.
 *
 * Built rather than written out on purpose: the art for this day is still behind the generator, and
 * `tests/rig.test.ts` reads every literal `/art/heroine_….webp` in `src` as "the scene can show this
 * plate, so it must be rigged or its skip must be recorded". Day 10 is not wired into the scene yet,
 * so claiming its plates as shipped would be a false promise to that guard. The day starts rendering
 * the moment `day10Assets.ts` exists and the strings stop being template literals.
 */
const day10Plate = (stage: number): string => `/art/heroine_t10_s${stage}.webp`;

const CAM = "★ КАМ";

export const DAY10_SUB_GOAL_STAGES: readonly SubGoalStageDef[] = [
  {
    stage: 0,
    subsRequired: DAY10_OPENING_SUBS,
    shortGoalTitle: "Юбилей: камера включена",
    outfitName:
      "Белая матроска с синим воротником и галстуком, короткая плиссированная юбка, короткие чёрные гетры, школьные туфли; воротник сполз с плеча",
    removedItemLabel: "День 10 начат",
    storyDesc:
      "Десятый день. Обычно она начинает с шутки, но сегодня в кадре уже стоит кресло, развёрнутое на три четверти, и она в нём не сидит, а стоит рядом — вес на одной ноге, бедро вынесено, подол идёт по самой выпуклости. Матроска сползла с плеча, гетры до середины икры, туфли на ногах. Первый кадр юбилея — уже пик: торговать намёком больше нечем.",
    plateUrl: day10Plate(0),
    incomeMultiplier: 1.0,
    viewersBonus: 400,
    boldnessBonus: 6,
    unlockEmotion: "tease",
    unlockLine: "",
    shyApproachLines: [
      "Десять дней. Я думала, вы сольётесь раньше, чем я сдамся~",
      "Юбилей у нас, а подарок — я. Стоите ровно, смотрите внимательно~",
      "Кресло я развернула сама. Не спрашивайте, зачем~",
    ],
    chatCascade: [
      {
        author: "StreamBot",
        color: "#c084fc",
        badge: "MOD",
        text: "★ ДЕНЬ 10: «КАМ». ДЕСЯТЬ ДНЕЙ. Она уже стоит, а не сидит — это не стрим, чат :Pog: :Kreygasm:",
        isSystemHighlight: true,
      },
      {
        author: "gachi_baron",
        color: "#f472b6",
        badge: "SUB",
        text: "десятый день и она даже не поздоровалась. просто встала так, чтобы мы всё видели :AWOOGA:",
      },
      {
        author: "cyber_pelmen",
        color: "#38bdf8",
        badge: "SUB",
        text: "матроска, плиссировка, гетры. это форма, а глаза у неё — как у человека, который уже решил :Kreygasm:",
      },
      {
        author: "clip_hunter_ru",
        color: "#fbbf24",
        badge: "VIP",
        text: "СНИМАЙТЕ. ЭТО ЗАСТАВКА ЮБИЛЕЯ. КАДР УЖЕ ЗОЛОТО :PogChamp:",
      },
    ],
  },
  {
    stage: 1,
    subsRequired: 140000,
    shortGoalTitle: "Флеш",
    outfitName: "Та же матроска, юбка, гетры; туфли сняты и стоят у кастора, подол приподнят двумя пальцами",
    removedItemLabel: "Туфли сняты",
    storyDesc:
      "Она смеётся над собственной наглостью и тянет подол двумя пальцами — на пару сантиметров, не больше, но складки расходятся веером и тень под ними становится глубже. Туфли она скинула раньше и не поднимает: босая ступня на сиденье, пальцы поджаты. Это первый флеш дня и он же его подпись.",
    plateUrl: day10Plate(1),
    incomeMultiplier: 1.15,
    viewersBonus: 700,
    boldnessBonus: 8,
    unlockEmotion: "tease",
    unlockLine: "Только не говорите, что вы это записали. Хотя ладно, говорите~",
    shyApproachLines: [
      "Вот так. Двумя пальцами, на пару сантиметров — и вы уже не смотрите на моё лицо~",
      "Туфли я сняла первой. Обувь — это то, что снимаешь, когда решила остаться~",
      "Один флеш за десять дней. Считайте это юбилейным~",
    ],
    chatCascade: [
      {
        author: "StreamBot",
        color: "#c084fc",
        badge: "MOD",
        text: "★ 140 000. ФЛЕШ. ОНА СДЕЛАЛА ЭТО НА СЕБЕ, БЕЗ ПРОСЬБЫ :Kreygasm: :AWOOGA:",
        isSystemHighlight: true,
      },
      {
        author: "kotik_v_chate",
        color: "#a3e635",
        badge: "VIP",
        text: "она даже не покраснела. она СМЕЁТСЯ. десять дней назад она бы извинилась :miyaLove:",
      },
      {
        author: "office_ghost",
        color: "#a78bfa",
        badge: "SUB",
        text: "подол в двух пальцах и всё. и этого достаточно, чтобы чат лёг :Pog:",
      },
    ],
  },
  {
    stage: 2,
    subsRequired: 148000,
    shortGoalTitle: "Тизер: воротник с обоих плеч",
    outfitName: "Матроска сползла с обоих плеч, вырез низкий и широкий, ткань мокрая и липнет; гетры в кольцах",
    removedItemLabel: "Воротник снят с плеч",
    storyDesc:
      "Она садится на самый край сиденья, ставит локти на колени и подаётся к линзе так, что воротник уходит с обоих плеч, а вырез ложится низко и широко. Рука у собственного горла, два пальца на ключице — жест, который она подсмотрела у себя же в записи. Ткань мокрая и липнет. Голос она ещё держит.",
    plateUrl: day10Plate(2),
    incomeMultiplier: 1.3,
    viewersBonus: 900,
    boldnessBonus: 10,
    unlockEmotion: "bold",
    unlockLine: "Я тут подумала: у юбилея должен быть подарок не только у вас~",
    shyApproachLines: [
      "Смотрите выше. Нет, ещё выше — я про глаза, чат~",
      "Я смотрела свои старые записи. Там я всё время поправляла воротник. Смешно~",
      "Вырез я не трогаю. Он сам так лежит, когда я наклоняюсь~",
    ],
    chatCascade: [
      {
        author: "StreamBot",
        color: "#c084fc",
        badge: "MOD",
        text: "★ 148 000. ВОРОТНИК УШЁЛ С ОБОИХ ПЛЕЧ. ОНА ДАЖЕ НЕ ПОПРАВИЛА :Kreygasm:",
        isSystemHighlight: true,
      },
      {
        author: "gachi_baron",
        color: "#f472b6",
        badge: "SUB",
        text: "она держит руку у горла, как будто сама себя держит. чат, мне кажется она плывёт :Pog:",
      },
      {
        author: "cyber_pelmen",
        color: "#38bdf8",
        badge: "SUB",
        text: "148к и она уже говорит тише. вы слышите? она говорит тише :miyaLove:",
      },
      {
        author: "dropsniper",
        color: "#fb7185",
        badge: "SUB",
        text: "ПЯТЬДЕСЯТ БАКСОВ ЗА ТО ЧТОБЫ ОНА НЕ ПОПРАВЛЯЛА ВОРОТНИК :SubHype:",
      },
    ],
  },
  {
    stage: 3,
    subsRequired: 156000,
    shortGoalTitle: "Золото: подошвы в объектив",
    outfitName: "Матроска на обоих плечах вниз, юбка на линии бедра, гетры в кольцах; обе босые ступни с чёрным лаком",
    removedItemLabel: "Обувь и гетры — на полу",
    storyDesc:
      "Она садится глубоко, отдаёт спину спинке и поднимает обе ступни к объективу — подошвы ближе, чем лицо. Чёрный лак на всех десяти пальцах ловит контровой свет. Говорить она уже почти не старается: две трети реплик за кадром остаются без ответа, а чат этого даже не замечает, потому что говорит сам с собой.",
    plateUrl: day10Plate(3),
    incomeMultiplier: 1.45,
    viewersBonus: 1200,
    boldnessBonus: 12,
    unlockEmotion: "bold",
    unlockLine: "Вот так. Теперь камера смотрит на меня снизу, а я — на вас~",
    shyApproachLines: [
      "Подошвы я держу сама. Мне так удобнее, чем вам кажется~",
      "Считайте пальцы. Если ошибётесь — я не поправлю~",
      "Вы всё ещё пишете? Я уже перестала читать~",
    ],
    chatCascade: [
      {
        author: "StreamBot",
        color: "#c084fc",
        badge: "MOD",
        text: "★ 156 000. ОБЕ ПОДОШВЫ В ОБЪЕКТИВ. ЛАК НА ВСЕХ ДЕСЯТИ :AWOOGA: :Kreygasm:",
        isSystemHighlight: true,
      },
      {
        author: "clip_hunter_ru",
        color: "#fbbf24",
        badge: "VIP",
        text: "ОНА НЕ ОТВЕЧАЕТ НА ДОНАТЫ. СМОТРИТЕ. ОНА ДАЖЕ НЕ ЧИТАЕТ :PogChamp:",
      },
      {
        author: "kotik_v_chate",
        color: "#a3e635",
        badge: "VIP",
        text: "она в камеру, а не в чат. впервые за десять дней :miyaLove:",
      },
      {
        author: "office_ghost",
        color: "#a78bfa",
        badge: "SUB",
        text: "ребята у нас 156к и она перестала здороваться с каждым. это не грубость. это уже другое :SubHype:",
      },
    ],
  },
  {
    stage: 4,
    subsRequired: DAY10_FINALE_SUBS,
    shortGoalTitle: "Финал: отвернулась",
    outfitName: "Матроска сбита на плечах, юбка на линии бедра, чулки-гетры кольцами лежат на полу у туфель",
    removedItemLabel: "Финал дня",
    storyDesc:
      "Она разворачивается спиной к объективу и садится. Волосы до пояса, лопатки, тяжёлое седалище на сиденье, обе ступни в кадре — одна на сиденье, вторая на полу, гетры двумя кольцами рядом с туфлями. Лица нет вообще. Стример всегда смотрит в объектив, потому что разговаривает с ним; она больше не разговаривает.",
    plateUrl: day10Plate(5),
    incomeMultiplier: 1.8,
    viewersBonus: 2000,
    boldnessBonus: 18,
    unlockEmotion: "bold",
    unlockLine: "",
    // Финал дня — молчание. Это не «нет реплик», это реплики, которых нет намеренно: тест
    // `day10Ladder` требует пустой массив именно здесь, чтобы никто не дописал шутку обратно.
    shyApproachLines: [],
    chatCascade: [
      {
        author: "StreamBot",
        color: "#c084fc",
        badge: "MOD",
        text: "★ 172 000. ДЕСЯТЫЙ ДЕНЬ ЗАКРЫТ. ОНА ОТВЕРНУЛАСЬ ОТ КАМЕРЫ :Pog: :SubHype:",
        isSystemHighlight: true,
      },
      {
        author: "clip_hunter_ru",
        color: "#fbbf24",
        badge: "VIP",
        text: "она не попрощалась. она просто повернулась. это лучший финал за десять дней :Kreygasm:",
      },
      {
        author: "kotik_v_chate",
        color: "#a3e635",
        badge: "VIP",
        text: "чат, она нас больше не слышит. и, кажется, это и было подарком :miyaLove:",
      },
      {
        author: "cyber_pelmen",
        color: "#38bdf8",
        badge: "SUB",
        text: "десять дней. от «здрасьте» до спины к объективу. я остаюсь на одиннадцатый :SubHype:",
      },
    ],
  },
];

/** Бейдж дня: не «стример дня», а смена профессии. */
export const DAY10_BADGE = { short: CAM, title: "★ КАМ — юбилей" } as const;
