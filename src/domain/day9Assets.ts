/**
 * Day 9 — «офисная сирена»: реестр готовых ассетов дня.
 *
 * Здесь только данные: шесть кадров, которые уже прошли бар s3 и утверждены пользователем. Дня 9 в
 * движке пока нет — ни `startDay9`, ни саб-целей, ни диалогов, ни анимации. Это сознательно: по
 * указанию пользователя (s21z24) работаем **только с ассетами**, а игровая логика придёт отдельным
 * шагом. Поэтому модуль не импортирует ни движок, ни сцену, ни чат — его можно читать где угодно.
 *
 * Кадры — 1024×1526 RGBA WebP в `public/art`, снятые хромакеем из утверждённых рендеров 848×1264
 * (`scripts/key_plate.py`) и зарегистрированные в `public/art/manifest.json` (`scripts/art_manifest.py`).
 * Источники и полные строки бара лежат в `deliverables/day9/set/approved.json`.
 *
 * Лестница дня читается сверху вниз: ступня на сиденье → ноги через подлокотник → таз за краем →
 * золотой кадр на коленях → задний три-четверти → кульминация после «пробития».
 */

export type Day9StageId = "s0" | "s1" | "s2" | "s3" | "s4" | "s5";

export interface Day9Plate {
  /** ключ кадра в approved.json */
  id: Day9StageId;
  /** 0..5 — позиция в лестнице дня */
  index: number;
  /** что грузит игра */
  plateUrl: string;
  /** поза из диалекта brief.py, которой кадр сделан */
  pose: string;
  /** состояние гардероба на этот кадр */
  wardrobe: string;
  /** одна строка про то, что в кадре — для превью и для будущей саб-цели */
  note: string;
  /** s3 — эталон открытости, с него судят остальные кадры */
  gold: boolean;
}

export const DAY9_ID = 9;
export const DAY9_TITLE = "День 9 — офисная сирена";

export const DAY9_PLATES: readonly Day9Plate[] = [
  {
    id: "s0",
    index: 0,
    plateUrl: "/art/heroine_t9_s0.webp",
    pose: "stand_bare_toes_on_seat",
    wardrobe: "office_siren_barefoot",
    note: "база дня: босая ступня на сиденье, блузка на одном плече, сетка на одной ноге, обуви нет",
    gold: false,
  },
  {
    id: "s1",
    index: 1,
    plateUrl: "/art/heroine_t9_s1.webp",
    pose: "chair_legs_over_armrest",
    wardrobe: "office_siren_off",
    note: "s1: ноги закинуты через подлокотник, обе ступни в кадре",
    gold: false,
  },
  {
    id: "s2",
    index: 2,
    plateUrl: "/art/heroine_t9_s2.webp",
    pose: "chair_hips_off_edge",
    wardrobe: "office_siren_off2",
    note: "s2: таз за краем сиденья — она выгнулась с края подушки, оба колена в воздухе, обе подошвы в объектив, блузка открыта, юбка расстёгнута",
    gold: false,
  },
  {
    id: "s3",
    index: 3,
    plateUrl: "/art/heroine_t9_s3.webp",
    pose: "kneel_over_seat_rock",
    wardrobe: "office_siren_off2",
    note: "s3 — золотой кадр: колени на сиденье, бёдра на пятках, эталон открытости и фан-сервиса",
    gold: true,
  },
  {
    id: "s4",
    index: 4,
    plateUrl: "/art/heroine_t9_s4.webp",
    pose: "hips_up_three_quarter",
    wardrobe: "stockings_on",
    note: "s4: задний три-четверти, таз — высшая масса кадра, обе подошвы вверх, лицо через плечо",
    gold: false,
  },
  {
    id: "s5",
    index: 5,
    plateUrl: "/art/heroine_t9_s5.webp",
    pose: "aftermath_collapsed",
    wardrobe: "skirt_shoved",
    note: "s5: кульминация после «пробития» — таз самая широкая масса, ближняя подошва крупно в нижнем углу, чулок на подлокотнике",
    gold: false,
  },
];

export const DAY9_PLATE_URLS: readonly string[] = DAY9_PLATES.map(p => p.plateUrl);

export function getDay9Plate(index: number): Day9Plate | undefined {
  return DAY9_PLATES.find(p => p.index === index);
}

export function getDay9PlateById(id: Day9StageId): Day9Plate | undefined {
  return DAY9_PLATES.find(p => p.id === id);
}
