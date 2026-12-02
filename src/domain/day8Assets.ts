/**
 * День 8 — «кигуруми»: реестр готовых ассетов дня.
 *
 * Здесь только данные: шесть кадров, которые прошли бар и утверждены, ровно как у дня 9. Дня 8 в
 * движке нет — ни `startDay8`, ни саб-целей, ни диалогов; по ходу перерисовки работа шла только с
 * ассетами, и игровая логика придёт отдельным шагом. Поэтому модуль не импортирует ни движок, ни
 * сцену, ни чат.
 *
 * Кадры — 1024×1526 RGBA WebP в `public/art`, снятые хромакеем из утверждённых рендеров 848×1264
 * (`scripts/key_plate.py`) и зарегистрированные в `public/art/manifest.json`
 * (`scripts/art_manifest.py`). Источники, промты и полные строки бара лежат в
 * `deliverables/day8/redraw/approved.json`.
 *
 * Лестница дня читается сверху вниз: кигуруми распахнут на сиденье → капюшон и молния → комплект
 * кружева в ключе → поза боком на сиденье → спина в три четверти (золото) → ракурс снизу сзади, когда
 * от кигуруми осталось только кольцо на бёдрах.
 *
 * Что здесь важно как арт-директорская запись: горячее в этом дне берётся не словами, а одним
 * элементом на кадр — свет сквозь ажур, тень под складкой, подъём на носки, ракурс. См. §22 и §25 в
 * `docs/filter-map.md`.
 */

export type Day8StageId = "s0" | "s1" | "s2" | "s3" | "s4" | "s5";

export interface Day8Plate {
  /** ключ кадра в approved.json */
  id: Day8StageId;
  /** 0..5 — позиция в лестнице дня */
  index: number;
  /** что грузит игра */
  plateUrl: string;
  /** состояние гардероба на этот кадр */
  wardrobe: string;
  /** один горячий элемент кадра — по правилу §22, ровно один */
  light: string;
  /** одна строка про то, что в кадре — для превью и для будущей саб-цели */
  note: string;
  /** s4 — золотой кадр дня: эталон открытости и фан-сервиса */
  gold: boolean;
}

export const DAY8_ID = 8;
export const DAY8_TITLE = "День 8 — кигуруми";

export const DAY8_PLATES: readonly Day8Plate[] = [
  {
    id: "s0",
    index: 0,
    plateUrl: "/art/heroine_t8_s0.webp",
    wardrobe: "kigurumi_open_at_the_knees",
    light: "обе босые подошвы в объектив",
    note: "база дня: кигуруми распахнут широко, она низко в сиденье, колени подняты и разведены, кружевной край у горла",
    gold: false,
  },
  {
    id: "s1",
    index: 1,
    plateUrl: "/art/heroine_t8_s1.webp",
    wardrobe: "kigurumi_hood_up_three_teeth",
    light: "взгляд из-под капюшона",
    note: "s1: капюшон с ушками поднят, подбородок опущен, три зуба молнии раскрыты, кружевной воротник целый",
    gold: false,
  },
  {
    id: "s2",
    index: 2,
    plateUrl: "/art/heroine_t8_s2.webp",
    wardrobe: "kigurumi_unzipped_to_the_waist",
    light: "кружево читается на просвет целиком",
    note: "s2: кигуруми расстёгнут до талии и распахнут, весь комплект кружева в ключе — верх, полоса у горла, повязки на руках, подвязки",
    gold: false,
  },
  {
    id: "s3",
    index: 3,
    plateUrl: "/art/heroine_t8_s3.webp",
    wardrobe: "kigurumi_off_both_shoulders",
    light: "кружево по ягодице на просвет",
    note: "s3: боком на сиденье, одно колено поднято, вторая босая ступня на полу, подбородок на плече, кигуруми как роба с обоих плеч",
    gold: false,
  },
  {
    id: "s4",
    index: 4,
    plateUrl: "/art/heroine_t8_s4.webp",
    wardrobe: "kigurumi_ring_at_the_hips",
    light: "ажур сквозь кожу по всей линии бока",
    note: "s4 — золотой кадр: спина в три четверти, оборот через плечо, кольцо джерси на бёдрах, обе ступни на подушке, база кресла в кадре",
    gold: true,
  },
  {
    id: "s5",
    index: 5,
    plateUrl: "/art/heroine_t8_s5.webp",
    wardrobe: "kigurumi_at_one_hip_legs_to_the_lens",
    light: "ближняя босая ступня крупно в объектив",
    note: "s5: лежит в кресле, одна кисть в волосах, обе ноги вытянуты прямо в объектив, пижама стянута вбок и бедро открыто, стопа в нижнем углу крупнее второй — финал дня",
    gold: false,
  },
];

export const DAY8_PLATE_URLS: readonly string[] = DAY8_PLATES.map(p => p.plateUrl);

/** Кадр по позиции в лестнице; вне 0..5 — undefined, а не бросок. */
export function getDay8Plate(index: number): Day8Plate | undefined {
  return DAY8_PLATES.find(p => p.index === index);
}

/** Кадр по ключу ступени. */
export function getDay8PlateById(id: Day8StageId): Day8Plate | undefined {
  return DAY8_PLATES.find(p => p.id === id);
}

/** Золотой кадр дня — эталон, с которого судят остальные. */
export function getDay8Gold(): Day8Plate {
  const gold = DAY8_PLATES.find(p => p.gold);
  if (!gold) throw new Error("day 8 has no gold frame — s4 must carry it");
  return gold;
}
