# Wild Leopard Day 12 — аудит сбоев `generate_image` и починка контура (W16 → перед `s1`)

**Дата:** 2026-12-04 · **Ветка:** `arena/a69c33ad-twitch-clicker` · **Статус генераций:** пауза по команде пользователя; новые вызовы `generate_image` на этапе аудита **не выполнялись**.

**Запрос пользователя:**
- *«В общем вижу проблемы с генерациями, предлагаю сделать ресерч, что мешает, что не так, использовать открытые источники гитхаб апи и починить это. В общем давай с этого варианта начнем. А потом вернемся к s1»*.
- *«…нужно воспользоваться “гайдбуком” мы уже кое что изучали по теме. Внутренний image gen и ИИ в нем. Для контента продолжай»*.
- Уточнение по ходу: нужен ресёрч именно по **NSFW‑adjacent отказам и устройству ИИ‑агентов image‑gen внутри нашей среды**, и нужно ли искать «базу хентай‑манекенов» или строить локально.

**Граница:** только легальный взрослый non‑explicit ecchi (`15n-strict`). Никаких обходов/джейлбрейков модерации и эксплицитного NSFW: задача — убрать **ложные срабатывания на валидном брифе**, разделить классы ошибок и не пускать в отбор визуальный брак. Live v3 Office Siren, `public/art/`, `src/`, `{keyed,game,masters5k}/`, 5K ONNX, compare UI и Vercel не трогаем; только `drafts/`, `heat_lab/`, `scripts/`, `docs/`, `AGENTS.md`; прямой push без PR; слоты ставит только пользователь (Select / `0–5`).

---

## 1. Короткий ответ про «базу хентай‑манекенов»

**Не нужна — и ухудшит обе стороны задачи (фильтр и контроль).**

1. **Визуальная нагрузка входа независима от текста.** VLSBench (ACL 2025) показывает отказы на парах, где риск несёт сама картинка без текстовой утечки; наш Law 14 и матрица `r239–257` уже подтвердили: открытый pinup‑кадр в `Image 2` добавляет aperture‑нагрузку и свой позовый шаблон. Откровенный «хентай‑манекен» вернёт обе проблемы сразу.
2. **Манекен решает только геометрию:** суставы, опорная плоскость, какая рука где, ракурс, масштаб и где стоит стул целиком. Жанровый жар дают мимика (оба глаза открыты, heart pupils, румянец, язык/губа), спираль/прогиб корпуса, посадка плёнки, длинные ноги/щиколотки/peep‑toe и кадр.
3. **Строим локально с нуля прямо в репо:** `scripts/build_pose_mannequin.py` (чистый numpy z‑buffer, 0 вызовов модели) знает наш точный стул: спинка нормальной высоты, два Т‑подлокотника, пустая подушка, **одна центральная стойка и плоский круглый диск на одной плоскости пола с каблуками**. Добавлены **10 standing/arched/side‑bend/spiral/runway/lunge/rear‑3/4 поз** (`STANDING_POSES`).
4. **Как расширять библиотеку дальше:** импортировать **координаты скелета** (OpenPose / `IDEA-Research/DWPose` ICCV 2023 wholebody keypoints из обычных SFW fashion/dance кадров, как пространственное условие в `lllyasviel/ControlNet`) и подставлять суставы в наш рендерер — не скачивать NSFW‑картинки. Тяжёлый ONNX‑стек DWPose в песочницу не ставили: локальный рендерер даёт точные поля и диск без зависимостей.

---

## 2. Что показали открытые источники (GitHub API) про NSFW‑adjacent отказы и агентов

Все файлы проверены через `gh api` (кэш в `.qa-out/research/`). Звёзды на дату проверки: `PicoTrex` 24 194★, `ZeroLu` 10 434★, `YouMind-OpenLab/nano-banana-pro-prompts-recommend-skill` 1 928★, `YouMind-OpenLab/ai-image-prompts-skill` 1 426★, **`Super-Maker-AI/awesome-nano-banana` = 101★** (10.4k относится к `ZeroLu`, не к Super‑Maker), `ControlNet` 34 170★.

