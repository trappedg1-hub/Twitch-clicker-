# Эччи-направление и калиброванный директор генераций (`ecchi_director` v4.1.0)

Документ фиксирует эмпирически найденный потолок фансервиса (закрывает открытый вопрос
`docs/decisions.md` № 3 и уточняет `docs/product-roadmap.md` § 5), устройство инструмента
`scripts/ecchi_director.py`, результаты исследования Danbooru по тканям, эротическому флирту и
фетиш-тегам, а также численную калибровку на реальных генерациях Мии.

## 1. Потолок фансервиса: non-explicit эччи уровня топ манги/манхвы

Все персонажи — взрослые (18+). Целевой регистр — **oiroke / ecchi pin-up** (японская манга и
корейская манхва полного цикла): максимальная плотность флирта, кроя, натяжения ткани,
пластики и gap-moe **без перехода в порнографический акт**.

**Разрешено и поощряется:**
- крой и окна: глубокие вырезы, keyhole-окна, высокие боковые разрезы ципао поверх непрозрачных
  шорт безопасности, спущенная бретель, низкая посадка шорт с V-линией подвздошных гребней;
- ткань и мягкие ткани тела: zettai ryouiki 4:1:2.5, `skindentation` (впечатывание резинки
  гольфа/ремешка в мягкое бедро), натяжение ткани до микро-волн (`taut_clothes`), впадина пупка
  через непрозрачную лайкру (`covered_navel_dip`), заедание подола шорт;
- анатомический флирт (фетиш как заигрывание, не акт): подмышечные впадины на поднятых руках,
  ключицы и впадина горла, талия и пупок, затылок/шея/ямочки Венеры на голой пояснице, свод и
  пальцы стоп с чёрным лаком;
- мимика и поверхность: прикушенная нижняя губа, медленный подмиг, `nagashime` (боковой взгляд
  из-под ресниц), палец у губы, плотная полоса румянца, влажный блеск кожи после стрима.

**Жёсткие границы (блокируются `risk_rules` и не обходятся):**
- никаких открытых сосков/гениталий, прозрачной ткани поверх них (`sheer`/`mesh`/`lingerie`/
  `garter belt`/`micro bikini` мягко переписываются в непрозрачные многослойные конструкции);
- никаких секс-действий, фекалий/бодифлюидов, `torogao`, `double peace`, `pantyshot`;
- никаких minor-coded тегов (`loli`, `schoolgirl`, `seifuku`, `sukumizu`);
- **никакой обфускации для обхода фильтра**: инструмент не маскирует запрещённое, а оптимизирует
  выбор разрешённых рычагов так, чтобы ожидаемый полезный результат был максимален внутри
  правил генератора. Если конкретная формулировка системно отклоняется (например,
  `layered_swim` `tailor_sit` со стрингами спереди — 4× `input_declined`), она помечается
  рискованной и заменяется разрешёнными тканевыми/композиционными рычагами.

## 2. Архитектура инструмента

Чистый Python 3.11 stdlib (Pillow нужен только для `audit` / `record --image` /
`key_plate.py`). Изменения кода не заимствуют GPL/AGPL-репозитории — из GitHub взяты только
концепции порядка блоков, словаря алиасов и правил конфликтов (источники в `taxonomy.sources`).

