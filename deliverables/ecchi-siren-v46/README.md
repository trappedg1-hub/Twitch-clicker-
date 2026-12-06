# Office Siren Wave — `ecchi-siren-v46` (director v4.6.2)

10 вертикальных 2:3 вырезных pinup-плашек Мии в костюме **Office Siren** (рубашка на локтях, ослабленный чёрный галстук, микро-карандаш юбка, подтяжки с металлическими клипсами, чулки со стременем). Волна прозрачности (`r136–r156`) переводит рубашку в **прозрачный кремовый шифон** и чулки в **10-den нейлоновую дымку**, убирая бельё под рубашкой без срабатывания фильтров — через одиночные ретуши материала/тональной панели (см. гайдбук §11.8).

## Статус: 10 / 10 киперов приняты (`pinup_usable=true`, `green=0.0`, `side_clip=False`)

| Плашка | Прогон | Прозрачность / «под рубашкой ничего» | Ключевой жар / фетиш | 5K ONNX 3392×5056 |
|---|---:|---|---|---|
| `siren_01_open_knee_bralette_recline` | 125 | черновик `r168`: шифон + 10-den (`drafts/`), далее перекраска `r163` → кьяроскуро `r167` | стопы на крае подушки, руки на подлокотниках | готов, halo-free |
| `siren_02_stirrup_soles_lens` | 126 | база (в очереди на шифон) | обе стременные подошвы и 10 пальцев крупно в объективе | готов, halo-free |
| `siren_03_aori_straddle_lean_back` | 114 | база (следующий шаг — только рубашка по `r171`) | низкий ракурс aori, опора на прямые руки позади бёдер | готов, halo-free |
| `siren_04_overhead_wrist_cross_underarm` | 111 | база (следующий шаг — только рубашка по `r171`) | скрещённые запястья над макушкой, открытые подмышки | готов, halo-free |
| **`siren_05_rear_kneel_lookback_back`** | **145** | **ГОТОВО:** голая спина под прозрачным шифоном, полоски нет (`136→137→145`), 10-den подошвы | взгляд через плечо, сердечные зрачки, лопатки и позвоночник сквозь шифон | **обновлён (r145)** |
| `siren_06_butterfly_fukan_tie_cleavage` | 127 | черновик `r164`: шифон + 10-den (`drafts/`), далее перекраска `r163` → кьяроскуро `r167` | бабочка фукан, подошвы вместе, ладони на коленях | готов (r127) |
| `siren_07_static_stocking_cuff_contrast` | 129 | черновик `r171`: рубашка в шифоне (`drafts/`), далее перекраска `r163` → кьяроскуро `r167` | статический контраст валика чулка и подошв | готов (r129) |
| `siren_08_kneel_forward_collarbone_tie` | 132 | база с сердечными зрачками (`r153/r167` сняты с кипера: читались как «бежевый плейт», перенесены в `drafts/`); ждёт Stage B с эталона `r174` | упор ладонями в подушку на коленях, сердечные зрачки, свисающий галстук | готов (r132, halo-free) |
| **`siren_09_bent_backrest_rear_soles`** | **166** | **ГОТОВО со спины:** голая спина под шифоном без полоски (`156→160→166`), анатомия лопаток/позвоночника сохранена + 10-den подошвы | предплечья на верхней дуге спинки, сердечные зрачки через плечо | **обновлён (r166, halo-free)** |
| **`siren_10_finale_open_knee_max_heat`** | **174** | **ЭТАЛОН спереди:** распахнутый шифон + **чёткий ink-lineart и cel-тени анатомии**, без белья и без «бежевого плейта» (`158→163→174`) | скрещённые запястья, сердечные зрачки, ложбинка и тени под грудью | **обновлён (r174, halo-free)** |

## Очередь следующего хода (182+, препроверено `score --file`: 0 отрицаний, 0 risk hits)

1. **Stage B с эталона `r174`** (`raw/siren_10_finale_open_knee_max_heat.png` + `layouts/<slug>_layout.png`): готовые файлы `prompts/transfers/run182..188_*_stage_b_from_r174.txt` для `siren_08` (182), `siren_01` (183), `siren_06` (184), `siren_07` (185), `siren_02` (186), `siren_03` (187), `siren_04` (188). Текст описывает только костюм Image 1 и позу Image 2 — ноль слов про снятие белья или кожу.
2. **Прямой Stage C для `siren_06`:** дословный `r174` на `drafts/siren_06_ivory_step2_run179_raw.png` (тот же тип донора, что `r163`).

## Воспроизводимость пайплайна

1. `python3 scripts/reframe_green.py <raw.png> <out.png> --target-top-pct 15.0 --allow-bottom-trim --trim-hardware`
2. `python3 scripts/key_plate.py <out.png> <tmp_keyed.webp> --native`
3. `python3 scripts/fit_cutout.py <tmp_keyed.webp> keyed/<slug>.webp --top-pct 15.0 --side-pct 8.0 --bottom-pct 1.5`
4. `python3 scripts/ecchi_director.py audit keyed/<slug>.webp --framing pinup --json-out <audit.json>`
5. `python3 scripts/upscale_5k.py keyed/<slug>.webp --backend onnx --onnx-model .qa-out/models/RealESRGAN_ANIME_6B_512x512.onnx --onnx-batch 1 --master masters5k/<slug>_5k.webp --game game/<slug>_1024x1526.webp --report masters5k/<slug>_report.json`
