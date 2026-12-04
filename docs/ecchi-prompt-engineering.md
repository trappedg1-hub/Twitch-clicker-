# Инженерный и художественный промптинг: исследование и докалибровка `ecchi_director` v4.3.0

Дата аудита: **2026-12-04**. Журнал на момент калибровки: **44 прогона, 34 сохранено (77.3%)**.
Связанные документы: `docs/ecchi-heat-research.md` (жар и Danbooru), `docs/ecchi-direction.md` (правила seat-слотов и кейинга), `docs/canon-lock.md` (байтовый канон Мии).

> **Граница применения.** Все приёмы ниже честно описывают **неявный (non-explicit) 18+ fashion/costume дизайн**: конструкцию одежды, композицию, позу, свет и роль референса. Это **не** обфускация запрещённого контента: все 10 `risk_rules` (включая жёсткие `block` на наготу, прозрачную одежду в интимных зонах, секс-действия и minor-кодированные слова) работают **после** всех стилистических проходов без единого ослабления.

---

## 1. Почему понадобилась докалибровка после v4.2.1

Надстройка v4.2.1 (коммит `951835f`) решила задачу модерационного бюджета: квартет `heat_13..heat_16` прошёл фильтр **4/4 с первой попытки** после отказа прогона №40. Но визуальный и пиксельный аудит этих четырёх плашек выявил три инженерно-художественных дефекта, которые не ловятся одной лишь суммой `moderation_load`:

1. **`heat_14` (прогон 42):** роскошный верх костюма, но колени разъехались в M-позу, а крестовина с роликами срезана нижним краем (`bottom_margin_px = 0`). В `custom_pose` замок `thighs and knees held close together` стоял за ~55-м словом первого предложения (48 слов в одной клаузе).
2. **`heat_15` (прогон 43):** кончик правого ушка банни упёрся в `top_margin_px = 0`, а спинка кресла отрисовалась **сеткой** — хотя в промпте дважды было написано `no mesh grid` / `zero mesh weave`.
3. **Локальный booru-канал:** в первые ~75 токенов CLIP уходили `masterpiece, best quality, highres` + 9 тегов внешности + 12–13 тегов семейства костюма. В `heat_13` главный тег героя `underboob cutout` **не попадал в первое окно CLIP вообще** (попадал только общий `underbust`).

---

## 2. Что найдено в интернете: первоисточники и переносимые выводы

### 2.1. Google Gemini / Nano Banana — прямое попадание в наш хостed-генератор

В официальной таблице разрешений [Google Nano Banana image generation](https://ai.google.dev/gemini-api/docs/image-generation) для **2:3 @ 1K указано ровно `848×1264`** — пиксель в пиксель размер всех наших сырых рендеров из `generate_image`. Поэтому рекомендации Google для нативной мультимодальной генерации применимы к каналу `arena` напрямую:

- **«Provide Context and Intent»:** назначение изображения задаёт режим исполнения (у нас — изолированный игровой cutout-ассет, а не «картинка девушки»).
- **«Use Step-by-Step Instructions»:** для сложных сцен порядок должен идти по пространственной структуре (фон → кресло → силуэт фигуры → фокальный крой → свет/камера), а не сплошной простынёй.
- **«Use Semantic Negative Prompts»:** вместо `no cars` — `an empty, deserted street`. Прямые отрицания в позитивном промпте подсовывают модели сами токены запрещённого объекта: наша связка `no mesh grid` → сетчатая спинка в `heat_15`, `knees do NOT fall open to the sides` → открытые колени в `heat_14` — учебная иллюстрация этого эффекта.
- **«Control the Camera»:** фотографические и кинематографические термины (`wide pulled-back full-body shot`, `85mm`, высота и угол оси) управляют кадром надёжнее, чем запреты `do NOT zoom`.
- **«Describe the scene, don't just list keywords»** ([Google Developers Blog](https://developers.googleblog.com/en/how-to-prompt-gemini-2-5-flash-image-generation-for-the-best-results/)): связные описательные абзацы с конкретными материалами и целью освещения дают более цельный результат, чем обрывочный tag soup (это правило относится к `arena`; локальные anime-checkpoint'ы Anima/Pony по-прежнему обучены на booru-тегах).
- **Ограничение сложных поз:** в разделе *Character consistency: 360 view* Google прямо рекомендует для сложных поз прикладывать **референс позы**, а не только текст. У нас передаётся один референс лица/стиля `heroine_t1_s2.webp` — значит, текстовый скелет позы обязан быть коротким и стоять впереди.

### 2.2. OpenAI Cookbook (`gpt-image` prompting guide)