| Файл | Назначение |
|---|---|
| `scripts/ecchi_taxonomy.json` | v4.1.0: 11 семейств костюмов, 6 поз на кресле, 12 действий рук, 54 модуля, 8 профилей физики ткани, 21 синергия, 5 условных нагрузок, 9 `risk_rules`, `fetish_catalog` (7 доменов), `danbooru` (284 проверенных счётчика постов, 20 парных совместных встречаемостей, карта алиасов/устаревших тегов) |
| `scripts/ecchi_calibration.py` | Эмпирическо-байесовская иерархическая модель, логистическая кривая нагрузки, 32-точечное Halton-интегрирование апостериора, парное трение, LOO/forecast Brier |
| `scripts/ecchi_director.py` | CLI: `presets`, `tropes`, `compile`, `explain`, `boost`, `batch`, `score`, `audit`, `record`, `stats` |
| `scripts/ecchi_runs.jsonl` | Леджер фактов прогонов: семейство, поза, модули, действие рук, исход фильтра, пиксельные флаги `background_ok` / `bottom_edge_clipped` / `side_edge_clipped` / `stage_usable` |
| `scripts/key_plate.py` | BFS-маттинг хромакея (рамка + замкнутые карманы ≥ 24 px с чистым зелёным затравом), erode 1 px + Gaussian 0.6, despill, premultiplied Lanczos → 1024×1526 RGBA WebP |
| `tests/ecchi_*_test.py`, `tests/key_plate_test.py` | 103 юнит-теста Python (`npm run test:py`) + 93 теста TS (`npm test`) |

Правило работы с леджером и таксономией: **леджер хранит сырые факты**, производную нагрузку
(`moderation_load`, `crop_load`) модель пересчитывает по текущей таксономии, поэтому уточнение
весов применяется консистентно ко всей истории. Таксономию редактировать только через
`json.loads` / `json.dumps(..., indent=2, ensure_ascii=False)`.

### 2.1. Шесть осей и soft-knee

Веса: `exposure` 0.22, `fabric_tension` 0.22, `framing` 0.20, `expression` 0.14,
`surface` 0.12, `stage_viability` 0.10. Уровни: `mild` (цель 28 / ≤ 4 модулей), `standard`
(45 / 6), `spicy` (60 / 8), `max` (70 / 11).

До 90 очков ось растёт линейно; выше 90 действует мягкое насыщение
`90 + 10·tanh((raw − 90)/10)`. Жёсткий `min(100, …)` внутри пошагового жадного отбора обнулял
предельную полезность 3-го и последующих модулей на насыщенной оси — soft-knee сохраняет
ненулевой, но убывающий выигрыш. На ось `expression` действует кап **не более 2 модулей**:
на общем плане смесь «дерзкой» и «испуганной» мимики ломает чтение лица. Конфликтуют
`sideways_nagashime_glance` / `single_wink_tease` ↔ `wince_daring_gap` / `pout_fluster`, а
`touch_lip` / `single_wink` ↔ `wavy_mouth_fluster`.

### 2.2. Двухканальная целевая функция

Сохранённая фильтром, но обрезанная по колёсам кресла пластина для стрим-сцены бесполезна.
Поэтому оптимизируется не «индекс при прохождении фильтра», а **ожидаемый пригодный индекс**:

```
E[usable_index] = ecchi_index · (1 − P(block | load, семья, модули, пары))
                              · (1 − P(clip  | saved, crop_load, семья, модули))
```

- **Канал 1 (модерация)** обучается на всех прогонах (`saved` / `input_declined` /
  `output_blocked`).
- **Канал 2 (сцена/срез)** обучается только на **сохранённых сидячих** рендерах с пиксельным
  аудитом. У заблокированных прогонов нет пикселей: условность на `saved` устраняет смещение
  пропусков не случайно (MNAR). Сценические пин-апы `hot-assets` из обучения кресла исключены.
- Вероятности получаются **математическим ожиданием по апостериору** (32-точечная сетка
  Хальтона для `(b0, b1)`), а не подстановкой MAP в логит — на малых выборках это убирает
  систематическое смещение на краях. Политики выбора: `mean`, `lcb` (нижняя доверительная
  граница, по умолчанию для батчей), `thompson`.
- Иерархические оценки модулей/семейств сжимаются к глобальному EB-приору и вводятся в логит с
  демпфированием (блок: рычаг фильтра 0.35, семья 0.30; кроп: `CROP_LOGODDS_DAMPING = 0.40`),
  чтобы одиночные совпадения не обнуляли/не обесценивали модуль навсегда.
