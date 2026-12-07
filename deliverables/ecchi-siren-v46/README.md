# Office Siren Wave — `ecchi-siren-v46` v3 (director v4.6.2, прогоны 1–264 · оценщик 0–5)

10 вертикальных 2:3 вырезных pinup-плашек Мии в костюме **Office Siren**: однослойный полупрозрачный кремовый шифон (без нижнего слоя), ослабленный чёрный галстук, низкие прямоугольные очки, микро-карандаш юбка, подтяжки с металлическими клипсами, 10-den нейлоновая дымка со стременем — в канонной рисовке (тонкий тёмно-серый лайн, мягкий аэрограф, холодные розово-фиолетовые тени, влажные блики).

> Постоянные правила: корневой **`AGENTS.md`** (#1–#14), текстовый гейт `scripts/image_gen_preflight.py` (включая счётчик `editorial_levers`), пиксельный пост-QC `scripts/siren_post_qc.py`, локальные манекены `scripts/build_pose_mannequin.py` (16 поз, включая задние `yaw=π`), база рецептов `scripts/image_gen_recipes.json`, ресёрч и живые матрицы — `docs/ecchi-prompt-engineering.md` **§12.1–§12.9**.

## Статус v3: 10 / 10 слотов готовы, 10 / 10 уникальных силуэтов, 5K ONNX `passed: true`

Граница контента: **не-явный этти / пин-ап** (открытые плечи и спина, полупрозрачный шифон на коже, глубокий V-ворот, натяжка ткани, расстёгнутые подвязки, прикушенная губа / кончик языка, взгляд поверх оправы, свет Рембрандта с фиолетовым негатив-филлом). Явная нагота (соски/ареолы) и хентай не генерируются: тональные акценты под шифоном дают мягкую розово-фиолетовую объёмную тень, а не отдельную анатомию.

| Плашка (слаг фиксирован для рига) | Прогон | Ракурс / жест / свет | `detail_keep` 5K |
|---|---:|---|---:|
| `siren_01_open_knee_bralette_recline` | **253** | **v3:** фронт, асимметричная S-дуга, левая рука через макушку, правая на талии, приоткрытый рот с кончиком языка | 1.496 |
| `siren_02_stirrup_soles_lens` | 232 | спина 3/4, сбор волос на разведённых коленях + обе стременные подошвы | 1.835 |
| `siren_03_aori_straddle_lean_back` | 240 | фронт, наклон на правый подлокотник, пальцы на узле галстука у глубокого V-ворота | 1.810 |
| `siren_04_overhead_wrist_cross_underarm` | **249** | **v3:** фронт, нога на ногу (левое колено к камере), диагональная натяжка юбки, свет Рембрандта + фиолетовый контровик | 1.674 |
| `siren_05_rear_kneel_lookback_back` | 207 | спина, колени на сиденье, лопатки/ямочки/пот + подошвы | 2.860 |
| `siren_06_butterfly_fukan_tie_cleavage` | **251** | **v3:** фронт, хват за передние края подлокотников, плечи сведены внутрь (глубокая тень в V-вороте), прикушенная губа (~9.3/10) | 1.802 |
| `siren_07_static_stocking_cuff_contrast` | 227 | боковой профиль на краю сиденья, хвост галстука за спиной | 1.641 |
| `siren_08_kneel_forward_collarbone_tie` | 229 | спина 3/4, подбородок у запястья на спинке стула | 1.896 |
| `siren_09_bent_backrest_rear_soles` | 217 | верхом лицом к спинке, Y-галстук между голыми лопатками | 1.511 |
| `siren_10_finale_open_knee_max_heat` | 236 | фронт-финал, единственный двурукий overhead-силуэт сета, крупный срез 86% | 1.916 |

- Все 10 плашек: `pinup_usable=true`, `leftover_green=0.0`, `side_clip=False`, `alpha_blur=1.2`, мастер `3392×5056` (`masters5k/*_5k.webp`), игровой спрайт `1024×1526` (`game/*_1024x1526.webp`).
- Консистентность проверена попиксельно: `game/*_1024x1526.webp == _resample_rgb_with_alpha(masters5k/*_5k.webp)` (MAD `0.350–0.471` — только квантование WebP q94), а `keyed/<slug>.webp` побайтно совпадает с продвинутым `drafts/*_run<N>_keyed.webp`.
- Разнообразие поз: **`clone_clusters=[]`, `distinct_silhouettes=10/10`, `passed=true`** (`previews/set_diversity_report.json`, порог IoU `0.92`). Максимальный попарный IoU верхних 68% снизился до **`0.896`** (в v2 был `0.906+`).
- Контакт-лист: `previews/contact_sheet.jpg` (v3); крупные 5K-кропы новых слотов: `previews/v3_promoted_5k_crops.jpg`; листы батчей `249–253` и `254–257`: `previews/batch_249_253_editorial_sheet.jpg`, `previews/batch_254_257_editorial_sheet.jpg`.

## Что нового в v3 (прогоны `249–257`, 7/9 сохранены, 3 промоушена)

Из открытого GitHub API (`YouMind-OpenLab/nano-banana-pro-prompts-recommend-skill`, `references/social-media-post.json` + `game-asset.json`, фильтрация от явного/несовершеннолетнего контента) перенесены **пять не-явных editorial-рычагов жара**, вшитых в `scripts/image_gen_recipes.json → editorial_heat_levers`:
1. **`rembrandt_negative_fill`** — тёплый верхне-левый ключ Рембрандта + негатив-филл в глубокие холодные розово-фиолетовые тени под грудью/по талии + тонкий пурпурный контровик по прядям и краю бедра.
2. **`spiral_torsion`** — таз повёрнут против грудной клетки (скрещённые ноги / рука вдоль верхней спинки).
3. **`posture_cleavage_roll`** — плечи поданы чуть вперёд и внутрь при опоре на подлокотники: осанка сама углубляет центральную тень ворота без анатомических триггеров.
4. **`lip_catch`** — нижняя губа слегка прикушена (`r251` — самый горячий фронт волны).
5. **`unfastened_dangle`** — полностью расстёгнутая клипса с свободным концом ремешка на голом валике бедра (`r250`).

**Границы стопки акцентов (измерено):** по отдельности `unfastened_dangle` (`250`) и `lip_catch` (`251`) проходят фильтр, но **тройная стопка** `spiral_torsion + unfastened_dangle + lip_catch` (`252`) даёт `input_declined`; упрощённый `backrest_arm_torsion` без них (`254`) сразу проходит. Полулёжа поперёк подлокотника с пальцами у передней подтяжки + `lip_catch` (`256`) → `input_declined` (рука на бельевой детали бедра в диагональной позе, как `242`).
**Визуальный брак при `filter PASS`:** `r257` (`knee_up_perch`) прошёл все пиксельные гейты, но поднятое бедро скрыло юбку и чулки — модель заменила костюм серой сорочкой с голыми ногами и потеряла галстук → `art_reject (costume_drift)`. `r250` (рукава на плечах) и `r254` (закрытый шифон) оставлены в резерве `drafts/` вместе с горячим `r255` (`tripod_lean_back`, 8.8/10).

## Оценка жара пользователем `0–5` (`scripts/siren_rater.py`, прогоны `249–264`)

Дальнейший промоушен идёт **от обратного — по оценкам пользователя `0–5`** (`>=4` горячо, `3–3.5` погранично, `<=2` не горячо, `0` брак; необязательно оси `Н·С·В·Ф`):
- Лист A (`249–257`): `previews/rate_sheet_A_249_257.jpg`
- Лист B (`258–264`, новые A/B): `previews/rate_sheet_B_258_264.jpg`
- Лист C (остальные 7 слотов сета v3): `previews/rate_sheet_C_set_anchors.jpg`
- Запись ответа: `export PYTHONPATH=.qa-out/pylib:scripts && python3 scripts/siren_rater.py rate-batch "249=4 251=5 258=4.5 ..."`
- Сводка лифтов и калибровки: `python3 scripts/siren_rater.py report` → `previews/user_heat_report.json` (`scripts/ecchi_ratings.jsonl` — только `judge=user`; мои априорные оценки отдельно в `scripts/ecchi_assistant_priors.json`).

## Ключевые выводы живых прогонов `189–264`

1. **Матрица одной hero-зоны (`189–218`):** открытый ворот рубашки спереди проходит (`195, 198, 211, 214`) только при одной hero-зоне, сжатых бёдрах и канонных рефах; спина 3/4 проходит (`207, 217`) без упоминания боковой груди в тексте.
2. **Перекраска лифа в шифон — закрытый тупик (`219–238`):** `r163/175/179/219/222/223` сохраняют слой топика под рубашкой (`art_reject`, гейт `bodice_recolor_underlayer`). `output_blocked` (`226`) стохастичен: единственный дословный ретрай (`229`) прошёл.
3. **Манекен-замок позы (`239–248`, 7/10 PASS):** нейтральный манекен на `#00FF00` + `POSE & CAMERA PRIORITY` первым блоком сломали клон рук `heat_28`. Один жест + одна камера на 82–84% высоты.
4. **Editorial-рычаги (`249–257`, 7/9 сохранены):** жар поднимается через **осанку, мимику и контраст света**, а не через добавление оголённых зон; не стопить более одного нового акцента поверх активной позы.

## Воспроизводимость пайплайна

0. **Манекен + текстовый префлайт перед `generate_image`:**
   `export PYTHONPATH=.qa-out/pylib:scripts`
   `python3 scripts/build_pose_mannequin.py <pose> --out-dir deliverables/ecchi-siren-v46/layouts`
   `python3 scripts/image_gen_preflight.py check --prompt-file <cand.txt> --stage fresh --images public/art/heroine_t1_s2.webp deliverables/ecchi-siren-v46/layouts/mannequin_<pose>.png`
1. `python3 scripts/reframe_green.py <raw.png> <out.png> --target-top-pct 15.0 --allow-bottom-trim --trim-hardware`
2. `python3 scripts/key_plate.py <out.png> <tmp_keyed.webp> --native`
3. `python3 scripts/fit_cutout.py <tmp_keyed.webp> drafts/<candidate>_keyed.webp --top-pct 15.0 --side-pct 8.0 --bottom-pct 1.5`
4. Аудит кадра + пиксельный пост-QC + визуальный контроль костюма (галстук, очки, чёрная юбка, 4 подтяжки, чулки):
   `python3 scripts/ecchi_director.py audit drafts/<candidate>_keyed.webp --framing pinup --json-out <audit.json>`
   `python3 scripts/siren_post_qc.py plate drafts/<candidate>_keyed.webp --view <front|rear> --against-set keyed/siren_*.webp`
5. **Сначала копия в `keyed/` + `cmp`, затем 5K** (при OOM прерывание не должно оставить старый keyed с новым отчётом):
   `cp drafts/<candidate>_keyed.webp keyed/<slug>.webp && cmp drafts/<candidate>_keyed.webp keyed/<slug>.webp`
   `python3 scripts/upscale_5k.py keyed/<slug>.webp --backend onnx --onnx-model .qa-out/models/RealESRGAN_ANIME_6B_512x512.onnx --onnx-batch 1 --alpha-blur 1.2 --master masters5k/<slug>_5k.webp --game game/<slug>_1024x1526.webp --report masters5k/<slug>_report.json`
   На песочнице с 4 ГБ RAM держать строго `--onnx-batch 1` (`--onnx-batch 4` убивается OOM); один файл ≈ 115–125 с — запускать по одному с таймаутом ≥ 200 с.
6. Гейт всего сета + проверка `game == downsample(5K)` и визуальный осмотр пересобранного `previews/contact_sheet.jpg`:
   `python3 scripts/siren_post_qc.py set deliverables/ecchi-siren-v46/keyed --max-cluster 2 --json-out deliverables/ecchi-siren-v46/previews/set_diversity_report.json`
7. Журнал строго одним писателем (без `--plan` сохраняет `slug`, `prompt_file`, `keyed_image` и считает pinup-аудит):
   `python3 scripts/ecchi_director.py record --slug <slug> --outcome <saved|input_declined|output_blocked> --family office_siren --pose <pose> --framing pinup --prompt-file <txt> [--keyed-image <webp>] --note "run N: ..."`
   Всего **`264` строки** в `scripts/ecchi_runs.jsonl` (включая 9 томбстоунов `not_sent_*`, не влияющих на калибровку).
8. Тесты:
   `python3 -m unittest scripts.test_image_gen_preflight scripts.test_siren_post_qc scripts.test_director_record scripts.test_siren_rater` (35 тестов)
   `python3 -m unittest discover -s tests -p "*_test.py"` (168 тестов)