[Официальный гайд OpenAI](https://github.com/openai/openai-cookbook/blob/main/examples/multimodal/image-gen-models-prompting-guide.ipynb) даёт совпадающие по смыслу правила продакшн-шаблонов:

- **Скимабельные подписанные секции** в стабильном порядке (`scene → subject → key details → constraints`) вместо одного длинного абзаца.
- **Явная роль каждого входного изображения** («Image 1: identity/style reference»), чтобы референс лица не тянул за собой исходную позу или фон.
- **Позитивная геометрия тела и взаимодействия с объектами:** `full body visible, feet included`, направление взгляда, как лежат ладони на опоре.
- **Бюджет ограничений:** не перегружать промпт десятками исключений; явно отделять то, что меняется, от инвариантов (канон лица/волос/пропорций).

### 2.3. CLIP 77-токенное окно, порядок тегов и веса (Diffusers / SDXL)

- [Hugging Face Diffusers — Prompting](https://huggingface.co/docs/diffusers/using-diffusers/weighted_prompts): ядро промпта — `Subject → Style → Context` связным повествованием; заклинания качества и жёсткое взвешивание на современных DiT/Flux/SDXL-моделях дают мало пользы и могут ухудшать естественность.
- [Аудит лимита 77 токенов SDXL](https://www.bestfreewebresources.com/stable-diffusion-prompts-guide-2026) (сверено с `tokenizer_config.json` CLIP-L и OpenCLIP-bigG): `model_max_length = 77`, из них 2 служебных → **75 рабочих токенов (~55–60 английских слов)** на окно. A1111/ComfyUI режут длинный промпт на независимые 75-токенные чанки: фраза, пересекающая границу чанка, теряет связность, а второй чанк никогда не имеет веса первого.
- Веса `(term:1.1..1.3)` допустимы **только** в локальном booru/ComfyUI конвейере (диапазон 0.7–1.5; выше 1.5 начинается «плавление» и утечка цвета). В натуральный `arena`-промпт скобочный синтаксис никогда не подставляется.

### 2.4. Catastrophic neglect и attribute binding (SIGGRAPH 2023 / SynGen)

- [Chefer et al., *Attend-and-Excite* (SIGGRAPH 2023)](https://arxiv.org/abs/2301.13826): в кросс-внимании диффузии нет механизма, гарантирующего, что каждый существенный токен получит хотя бы один сильно активированный патч изображения. При конкуренции за фиксированную массу внимания второстепенные и хвостовые концепции молча выбрасываются (**catastrophic neglect**).
- [Rassin et al., *SynGen: Linguistic Binding in Diffusion Models* (2023)](https://arxiv.org/html/2306.08877v1) и [Object-Conditioned Attention Alignment (2024)](https://arxiv.org/html/2404.07389v2): если модификатор (цвет, материал, блеск) оторван от своего существительного-носителя, возникает **утечка атрибута** на соседний объект (*attribute leakage*) или его исчезновение. Вывод для компилятора: один модуль = одна плотная синтаксическая группа `[модификатор + существительное-объект]`, структурный субъект — раньше декоративных деталей.

### 2.5. Художественное направление: поза, контрапост и негативное пространство

- [Encyclopaedia Britannica — *Contrapposto*](https://www.britannica.com/art/contrapposto): перенос веса на одну опору создаёт встречный наклон таза и плеч (S-линия) вместо скучного симметричного прямоугольника; применимо и сидя.
- [Life Models' Society — *Common Art/Life Modelling Terms*](https://lifemodelssociety.org/2021/08/04/common-art-life-modelling-terms/): *closed pose* (компактный силуэт со скрещенными конечностями) против *open pose*; **негативное пространство** между руками и торсом, ногами и креслом — инструмент читаемости пропорций; *foreshortening* укрупняет выдвинутые к объективу ступни/колени.
- [Models.camp — *Model Poses*](https://models.camp/guides/model-poses/) и [1X — *Contrapposto in Art and Photography*](https://1x.com/magazine/permalink/9518): **расслабленная посадка сплющивает торс и разводит бёдра**. Против этого работают: построение позы **снизу вверх** (таз → закрытые колени → длинный позвоночник → контр-наклон плеч → голова/взгляд → кисти), наклон от бёдер ~15° с прямой спиной, воздушный зазор между локтем и талией, высота камеры на уровне груди/глаз. На превью-миниатюре поза должна читаться одним контуром.

---

## 3. Что изменено в `ecchi_director` **v4.3.0** (`prompt_engineering`)

Все правила вынесены в данные: `scripts/ecchi_taxonomy.json → prompt_engineering` + 9 новых источников в `sources` (всего 48).

| # | Механизм v4.3.0 | Где применяется | Какой источник / сбой закрывает |
|---|---|---|---|
| 1 | **`TASK:` + `COMPOSITION PRIORITY:` хедер перед `STYLE LOCK`** (~110 слов): назначение ассета, роль Image 1 (только лицо/стиль, не поза), главные рамки кадра | `seat`, `pinup` (канон `STYLE/IDENTITY/HAIR/BODY` остаются байт-идентичными; `framing="canon"` не меняется) | Google Intent & Step-by-step, OpenAI reference roles; раньше структурные рамки начинались после ~450 слов локов |
| 2 | **20 правил `semantic_negatives` → позитивные эквиваленты** (`no mesh grid` → `continuous solid opaque upholstery across every surface`; `do NOT zoom` → `wide pulled-back framing holds face, torso and thighs at one consistent full-body scale`; `knees do NOT fall open` → `both knees stay pressed together along the central axis`) | Только неканонные блоки (`CAMERA` для seat/pinup, `COSTUME`, `FABRIC PHYSICS`, `POSE`, `BACKGROUND`) до `editorial_register` и `risk_rules` | Google Semantic Negative Prompts; `heat_15` mesh, `heat_14` M-pose |
| 3 | **Адаптивный кадр пинапа под высокий головной убор** (`rabbit ears` / `witch_hat`): заполнение кадра `82% → 70%`, верхний воздух `5% → 12%` над самым высоким кончиком уха/шляпы; обычный пинап `78%` / `6%` | `pinup_camera_lock(..., tall_headgear=...)` | Run 43 `heat_15` `top_margin_px = 0` |
| 4 | **Base-up скелет позы для длинного `custom_pose` (>45 слов)**: сначала отдельное предложение про таз, сомкнутые колени и скрещенные щиколотки над стойкой, затем `Upper-body gesture: …` | `compile_brief`, seat front (кроме уже собранного `crossed_leg_pose`) | Models.camp base-up + Attend-and-Excite; run 42 `heat_14` |
| 5 | **`split_long_sentences` для пользовательского `custom_pose`**: разбивает run-on предложения >36 слов по границам `so` / `while` / `;` через zero-width lookahead **без потери ни одного слова**; проза модулей не трогается | Только `brief.custom_pose` | SynGen / границы внимания; `max_clause_words` на `heat_14`: `48 → 29` |
| 6 | **Штраф кроп-риска +1 `crop_load` за `custom_pose > 45 слов`** и предупреждение `-8` за `extended forward over the seat edge` / `toward the camera` на seat-кадре | `crop_load_of(..., custom_pose=...)`, `prompt_diagnostics` | Эмпирика прогона 42 + Life Models foreshortening |
| 7 | **Фронт-лоадинг booru под первое 75-токенное окно CLIP**: `1girl, solo, mature female → framing → HERO cut → pose → family costume → identity → supports/fabric → background`; для не-Anima диалекта (`sdxl`) убраны `masterpiece, best quality` | `build_booru_prompt` | Diffusers + 77-token audit; `underboob cutout` в `heat_13` теперь 5-й тег |
| 8 | **Метрика `prompt_diagnostics` / `engineering_score` (0–100)** в каждом `compile`, `score` и `audit --prompt-file` | `compile_brief["engineering"]`, `score_text()["engineering"]`, `audit["prompt_score"]["engineering"]` | Делает инженерное качество промпта измеримым и тестируемым |

### Формула `engineering_score`

Старт `100`:
- `−4` за каждое отрицание (`no/not/never/zero/without`) вне байтовых канон-локов (потолок `−36`);
- `−8` за каждую клаузу позы длиннее 36 слов (потолок `−24`);
- `−15`, если теги героя не попали в первое ~75-токенное окно CLIP;
- `−8`, если в скомпилированном промпте с каноном отсутствует `TASK:` хедер;
- `−8`, если seat-поза выдвигает ноги к объективу (`extended forward over the seat edge` / `toward the camera`).

---

## 4. Замер «до → после» на квартете `heat_13..heat_16`

Прогнозы `save` / `usable` в колонке «после» учитывают одновременно **новый 44-прогонный журнал** (включая исходы прогонов 41–44) и **новые правила v4.3.0**:

| Плашка | Отрицания вне канона | Макс. слов в клаузе позы | Герой в 1-м окне CLIP | `save` (было → стало) | `usable` (было → стало) | `engineering_score` |
|---|---|---|---|---|---|---|
| `heat_13_idol_stage_crossed_leg_pose` | 16 → **0** | 14 → 27 | нет → **да** | 91.3% → 88.9% | 74.3% → **82.0%** | **100** |
| `heat_14_fantasy_dancer_overhead_stretch` | 15 → **0** | 48 → **29** | частично → **да** | 82.9% → **92.2%** | 49.1% → **14.8%**¹ | **92** |
| `heat_15_bunny_hostess_edge_perch_lean` | 11 → **0** | 22 → 29 | частично → **да** | 91.5% → 90.9% | 91.5% → 90.9% | **100** |
| `heat_16_backless_club_dress_lookback_perch` | 10 → **0** | 16 → 29 | частично → **да** | 80.6% → **90.3%** | 80.6% → **90.3%** | **100** |

¹ Падение `usable` у `heat_14` — **исправление слепоты модели, а не регрессия**: после фактического среза базы в прогоне №42 кроп-постериоры модулей `overhead_stretch` обновились, а длинный `custom_pose` получил `+1 crop_load`. Инструмент теперь заранее честно предупреждает, что повторять этот текстовый оверрайд для seat-слота нельзя (лучше штатный `overhead_stretch` со скрещенными лодыжками, как в `max_12`, или pinup-кадр).

---

## 5. Эмпирическая байесовская калибровка на 44 прогонах

После 4/4 сохранений v4.2.1 кривая нагрузки пересчиталась:

- `b0 = -2.994`, `b1 = 0.330` (OR за +1 нагрузки ≈ `1.391`), точка 50% блока сместилась с `8.56` до **`9.07`**.
- `P(block | load)`: load 3 → `11.9%`, load 4 → `15.8%`, load 5 → **`20.7%`** (было 23.1%), load 6 → `26.6%`.
- Leave-one-out на 44 прогонах с исправленной квадратурой Хальтона (`E[_logit(X)]` с учётом зажима): **Brier `0.1382` против базовой частоты `0.1837` (skill `+24.8%`)**, log-loss `0.4283`.

Проверенные в пикселях рычаги с высоким жаром (теперь дешевле холодных модулей `block_prob = 0.227`):

| Модуль | Сохранено / прогонов | Постериор `block_prob` |
|---|---|---|
| `high_angle_fukan` | 6 / 6 | **0.0433** |
| `underarm_hollow_stretch` | 4 / 4 | **0.0479** |
| `zettai_ratio_lock` | 10 / 10 | **0.0569** |
| `taut_bust_ripple` | 9 / 9 | **0.0570** |
| `nape_ear_exposure` | 2 / 2 | **0.0663** |
| `plunging_halter_v`, `sideboob_back_silhouette`, `half_lidded_tease_gaze`, `sideways_nagashime_glance`, `dimples_of_venus_lowback`, `pelvic_curtain_hip_frame` | 1 / 1 каждый | **0.0995** |
| `underboob_cutout_arc` | 2 / 2 | **0.1791** |
| `manhwa_neon_rim` | 9 / 11 | 0.1800 |

Напротив, рычаги из отклонённого прогона №40 (`center_opening_window`, `tongue_tip_lip_tease`, `seated_hip_shift_scurve`, `boned_underbust_lift` — 0/1 каждый) имеют `block_prob ≈ 0.65` и требуют либо другого семантического окружения, либо замены на проверенные выше аналоги.

---

## 6. Практический чек-лист и CLI

1. **Один фокальный герой на кадр.** Смелость вкладываем в **геометрию кроя** (полумесяц под чашками, глубокое V на ошейнике, открытая спина до ямочек Венеры, zettai ryouiki), а не в связку «вырез + язык у губ + ладонь на подоле».
2. **Ноль отрицаний в свободном тексте.** Вместо `no spread legs` → `knees pressed together in a narrow parallel column`; вместо `no mesh chair` → `continuous solid PU-leather upholstery`.
3. **Короткие предложения `custom_pose` (≤36 слов)**, снизу вверх: таз и колени → позвоночник → плечи и руки → взгляд. Не выдвигать ступни `toward the camera` в seat-кадре.
4. **Высокие уши/шляпа = `pinup_tall`** (автоматически: 70% заполнения, 12% воздуха сверху).
5. **Проверка перед генерацией:**

```bash
# Скомпилировать и увидеть engineering-блок в JSON
python3 scripts/ecchi_director.py compile --family idol_stage --level max \
  --policy mean --format json | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['engineering'])"

# Проверить любой готовый .prompt.txt
python3 scripts/ecchi_director.py score --file deliverables/ecchi-heat-v42/prompts/heat_13_idol_stage_crossed_leg_pose.prompt.txt

# Собрать воспроизводимый набор с .prompt.txt / .negative.txt / .booru.txt и замороженным cutoff журнала
python3 scripts/ecchi_director.py compile-set --specs specs.json --out-dir out_plan
```

Тестовое покрытие: **129 Python-тестов** (в т.ч. `HeatV421Tests` 8/8 и `PromptEngineeringV43Tests` 7/7: ноль неканонных отрицаний по всем 15 семействам, байт-идентичность локов, 12% headroom для ушей, попадание героя в первое окно CLIP, сохранение всех слов при сплите, штраф кроп-нагрузки за длинный `custom_pose`) и **93 TS-теста** — все зелёные.