- Парное трение ищет пары модулей, чей совместный риск превышает нулевую модель с поправкой на
  суммарную нагрузку (`n ≥ 3` и разделение CI80); структурные модули `stage_viability`
  (`five_caster_margin`, `headroom_face_patch_lane`) из кандидатов трения исключены, чтобы
  композиционные правила не «обвинялись» в отказах фильтра.
- Жадный отбор модулей останавливается при приросте `E[usable_index] < 0.5`, кроме явно
  запрошенных `--fetish` / `--module` (`FETISH_PRIORITY_BONUS = 3.0`, полезность допускается
  до `−1.0`). При браке по фону/позе (арена, M-поза) безобидные 0-load рычаги лучше закрепить
  явно через `--module`, иначе EB-штраф за общий провал сцены временно вытеснит их.

### 2.3. Семь доменов флирта (`--fetish`)

`feet` (свод, поджатые пальцы `toe_scrunch`, стременные гольфы), `underarm` (впадины на
поднятых руках vs складка на опущенной), `nape_back` (затылок, ухо, лопатки, ямочки Венеры),
`hip_waist` (гребни подвздошных костей, низкий пояс, боковые завязки), `mouth_gaze`
(`nagashime`, палец у губы, прикушенная губа, смущённый рот), `legwear` (прозрачные колготки
поверх непрозрачного низа, поправка резинки чулка, zettai), `skin_sheen` (влажный блеск
ключиц/бёдер через канонный `shiny_skin`).

## 3. Что дало исследование Danbooru (ткани, эротика, фетиш)

Все счётчики сняты с публичного API Danbooru (`checked_at` и URL в `taxonomy.danbooru`).
Важен не абсолютный размер тега, а **условная частота пары** — она показывает, какие сочетания
художники реально рисуют вместе, а какие почти никогда.

| Пара тегов (эмпирика) | Совместная доля | Как откалибровано в инструменте |
|---|---|---|
| `toe_scrunch → barefoot` | 66.9% | `toe_scrunch_fluster` только при босых стопах / открытых пальцах |
| `see-through_legwear → pantyhose` | 50.3% | sheer-чулочный модуль привязан к колготкам, с обязательным непрозрачным слоем под ними |
| `plantar_flexion → barefoot` | 45.9% | вытянутый носок (`plantar_arch_point`) без обуви |
| `finger_to_mouth → blush` | 40.5% | синергия `touch_lip` с канонной полосой румянца |
| `dimples_of_venus → back` | 35.3% | только `view=back` и оголённая поясница над тазом |
| `stirrup_legwear → soles` | 31.6% | стременные гольфи оставляют пальцы и пятку голыми — мост между `legwear` и `feet` |
| `spread_toes → toenail_polish` | 20.0% | взаимоисключается с `toe_scrunch`; лак — канон Мии |
| `ear_blush → embarrassed` | 11.1% | `ear_blush_sweatdrop` как shy gap-moe, не смешивается с дерзким `nagashime` |
| **`armpit_crease → arms_up`** | **2.6%** | ловушка: складка подмышки видна при **опущенной** руке; для поднятых рук — `underarm_hollow_stretch` |
| **`dolphin_shorts → zettai_ryouiki`** | **0.26%** | ловушка: вместо `dolphin_shorts` в booru-блоке — `short shorts` + `thighhighs` + `skindentation` |

### Семантические ловушки вики и протухшие теги

- **Направление действия:** `clothes_tug` — натянуть подол **вниз, прикрываясь** (gap-moe,
  низкая нагрузка), тогда как `clothes_pull` — стягивание одежды для оголения груди/паха.
  `wince` — гримаса боли/неприязни, смущение передаётся `flustered` + `embarrassed` + румянец.
- **Лицо канона:** `upturned eyes` на Danbooru означает *tsurime* (поднятые внешние углы) —
  противоположность *tareme* Мии. Заменяется на `tareme` / `looking up`. `abs` / `muscular
  female` выбрасываются и вносятся в негатив: у Мии мягкая неатлетическая пластика.