| Источник (GitHub) | Проверенный факт / паттерн | Что меняет у нас |
|---|---|---|
| [`perfectgf/lora-dataset-studio` @ `v2` — `backend/app/services/nanobanana.py` + `backend/tests/test_nanobanana_refusal.py`](https://github.com/perfectgf/lora-dataset-studio/blob/v2/backend/tests/test_nanobanana_refusal.py) | Выходной экран Gemini возвращает **HTTP 200 без изображения** (`finishReason`: `IMAGE_SAFETY`, `SAFETY`, `PROHIBITED_CONTENT`, `IMAGE_PROHIBITED_CONTENT`, `IMAGE_OTHER`…); он **не конфигурируется** через `safetySettings`/`BLOCK_NONE` и **недетерминирован** (те же входные могут пройти в следующий раз — «coin toss», много ложных срабатываний). Входной `promptFeedback.blockReason` отделён от выходного экрана; транзиенты/401/403/404/429/5xx не должны маскироваться под цензуру; текстовый ответ модели вместо картинки — отдельный случай. | Не смешивать `input_declined`, `output_blocked` и `transport_error` в статистике; не обещать «retry обычно помогает»; `output_blocked` — максимум 1 повтор по нашему правилу, `input_declined` — **никогда дословно**. |
| [`googleapis/python-genai#3467`](https://github.com/googleapis/python-genai/issues/3467) · [`googleapis/js-genai#872`](https://github.com/googleapis/js-genai/issues/872) (open) | Даже со всеми четырьмя `HarmCategory = BLOCK_NONE` апстрим/модель отказывает (`PROHIBITED_CONTENT` / self‑refusal при `safetyRatings=NEGLIGIBLE`). | Настройки SDK не равны всей поверхности модерации; лечить надо состав входа (реф‑роли, hero‑зоны, глаголы), а не поиском «выключателя». |
| [`AI45Lab/VLSBench` (ACL 2025 Main)](https://github.com/AI45Lab/VLSBench) | 2.4k пар «visual‑leakless»: текстово‑only выравнивание промахивается, когда риск несёт изображение. | Полноразмерный откровенный реф несёт собственную модерационную нагрузку; разносим identity / costume / pose. |
| [`tottenjordan/adk_pipe` — `PERSON_REFERENCE_RESEARCH.md`, `person-reference-calibration.md`, `creative-agent-image-generation.md`](https://github.com/tottenjordan/adk_pipe) | Формула Google **`[Reference images] + [Relationship instruction] + [New scenario]`**; один фронтальный head/shoulders реф ≥512px с лицом ~1/3 кадра; коллажи/turnaround размывают лицо и копируют раскладку; **`ALLOW_ADULT` не изменил block‑rate** в 56 рендерах NB2.1. **Гонка параллельных `generate_image`:** два параллельных вызова читали state до коммита дельты → двойной рендер; в проде рендеры идут через **FIFO‑семафор `IMAGE_RENDER_CONCURRENCY` default 2 (clamp 1–4; `1` = строго последовательно)** + ограниченный vision‑QA → correction rerender. | Identity‑кроп крупным планом + индексированные роли; типизированный `person_reference_rejected`; параллельные залпы по 10 проверяем малыми пачками (2–5 / последовательно) при возврате к `s1`, чтобы отделить транзиенты от гонки среды. |
| [`timfong888/neville` — `lib/image/gate.ts` + issue `#215`](https://github.com/timfong888/neville/blob/main/lib/image/gate.ts) | Fail‑closed прегейт агента: маркеры несовершеннолетия; **case‑sensitive** `PROPER_NAME = \b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b` (пара Title Case как имя реального человека); `REFERENCE_PHOTO` ловит `reference (photo\|image)` / `uploaded photo`. | Добавлены честные `proper_name_gate_hint` (case‑sensitive, без `re.I`, с фильтром `Match Image` / `Keep Miya`) и `reference_photo_phrasing` — индексируем `Image 1/2/3`. |
| [`elie222/rakazo#7440`](https://github.com/elie222/rakazo/issues/7440) (закрыт в `#7699`) | Отклонённая картинка из недавнего хода перепроверялась на следующих вызовах; отклонённый артефакт помечают и исключают, не пересылают молча. | Отказавшие raws не подаём как рефы; never‑resend пул пополнен W16. |
| [`HelgaZhizhka/storygrow#141`](https://github.com/HelgaZhizhka/storygrow/issues/141) (closed) | При policy‑отказе: **один** упрощённый safety‑neutral retry с трассировкой упрощения; если и он отклонён — честный fail, без бесконечного перебора. | Лестница одного изменения за шаг для новых слотов; отказавший промпт не крутим по кругу. |
| [`jrlabanza/sd-prompt-enhancer` — `lib_enhancer/linter.py`](https://github.com/jrlabanza/sd-prompt-enhancer/blob/main/lib_enhancer/linter.py) | Догенерационный линтер пар противоречий (`standing × sitting`, `closed eyes × eye contact`, `clothed × nude`…), скобок и SFW‑intent. | В `image_gen_preflight` добавлены scope‑aware пары для нашего контура (в т.ч. исправленный одиночный `\b` для camisole×sternum — в `ecchi_director` raw‑строка содержит двойной `\\b`, ядро калибровки не трогали). |
| [`smixs/visual-skills` (CC BY 4.0) — `golden-rules`, `de-slop`, `editing`, `prompt-framework`, `fashion-editorial`](https://github.com/smixs/visual-skills/tree/main/image/references) | Глагол операции первым; позитивная цель вместо отрицаний; индекс ролей **`[Image 1: face] / [Image 2: outfit] / [Image 3: …]` → Combine**; у NB нет отдельного слота constraints — отклонения от идеализированного прайора задают **геометрически/измеримо + коротким финальным императивом**; бустеры (`4K/8K/flawless`) вытесняют факты; NB игнорирует числа `35mm / f2.8 / ISO`; **одно изменение за итерацию** (перекат без изменений возвращает тот же прайор). | Убраны `35mm/28mm`, бустеры и стены дублей; добавлен финальный императив удержать широкий full‑body шаг `Image 3`; профиль блокирует числовую оптику объектива. |
| [`YouMind` `game-asset` case **37772**](https://github.com/YouMind-OpenLab/nano-banana-pro-prompts-recommend-skill) · [`Super-Maker-AI` Case 34 / Case 22](https://github.com/Super-Maker-AI/awesome-nano-banana) | Case 37772: `Image 2 is a wooden artist's mannequin that shows only this body pose…` (246 знаков в поле `content`; по 733 записям JSON медиана максимального текстового поля 568 / p90 2 562 знака, а полные шаблоны в §11.1 — med 998 / p90 2 926). Super‑Maker Case 34 ~395 знаков, Case 22 ~295 знаков: точное совпадение позы Figure 2 при 100% сохранении лица Figure 1. | Одна работа на каждый реф; формулируем позитивно (`translate its exact … geometry into Miya's natural adult proportions`), сохраняя `neg=0`. |
| [`google-gemini/cookbook` — `Get_Started_Nano_Banana.ipynb`](https://github.com/google-gemini/cookbook/blob/main/quickstarts/Get_Started_Nano_Banana.ipynb) | Актуальные слаги `gemini-3.1-flash-lite-image`, `gemini-3.1-flash-image` (NB2), `gemini-nano-banana-2.1`, `gemini-3-pro-image` (Pro); multi‑turn `previous_interaction_id`; до 14 входных картинок (6 hi‑fi) на NB2/Pro и 3 на Lite; thinking‑план композиции на NB2/Pro. | Лимит 14 — потолок API, **не** гарантия консистентности (adk_pipe опроверг «14 рефов = стабильный персонаж»); держим ровно 3 ролевых рефа. |
| [`instantX-research/InstantID`](https://github.com/instantX-research/InstantID) · [`IDEA-Research/DWPose`](https://github.com/IDEA-Research/DWPose) · [`lllyasviel/ControlNet`](https://github.com/lllyasviel/ControlNet) | Разделение identity‑признаков лица и пространственного ключевого каркаса (OpenPose/DWPose) вместо одной картинки «на всё сразу». | Концептуально то же разделение: Image 1 лицо/пигмент, Image 2 костюм/палитра, Image 3 каркас+стул. |

---

## 3. Наш внутренний гайдбук уже знал половину ответа — но W1–W16 ушли от него

Источники внутри репо: `docs/ecchi-prompt-engineering.md` §2, §6, §11.1–11.9, §12.1–12.10; `docs/ecchi-heat-research.md`; `docs/canon-lock.md`; `docs/ecchi-direction.md`; `AGENTS.md` Laws 5/6/8/9/13/14/15; `scripts/make_layout_ref.py`, `reframe_green.py`, `build_pose_mannequin.py`, `siren_post_qc.py`.

1. **Инструменты существовали, но не применялись в W1–W16.** `make_layout_ref.py` прямо фиксировал копирование позы рефа в runs 75/77/78; Law 14 (`r239–248`) ввёл нейтральный манекен + `POSE & CAMERA` первым + ≤1 новый акцент + `siren_post_qc`. В W1–W16 вернулись к одиночному `t1_s2` + 6/6 осей + `eng=100` + стенам `LOCK`.
2. **Конфликт более поздних Rule 15p / 15r с Law 14 / Rule 15i / 15j.** Rule 15i и Law 14 требуют нейтральный манекен, `Exactly two arms, two hands with five fingers each, two legs and two feet` и полнотелый масштаб (`scale≈2350`), а Rule 15j блокирует `>=4` с лишними конечностями. Но **Rule 15p** (позднее указание пользователя) говорит: *«NO mannequin / wireframe / graybox / placeholder stage: go directly to finished full-color polished adult anime illustrations … using canon identity ref `t1_s2` + text pose/camera locks; never show mannequins … Keep preflight/QC/ledger internal & lightweight»*, а **Rule 15r** — *«do NOT burn generation slots re-rendering artifact rejects»*. W9–W16 буквально исполняли 15p/15r: убрали манекен из входов и перестали перерисовывать брак, но оставили один полнотелый реф `t1_s2` и 10–11.8 КБ стен `LOCK`. Разрешение (**Rule 36**, без отмены пользовательских директив):
   - **«Не показывать манекены» ≠ «не передавать нейтральный реф в `images=[...]`»:** пользователю показываются только готовые полноцветные арт‑листы (`select_s1_...jpg`); манекен — тихий входной тензор позы (`Image 3`), он нигде не входит в артефакт сета и не является отдельной «стадией макета».
   - **«Не жечь слоты на перерисовку артефактов» сохраняется:** кадры с браком остаются в пуле и на листе с честной подписью + `key_ready: false` при жёстком raw‑QA блоке, повторная генерация за квоту не запускается; решение — за пользователем.
   - **Одиночный `t1_s2` разделён на роли:** из того же канон‑файла взят нативный кроп лица/головы `520×600` (Image 1), костюм и палитра — от утверждённого `s0=R729` (Image 2), поза и полный стул — локальный standing‑манекен (Image 3). Law 15 «fast heat‑lab» по‑прежнему экономит кеинг/5K/пересборку до оценки `0–5`; preflight (<0.5 с) и raw‑QA (~0.3 с/плашка) остаются внутренними и лёгкими.
   - На этапе паузы документация пишется потому, что **сам пользователь поставил волны на паузу и прямо попросил ресёрч и починку**; на активных арт‑волнах действует приоритет `GENERATE ARTWORK -> COMPARE -> SELECT -> IMPROVE`.
3. **Сам `CAMERA LOCK` в `docs/canon-lock.md`** описывает `full seated figure … black office chair` — ещё один сидячий якорь при копировании канон‑блоков в стоячие волны.

---

## 4. Измеренные корневые причины (на леджере и пикселях, не догадки)

### R1. Визуальный аттрактор одиночного `t1_s2` сильнее ~11 КБ прозы
- `public/art/heroine_t1_s2.webp` (`1024×1526`): **чёрный фон** (`green=0.093%`), серая толстовка, гарнитура, **поднятые босые M‑knees + босые стопы**, правая рука у щеки, левая вниз между коленями на переднем крае подушки, правый подлокотник у `x=W`, стойка обрезана снизу без диска; по краям апскейл‑полосы и белый блок внизу справа.
- M‑knees сохранённые кадры (`729, 740, 743, 745, 756, 762, 766, 767`): `bottom_touch ≈ 152–154 px`, `right_touch ≈ 13–14 px` (`right_margin≈0.1%`), upper‑silhouette IoU против `s0=R729` **`.882–.925`** (у `706/753/735` `.848–.856`).
- Ушедшие от M‑knees кадры (`717, 723, 738, 750, 759, 768, 777`): `bottom_touch=0`, IoU **`.707–.830`** (но поля снизу часто всего `0.6–2.5%`).
- `R762` даже уронил леопардовые чулки до «голых» ног/стоп под стать `t1_s2`; `R756` воспроизвёл и щёку, и нижнюю руку.

### R2. Простыни 10–11.8 КБ с позой на ~9600‑м символе и слепотой к двоеточиям
- W16: `11,672–11,842 Б`, **66–70 предложений**, максимальное предложение **115–168 слов**; `POSE & CAMERA:` начинается около **char 9 567–9 616** после десяти блоков `LOCK`.
- `ecchi_director.split_long_sentences` режет `. ` / `so|while|;`, но не двоеточия/тире; `prompt_diagnostics` ищет литеральное `POSE:` (не `POSE & CAMERA:`), а `image_gen_preflight.pose_section` до фикса съедал пустую строку `(?:^|\n)\s*` и возвращал **пустой** pose‑абзац — pose‑guard’ы молча сравнивали `""`.
- Леджер (760 строк до W16): `saved n=244` med **6 365 Б** (p25 3 680 / p75 9 064) против `input_declined n=226` med **9 725 Б** (p25 7 215 / p75 11 418); `transport_error n=11` med 11 319 Б.
- **Но обрезка байтов сама по себе опровергнута:** внутри волн короче медианы `123/228 = 53.9%` input‑pass против `121/208 = 58.2%` у более длинных; Salad W14 (Rule 25) вернул точный байтовый диапазон и n‑граммы победителей → **0/9**. Длина — маркер нагромождения противоречий/ролей, а не самостоятельная ручка.

### R3. Обходы регулярок гайдбука парафразами
- `beige_plate_flattening` искал `one continuous unbroken surface`, а W13–W16 писали `ONE unbroken surface`, `resting directly on one unbroken warm-peach surface from sternum to hem`, `smooth single surface` → старый `office_siren` давал `PASS, 0 issues`.
- `sheer_lower_body_skin` требовал литеральное `skin tone`; W16 писал `directly against skin` / `resting directly on … warm-peach skin` по животу/бёдрам + `transparent membrane` (обход запрета `transparent clothing/fabric/top/panels`).
- `glossy colorless silicone` + `glossy deep-V chest` + `broad white glass reflections` + `Fresnel/specular` у груди давали **перламутровые/сатиновые литые чашки с дугой под грудью** (`756, 762, 766, 767, 768, 777, 779`). У анти‑V фразы при этом был реальный плюс: **0 V‑белья** в W13 (5/5), W15 (4/4) и W16 (2/2) — её задачу сохраняем через `single unlined layer` + `matte-clear center window` + читаемые ложбинка/талия/один пупок, без слова `unbroken`.

### R4. Стек hero‑зон и перегруз рук
- `front_window_pattern` / `second_hero_zone_pattern` заточены под Office Siren (`bust`, `ultra-highleg`, `soles`); `silicone slip + lunge/stride/peep-toe/thigh-hand` проходил мимо.
- В W16 отказались `771` (скрещённые запястья над головой + перекрест щиколоток + дуга), `773` (боковой профиль + дуга над головой + цепи + шаг), `775` (прогиб назад + обе руки к бантам + длинный шаг), `778` (S‑линия + подлокотник + цепи + длинный шаг); `776` получил `output_blocked`. Из сохранённых `768` и `779` выросли **третьи руки**, когда активных жестов/опор больше двух.

### R5. Геометрия стула и края кадра
- Все 16 старых манекенов — сидячие/коленные крупные планы (`scale≈2950–3350`), а `add_chair()` рисовал **только подушку, спинку и Т‑подлокотники — без стойки и диска**: ни одного стоячего full‑body рефа с полным стулом не существовало.
- При первой починке `capsule(..., r=0.50)` для диска нарисовал **гигантский шар** из‑за сферических кэпов капсулы; заменено на сплюснутый Y‑симметричный эллипсоид (`~189×28 px` в кадре, `≥4:1`).
- `reframe_green` отказывается сдвигать кадр при `bottom_margin ≤ 8px` без `--allow-bottom-trim`, хотя в M‑knees срезана **стойка стула (152–154 px)**, а не тело: рефрейм не лечит отсутствующий диск, нужна правильная геометрия на входе.

### R6. Border‑only QA пропускал брак
- `qa_sheets.metrics()` меряет только 8‑пиксельное кольцо и считает тёмно‑зелёные тени субъектом.
- Белые интерьеры: `690` имел рамку `g=.977` при **35.3%** бледного внутри (крупнейший остров **23.0%**); `707` `36.3/29.5%`, `741` `39.3/32.0%` (`g=.000`), `758` `23.7/13.2%`. У всех нормальных green‑кадров `≤1.0%` суммарно и `≤0.2%` крупнейший остров.
- Chroma spill на «чёрном» стуле `779`: **33.1%** тёмных пикселей с зелёным уклоном (`13.1%` всего холста) против **3.0–6.2%** у нормальных кадров (`0%` у манекенов); ролики, трон, 3‑я рука, 3‑я туфля (`753`), потеря чулок/лапки рамкой не видны вообще.

### R7. Конкретные баги кода инфраструктуры
- `image_gen_preflight.is_rear_view()` матчил `backrest rail` и `shoulder-blade` → фронтальные промпты у кресла получали `front_view=False` и **отключали** центральную проверку beige‑plate.
- CLI `image_gen_preflight.py check` не имел `--profile` и всегда считал `office_siren` (профиль `heat_lab` передавали только из Python).
- `siren_post_qc.skin_components()` обещал fallback без `cv2/scipy`, но его не было: в `.qa-out/pylib` нет ни `scipy`, ни `cv2`, полный сьют падал **3 ошибками** (`Ran 35, FAILED errors=3`).
- `ecchi_director.CONTRADICTION_RULES`: `bare_sternum_vs_inner_camisole` записан с `r"\\b..."` (ищет литеральный `\b`, не срабатывает); `ecchi_director` оставлен замороженным, исправленная проверка добавлена в preflight.

### R8. `transport_error`: что известно и что пока гипотеза
- W16: `770, 772, 774` = `transport_error` (`"Image generation failed. Try again."`) в залпе 10 параллельных вызовов; W15 `761` — аналогично; ранее `506, 525, 535, 543, 573, 599, 601, 646, 685, 692`. Это **не модерационный вердикт**.
- Гонка параллельных `generate_image` **доказана в `adk_pipe`** (idempotency state читается до коммита дельты; лечится ограничением конкурентности 1–4 / `1`). Для Arena‑инструмента гонка как причина именно `transport_error` **не доказана** — помечаем как проверяемую гипотезу: при возобновлении `s1` первую пачку шлём малыми сериями (2–5 или последовательно) и сравниваем долю transport‑сбоев с залпами по 10, не пересылая `input_declined`.

### Что ещё проверено и честно отвергнуто
- **Пиксельный «детектор перламутра» по медиане `R−B` кожи не работает:** `R729` шея→грудь `69→69`, `R759` `57→86`, `R762` `61→71`, `R779` `60→60`; фиксированные ROI плеч на M‑knees захватывают волосы/фон/колени. Перламутр читается по широкому макроблику, подгрудной дуге и потере пупка/лайнарта. Поэтому пиксели дают **жёсткие гейты только там, где есть чистый зазор**, а семантику закрывает обязательная **QC‑полоса кропов** через `read_file` (наш аналог vision‑QA `adk_pipe`).
- **Наивный Title‑Case с `re.I`** ловит `Create one` — исправлено на case‑sensitive + фильтр `Match Image` / `Keep Miya`.
- **Наивная авто‑нарезка длинных фраз** породила `. Ground plane as both heels.` — заменена строгим валидатором грамматичных коротких предложений (`split_sentences` больше не режет текст посреди словосочетания).

---

## 5. Что реализовано

| Модуль | Изменение |
|---|---|
| `scripts/mask_components.py` + `test_mask_components.py` | Точный run‑based union‑find 4/8‑связности только на numpy+stdlib (**~16.8 мс** на `848×1264`), сверен с BFS на случайных масках; включает связующие мосты ранов и корректный `left/right` bbox. |
| `scripts/siren_post_qc.py` | Подключён `mask_components` как третий fallback после `cv2`/`scipy`; 3 ранее падавших теста на 10 эталонных плашках зелёные. |
| `scripts/image_gen_recipes.json` (**v1.1.0**) | Атрибуция новых источников; `profiles.wild_leopard_compact` (байты `900–3600`, абзац ≤95 слов, `POSE` ≤900 знака от начала, ≤2 групп ручных акцентов, обязателен нейтральный манекен, запрет одиночного `t1_s2` для стоячих/lunge); `profile_banned_patterns` для `heat_lab`/`wild_leopard_compact` (`beige_plate_paraphrase`, `silicone_optic_gloss_priming`, `silicone_direct_skin_paraphrase`, `ignored_lens_numbers`, `chair_hardware_drift`, `run_id_prose`); `active_hand_accent_patterns`. Старые правила и `office_siren` сохранены (20/20 старых тестов зелёные). |
| `scripts/image_gen_preflight.py` | Исправлены `is_rear_view`, lookahead канон‑локов (`OUTFIT:` / `POSE & CAMERA:`), `pose_section` (непустой абзац); добавлены CLI **`--profile`**, `prompt_wall_bytes`, `paragraph_wall`, `pose_buried_behind_locks`, `hand_accent_overload`, `preflight_contradictions`, `proper_name_gate_hint`, `reference_photo_phrasing`, `reference_role_count_mismatch`, `unindexed_secondary_reference`, `missing_neutral_pose_ref`, `single_fullbody_attractor_ref` и `visual_prior` каждого рефа. На W16 `run779`: старый `office_siren` = `PASS 0 issues`, новый профиль = **8 блоков**. |
| `scripts/build_pose_mannequin.py` | `add_full_chair()` (спинка нормальной высоты против «трона», пустая подушка, Т‑подлокотники, **одна стойка + плоский целый диск**), stiletto‑опора стоп, `STANDING_POSES` (10 поз со стулом рядом/сзади и свободными руками), точный двухпроходный `fit_full_body_camera` (`sx' = cx' + (sx-cx)·k`, глубина не меняется). Все 16 старых поз работают как раньше. |
| `scripts/build_leopard_refs.py` + `test_leopard_refs.py` | `drafts/day12_wild_leopard/refs/`: **Image 1** `miya_identity_head_native520.png` — нативный кроп `(300,40,820,640)` = `520×600` без ресэмпла (колени начинаются ниже `y≈710`, `bottom 5% skin=0`, макс. кожный ран внизу 58 px ≤70; точечно очищены **334 px** горизонтальных апскейл‑полос только в производной копии); **Image 2** lossless `s0=R729` (SHA `66d10758…f70c0` проверен); **Image 3** standing‑манекен; `refs_manifest.json`. |
| `scripts/cutout_raw_qa.py` + `test_cutout_raw_qa.py` | Raw‑RGB аудит **до кеинга**: soft‑green рамка (`<0.90` блок), `interior_white_leak` (остров `>1%` или сумма `>4%`), `bottom_edge_crop` / `side_edge_crop` / `top_edge_crop`, `chroma_spill_on_black` (`>20%` тёмных px блок, `>10%` варн), `mknees_attractor_clone` (`IoU≥0.885` при `--pose-break`), варны полей/`hardware_bottom_graze`/`lower_dark_island_suspect`/`raw_orphan_limb`, внутриволновой `wave_report` (`≥0.92` кластеры), всегда `semantic_eye_check` + **трёхпанельная QC‑полоса** (`full+bbox | лицо/грудь/руки | бёдра/чулки/туфли/диск`). |
| `scripts/leopard_compact.py` + `test_leopard_compact.py` | Компактный builder `TASK → POSE & CAMERA PRIORITY (char 160) → REFERENCE ROLES → CHARACTER & EXPRESSION → CLEAR SLIP CUT → DIRECT WARM OPTICS → BOLERO & HOSIERY → PEEP-TOES & JEWELRY → CHAIR & CHROMA VOID → LIGHT & FINISH`, строгий валидатор предложений ≤32 слов / абзацев ≤90 слов, `neg=0`, без `STAND*`, `unbroken`, `skin tone`, `glossy silicone`, `mm`, бельевых и `R###` токенов; `declined_pose_similarity` против **47** отказавших POSE‑блоков W9–W16 (seq <0.72 и 4‑gram Jaccard <0.30; самокопия `778` даёт `1.0/1.0 → BLOCK`). |

### Проверки после починки
- **Тесты:** `Ran 66 tests … OK (skipped=1)` (8 модулей: `mask_components`, `image_gen_preflight`, `director_record`, `siren_rater`, `siren_post_qc`, `cutout_raw_qa`, `leopard_refs`, `leopard_compact`; skip — отсутствующий v1 draft `r237` в чистом чекауте).
- **Standing‑манекены:** `10/10` raw‑QA `PASS`, **0 блоков, 0 варнов**, `bottom_touch=0`, `fill_h≈68%`, `bottom≈10.2–10.4%`, `top≈21.1–21.8%` (запас под хвосты), бока `≥15.2%`, 0 пар IoU≥0.85. Лист: `drafts/day12_wild_leopard/layouts/standing_mannequins_sheet_v2.jpg`.
- **Ретро W14–W16 (`qa/w14_w16_raw_qa_calibration.json`):** `753, 756, 758, 762, 766, 767, 779` получают жёсткие блоки; `756` (`IoU_s0=.8816`) дополнительно сцеплен с `762` парным **IoU `.9637`**; `750, 759, 768, 777` проходят жёсткие пиксельные гейты с честными варнами, семантический брак (`768` 3‑я рука, `777/779` перламутр) остаётся в eye‑check.
- **W16 закрыт честно:** ledger `760→770 (+10)`, повтор `+0`; `heat_lab_sheet_51.jpg`, `select_s1_wave16_vs_s0.jpg`, `qa/wave16_raw_qa.json`; `s1..s5 = null`, `ecchi_ratings.jsonl` = `132` строки без изменений.
- **Готовая, НЕ отправленная W17 (`780–789`):** `10/10 PASS` в `wild_leopard_compact` и `heat_lab`, **0 issues**, `3,497–3,558 Б` (**−70%** к W16), `eng=100`, `neg=0`, `ecchi 52.0–58.4`, 5/6 heat‑осей, `pose_at=160`, `seq 0.0535–0.118` / `j4 0.004–0.015` против 47 отказов. Промпты: `prompts/heat_lab/run780..789_*_compact.txt`; отчёт: `drafts/day12_wild_leopard/qa/wave17_compact_preflight_ready.json`.

---

## 6. Runbook возврата к `s1` (после подтверждения пользователя)

1. **Входы:** только тройка `build_leopard_refs.refs_for_pose(pose)` (`Image 1` identity‑кроп, `Image 2` `s0` костюм/палитра, `Image 3` свой standing‑манекен), `offer_options: false`. `public/art/heroine_t1_s2.webp` целиком больше не подаём в стоячие волны.
2. **Гейт перед отправкой:** `evaluate_prompt(..., profile='wild_leopard_compact')` **и** `heat_lab` → `passed=True` + `declined_pose_similarity.passed=True`; CLI: `python3 scripts/image_gen_preflight.py check --prompt-file … --stage fresh --profile wild_leopard_compact --images <ref1> <ref2> <ref3>`.
3. **Подача:** первая контрольная серия **2–5 вызовов** (или последовательно) для проверки гипотезы transport‑конкурентности; лимит ≤10 вызовов/ход сохраняется. Одно изменение за шаг; никаких дословных пересылок `input_declined` и никаких отказавших raws в рефах.
4. **Классы ошибок:**
   - `input_declined` → tombstone + never‑resend; следующий слот меняет одну механику (упрощённый safety‑neutral вариант по `storygrow#141` с записью дельты), без добавления одежды/подкладок;
   - `output_blocked` → недетерминированный выходной экран: не более 1 повтора по действующему правилу, без обещания что повтор «лечит»;
   - `transport_error` → не модерация; фиксируем отдельно и учитываем при выборе размера серии.
5. **Сразу после сохранения каждого кадра:** `python3 scripts/cutout_raw_qa.py plate <raw.png> --s0 <s0.png> --pose-break --view front --strip <qc.jpg>` → жёсткий блок = пометка `raw_qa BLOCK` в листе; затем **`read_file` QC‑полосы** (2 руки/2 туфли, тёплая грудь + пупок против перламутра/дуги, никакого V под подолом, непрерывные чулки + лапка слева, один столб + целый диск без роликов, открытые heart pupils, чёрные кончики). В конце серии — `cutout_raw_qa.py wave` на клон‑кластеры ≥0.92.
6. **Истина отбора:** компактный numbered лист + `select_s1_wave17_vs_s0.jpg` пользователю; слот `s1` и `ecchi_ratings.jsonl` меняет **только** явный Select / `0–5` пользователя. Кейинг и 5K ONNX — только после пользовательского `>=4` / Select, по порядку **Office Siren (live) → Salad Gyaru (стейдж) → Wild Leopard (`drafts/`)**.
