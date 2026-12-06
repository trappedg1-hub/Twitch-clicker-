# Office Siren Wave — `ecchi-siren-v46` v2 (director v4.6.2, прогоны 1–248)

10 вертикальных 2:3 вырезных pinup-плашек Мии в костюме **Office Siren**: полупрозрачный кремовый шифон, ослабленный чёрный галстук, низкие прямоугольные очки, микро-карандаш юбка, подтяжки с металлическими клипсами, 10-den нейлоновая дымка со стременем — в канонной рисовке (тонкий тёмно-серый лайн, мягкий аэрограф, холодные розово-фиолетовые тени, влажные блики).

> Постоянные правила: корневой **`AGENTS.md`** (#1–#14), текстовый гейт `scripts/image_gen_preflight.py`, пиксельный пост-QC `scripts/siren_post_qc.py`, локальные манекены `scripts/build_pose_mannequin.py`, база рецептов `scripts/image_gen_recipes.json`, ресёрч и живые матрицы — `docs/ecchi-prompt-engineering.md` **§12.1–§12.7**.

## Статус: 10 / 10 слотов готовы, 10 / 10 уникальных силуэтов, 5K ONNX `passed: true`

Граница контента: **не-явный этти / пин-ап** (открытые плечи и спина, прозрачный шифон, глубокий V-ворот, натяжка ткани, расстёгнутые подвязки, мимика и блики). Явная наготу (соски/ареолы) и хентай не генерируются: цветовые акценты `rose-mauve` дают мягкое затенение под шифоном, визуально близкое к бесшовному бандо, а не отдельную анатомию.

| Плашка (слаг фиксирован для рига) | Прогон | Ракурс / жест | `detail_keep` 5K |
|---|---:|---|---:|
| `siren_01_open_knee_bralette_recline` | 246 | фронт, локоть на подлокотнике, палец под подбородком, голые плечи | 1.614 |
| `siren_02_stirrup_soles_lens` | 232 | спина 3/4, сбор волос на разведённых коленях + обе стременные подошвы | 1.835 |
| `siren_03_aori_straddle_lean_back` | 240 | фронт, наклон на правый подлокотник, пальцы на узле галстука у глубокого V-ворота | 1.810 |
| `siren_04_overhead_wrist_cross_underarm` | 248 | фронт 3/4, прядь за ухо, шифон спущен с обоих плеч, S-линия | 1.799 |
| `siren_05_rear_kneel_lookback_back` | 207 | спина, колени на сиденье, лопатки/ямочки/пот + подошвы | 2.860 |
| `siren_06_butterfly_fukan_tie_cleavage` | 241 | фронт, локти на коленях, переплетённые пальцы под подбородком, открытые плечи | 1.993 |
| `siren_07_static_stocking_cuff_contrast` | 227 | боковой профиль на краю сиденья, хвост галстука за спиной | 1.641 |
| `siren_08_kneel_forward_collarbone_tie` | 229 | спина 3/4, подбородок у запястья на спинке стула | 1.896 |
| `siren_09_bent_backrest_rear_soles` | 217 | верхом лицом к спинке, Y-галстук между голыми лопатками | 1.511 |
| `siren_10_finale_open_knee_max_heat` | 236 | фронт-финал, единственный overhead-силуэт сета, крупный срез 86% до валиков чулок | 1.916 |

- Все 10 плашек: `pinup_usable=true`, `leftover_green=0.0`, `side_clip=False`, `alpha_blur=1.2`, мастер `3392×5056` (`masters5k/*_5k.webp`), игровой спрайт `1024×1526` (`game/*_1024x1526.webp`).
- Разнообразие поз: **`clone_clusters=[]`, `distinct_silhouettes=10/10`, `passed=true`** (`previews/set_diversity_report.json`, порог IoU `0.92`). Пять фронтальных + пять задних/боковых силуэтов; в финале `siren_10` оставлен ровно один overhead-силуэт.
- Контакт-лист: `previews/contact_sheet.jpg` (v2); сравнение семи манекен-жестов: `previews/mannequin_gestures_7up.jpg`.

## Ключевые выводы живых прогонов `189–248`

1. **Матрица одной hero-зоны (`189–218`):** открытое окно рубашки спереди проходит (`195, 198, 211, 214`) только с `heroine_t1_s2` + `heat_28` + симметричные скрещённые запястья + плотно сжатые бёдра + высокая микро-юбка. Добавление разведённых коленей/подошв, одиночного рефа без `heat_28`, рискованного Image 2 (`heat_24/26/27/29`, `max_02`) или глагола `unbutton` на доноре с видимой грудью даёт `input_declined`. Спина 3/4 проходит (`207, 217`) без упоминания боковой груди в тексте (`218` отклонён).
2. **Перекраска лифа в шифон — тупик (`219–238`):** `r163/175/179/219/222/223` сохраняют слой топика под рубашкой (`art_reject`, гейт `bodice_recolor_underlayer`). Релайт на уже прозрачных донорах (`220/221`) даёт `input_declined`. В `r234–238` однослойный шифон поверх груди прошёл фильтр 5/5, но `r237` получил оторванную третью ногу (отбракован пиксельным пост-QC), а 5 фронтальных кадров клонировали руки `heat_28` (IoU `0.94–0.99`). `output_blocked` (`226`) подтверждённо стохастичен: дословный единственный ретрай `229` прошёл.
3. **Манекен-замок позы (`239–248`, 7/10 PASS):** локальный нейтральный манекен на `#00FF00` (YouMind `game-asset` id `37772`) + `POSE & CAMERA PRIORITY` первым блоком (PicoTrex Pro) сломали клон `heat_28` без роста экспозиции Image 2. Правила: один жест + одна камера на 82–84% высоты; второй фетиш-глагол в руке (`242`: касание валика чулка), стопка «палец на очках + aori + 86%» (`243`) и кроп 85% на наклоне с галстуком (`247`, тогда как 82% `240` прошёл) дают `input_declined`. Опущенные руки манекена сами роняют шифон с обоих плеч (`240/241/246/248`); поднятая рука удерживает рукав (`239/244`).

## Воспроизводимость пайплайна

0. **Текстовый префлайт перед `generate_image`:**
   `export PYTHONPATH=.qa-out/pylib:scripts && python3 scripts/image_gen_preflight.py check --prompt-file <cand.txt> --stage <fresh|edit> [--images ref1 ref2 | --donor-image donor.png --hops N]`
   Для нового жеста сначала локально отрендерить реф: `python3 scripts/build_pose_mannequin.py <pose> --out-dir deliverables/ecchi-siren-v46/layouts`
1. `python3 scripts/reframe_green.py <raw.png> <out.png> --target-top-pct 15.0 --allow-bottom-trim --trim-hardware`
2. `python3 scripts/key_plate.py <out.png> <tmp_keyed.webp> --native`
3. `python3 scripts/fit_cutout.py <tmp_keyed.webp> keyed/<slug>.webp --top-pct 15.0 --side-pct 8.0 --bottom-pct 1.5`
4. Аудит кадра + пиксельный пост-QC:
   `python3 scripts/ecchi_director.py audit keyed/<slug>.webp --framing pinup --json-out previews/<slug>_audit.json`
   `python3 scripts/siren_post_qc.py plate keyed/<slug>.webp --view <front|rear> --against-set keyed/siren_*.webp`
5. 5K-мастер и игровой спрайт (только настоящий Real-ESRGAN, никакого Lanczos):
   `python3 scripts/upscale_5k.py keyed/<slug>.webp --backend onnx --onnx-model .qa-out/models/RealESRGAN_ANIME_6B_512x512.onnx --onnx-batch 1 --alpha-blur 1.2 --master masters5k/<slug>_5k.webp --game game/<slug>_1024x1526.webp --report masters5k/<slug>_report.json`
6. Гейт всего сета: `python3 scripts/siren_post_qc.py set deliverables/ecchi-siren-v46/keyed --max-cluster 2`
7. Журнал строго одним писателем: `ecchi_director.py record` (~2.5 с на прогон, LOO-CV пропускается при записи; полный LOO — через `ecchi_director.py stats`). Томбстоуны `not_sent_cancelled` / `not_sent_transport` не загрязняют калибровку (`248` строк в `scripts/ecchi_runs.jsonl`).
8. Тесты:
   `python3 -m unittest scripts.test_image_gen_preflight scripts.test_siren_post_qc` (25 тестов)
   `python3 -m unittest discover -s tests -p "*_test.py"` (168 тестов)