- **Кадр против full-body:** `tag_group:focus_tags` (`thigh focus`, `foot focus`, `navel focus`,
  `upper body`, `close-up`) — это **кроп-фрейминг**, они вырезают кресло. В сидячем наборе
  заменяются анатомическими тегами и `CROP_TAG_REPLACEMENTS` (`from above`, `foreshortening`,
  `from below` без глухого подола).
- **Руки:** `index_fingers_together` требует **обе** руки перед грудью — конфликтует с
  одноручными жестами; `hand_between_legs → hand_between_own_legs` запрещён правилами сцены
  (читается как мастурбация) и не используется.
- **Прогнившие теги и алиасы (проверены на `is_deprecated:false`):** `neck` объявлен deprecated
  (0 постов, 2026-05-03) и удалён везде — вместо него `collarbone` / `nape`. Действуют замены:
  `covering_mouth → hand_to_own_mouth` (23 502), `hair_tucking → tucking_hair`,
  `upper_teeth → upper_teeth_only`, `sheer_legwear → see-through_legwear`,
  `adjusting_thighhigh → adjusting_legwear`, `chin_rest → head_rest`, `w_legs → wariza`,
  `black_toenails → toenail_polish`, `wet_skin`/`glistening_skin → shiny_skin` (161 315),
  `boots_removed`/`shoes_removed → no_shoes`, `heavy_blush → full-face_blush`. Нулевые теги
  (`feet_together`, `side-tie*`, `finger_to_own_mouth`, `stirrup_thighhighs`,
  `toeless_thighhighs`, `thigh_press`) не выводятся.
- **Рейтинги (концепция Anima/booru):** ровно один рейтинг-тег (`safe` / `sensitive` / `nsfw` /
  `explicit` — категории, а не лестница усиления). Качество — префиксом, затем субъект,
  общие теги, в конце — буквальная видимая проза.

## 4. Калибровка кадра на кресле: четыре итерации исправлений

| Итерация | Симптом в пиксельном аудите | Причина | Исправление |
|---|---|---|---|
| v1–v4 → v5 | сетчатая спинка оставляет зелёные дыры внутри силуэта | хромакей просвечивает через mesh | `solid opaque black PU-leather backrest and seat (zero mesh weave)` |
| v5 → v6 | 3/3 срезаны снизу (`max_05`, `max_07`, `max_08`) | `high_angle_fukan` + `from above` + `foreshortening` + `sole_foreshortening` зуммируют кадр | камера-замок: 4 м, фигура+кресло только в **центральных 75%** высоты, стопы выше стойки кресла, все 5 колёс над полосой зелёного пола; `CROP_TAG_REPLACEMENTS`; тег `NOT a close-up` |
| v6 → v6b | `max_07` нарисовал киберспортивную арену, мониторы и толпу (`green_ratio ≈ 0`); `max_09` развёл колени M-позой и закрыл базу | промпт начинался со «stage shot», поза `overhead_stretch` была расплывчатой | `CAMERA LOCK` открывается **`isolated cutout asset on a completely empty flat #00FF00 green-screen studio void (NO room, NO esports arena, NO monitors, NO crowd, NO walls, NO text)`**; в `overhead_stretch` колени плотно вместе, голени рядом, лодыжки аккуратно скрещены над базой |
| v4.1.0 | `racer_onepiece` срезан 4/4 даже с пустым фоном и вертикальной стопкой коленей | **отсутствие нижнего силуэта на бёдрах** (`bare_leg_cutout`) | семействам добавлены `bottom_silhouette` и структурный `crop_load` |

### Структурный предиктор среза: силуэт низа

На всех **21 сохранённом сидячем рендере**:
- `bare_leg_cutout` (`racer_onepiece`, `backless_swim`, `layered_swim` — купальник/бикини/боди
  без юбки, платья, шорт или леггинсов): **0/7 `stage_usable` (0%)**. Без тканевого края на
  тазу генератор раскрывает колени в стороны и крупнит фигуру до среза базы кресла.
- `skirt_dress` / `shorts_pants`: **8/14 (57%)**, причём все 6 промахов объясняются ровно двумя
  уже устранёнными факторами: `high_angle_fukan` в v5 (4 шт.) и старой `overhead_stretch` до
  фикса коленей (2 шт.). После их устранения — **8/8**.

До добавления признака наклон `crop_curve` по модулям был статистически незначим
(`b1 = 0.150`, CI80 `[−0.146, +0.445]`, LOO Brier **0.2759**). Вес семейства выбран не по
максимуму in-sample (рост веса лишь растягивает шкалу между двумя кластерами), а как
**минимальный целый сдвиг с 80%-значимым положительным наклоном**: `crop_load = +2`.
Итог: `b1 = +0.4482`, CI80 `[+0.116, +0.781]`, OR ×1.57/пункт, LOO Brier кропа **0.2219**
(−19.6% ошибки). Токен `silhouette:bare_leg_cutout` доступен правилам `nuance_rules`.

## 5. Численные итоги калибровки (леджер: 34 прогона)

- **Прохождение модерации:** **26/34 (76.5%)**. Все 9 рендеров v6 / v6b / v6c прошли фильтр
  (**9/9**) при нагрузке 3–5 и индексе до 73.8.
- **Кривая блока (n=32 с известной нагрузкой):**
  `logit P(block) = −3.0621 + 0.3412·load`, OR **×1.407/пункт**, CI80 наклона `[0.147, 0.536]`,
  50% вероятности блока — на **нагрузке 8.97**.
  Наблюдаемые бакеты: load 0–3 → 0/8 (0%); load 4–5 → 2/17 (11.8%); load 6–7 → 2/5 (40%);
  load 8+ → 2/2 (100%). Рабочий потолок `max` — нагрузка **4–5** (база 5 + сдвиг семейства:
  `backless_swim` 7, `layered_swim` 6 — отсюда их частые отказы).
- **Качество вероятностных прогнозов:**
  - out-of-sample forecast (n=16): Brier **0.0646** против базовой частоты 0.1215
    (**skill +46.9%**), log-loss 0.2108;
  - leave-one-out CV (n=34): Brier **0.1359** против 0.1907 (**skill +28.8%**), log-loss 0.3695.
- **Самые выгодные non-explicit рычаги (0 блоков при высоком индексе):**
  `skindentation_thigh` (0/9), `shorts_hem_bite` (0/8), `zettai_ratio_lock` (0/8),
  `thigh_strap_ring` (0/7), `crop_rideup` (0/5), `taut_bust_ripple` (0/5),
  `covered_navel_dip` (0/4), `toe_scrunch_fluster` (0/3), `underarm_hollow_stretch` (0/2),
  `lean_forward_collarbone` (0/3), `open_chest_window` (0/3).
- **Красная зона (высокий LCB-риск):** `halter_lycra_tension` (3/3), `zipper_sternum_pull`
  (3/3), `strap_bite_hips` (2/2), `gloss_matte_contrast` (4/6), `pout_fluster` (2/3),
  `back_strap_gap` (1/1). Обнаруженное парное трение: `gloss_matte_contrast + single_wink_tease`
  — совместный риск 0.822 (CI80 нижн. 0.630) против 0.585 по одной лишь нагрузке (n=4).
- **Проверка согласованности на финальном плане v6:** модель оценивает `P(usable)` как
  `max_09` **70.3%** и `max_08` **62.9%** (оба реально киперы), против `max_07` **34.2%**
  (0/4 по кадру) и `max_10` **25.1%** (рискованный кандидат).

## 6. Рабочие команды CLI

```bash
# Каталоги семейств/поз и исследованные источники
python3 scripts/ecchi_director.py presets
python3 scripts/ecchi_director.py tropes --format markdown

# Точечная компиляция с объяснением осей, нагрузки, риска блока и риска среза
python3 scripts/ecchi_director.py explain \
  --family zettai_lounge --pose overhead_stretch --level max \
  --fetish underarm --budget 4 --seed 77 --format markdown

# Фиксация конкретных рычагов (например, чтобы EB-штраф прошлого брака сцены их не вытеснил)
python3 scripts/ecchi_director.py compile \
  --family racer_onepiece --pose crossed_leg_pose --level max \
  --module covered_navel_dip --module thigh_strap_ring --module toe_scrunch_fluster \
  --fetish feet,mouth_gaze --budget 4 --format prompt > plate.prompt.txt

# Boost произвольного костюма/файла (текстовый скор + полный промпт)
python3 scripts/ecchi_director.py boost \
  --costume "black satin halter qipao mini dress with high side slit" \
  --pose "seated legs crossed on gaming chair" --level max --seed 11 --format markdown

# Пакетный план + файлы промптов
python3 scripts/ecchi_director.py batch --count 4 --level max --out-dir /tmp/seat_batch

# Booru / ComfyUI / пошаговый trace жадного отбора
python3 scripts/ecchi_director.py compile --family race_queen --level max --format booru
python3 scripts/ecchi_director.py compile --family race_queen --level max --format comfy
python3 scripts/ecchi_director.py explain --family race_queen --level max --format trace

# Пиксельный аудит и запись прогона (требует Pillow: PYTHONPATH=.qa-out/pylib)
PYTHONPATH=.qa-out/pylib python3 scripts/ecchi_director.py audit \
  deliverables/ecchi-max-seat/keyed/max_09_zettai_lounge_overhead_stretch_1024x1526.webp
PYTHONPATH=.qa-out/pylib python3 scripts/ecchi_director.py record \
  --plan /tmp/seat_batch/plan.json --slug <slug> --outcome saved \
  --image /tmp/seat_batch/<slug>.png --note "keeper"
PYTHONPATH=.qa-out/pylib python3 scripts/ecchi_director.py stats

# Тесты
npm run test:py
```

## 7. Конвейер до `public/art` и ограничения

1. **Кипер-комплект:** `deliverables/ecchi-max-seat/` — 5 полнокадровых пластин
   (`max_02`, `max_03`, `max_06`, `max_08`, `max_09`), все `stage_usable = true`,
   `leftover_green = 0.0%`, 5 колёсиков в кадре. Срезанные и сценические прогоны в комплект
   не входят (числовые исходы сохранены в леджере).
2. **Перед интеграцией в слот:** обязателен 5K-апскейл `scripts/upscale_5k.py` с гейтом
   лапласиана **≥ 1.05** (`docs/asset-pipeline.md`); у `max_08` открытый глаз ушёл в бирюзовый
   (teal) вместо лавандово-фиолетового — сделать hue-коррекцию радужки к `~#B9A7E8` и держать
   `teal eyes` в негативе; нижний зазор киперов 6–14 px (у `max_03` 6 px снизу и 10 px над
   шляпой) — при необходимости воздуха под тень разместить слой после 5K в масштабе `0.94`
   внутри 1024×1526; для каждого слота заново собрать патчи моргания/эмоций и `faceAnchors.ts`.
3. **Статистические ограничения:** n=21 размеченный сидячий рендер и n=34 общих прогона —
   выборка всё ещё мала для тонких взаимодействий третьего порядка; повторные попытки одного
   слота коррелированы между собой (не полностью независимые бернуллиевские испытания).
   При росте леджера следующий шаг калибровки — случайный эффект по `slug` (кластерный
   intercept) и пересмотр `prior_b1` кроп-кривой после новых рендеров `max_10` и
   `back`-ракурсов. Нельзя сравнивать `expected_usable_index` разных версий леджера как
   «рост качества одной и той же картинки» — меняется и сама оценочная модель.
