# Office Siren Wave — `ecchi-siren-v46` (director v4.6.2)

10 вертикальных 2:3 вырезных pinup-плашек Мии в одном костюме **Office Siren** (открытая белая поплиновая рубашка на локтях, чёрное атласное бюстье на косточках, ослабленный галстук, микро-карандаш юбка поверх встроенных чёрных шорт, подтяжки с металлическими клипсами, 20-den бронзово-чёрные чулки со стременем), с ростом градуса и просвечиваемостью ткани в RGB (контровой ivory-peach свет поплина + бронзовый денье-градиент нейлона на натянутом бедре/колене → глубокий чёрный).

## Статус: 7 / 10 киперов приняты (все `pinup_usable=true`, `green=0.0`, `side_clip=False`, `top ≥ 13%`)

| Плашка | Прогон | Стадия протокола | Ключевой жар / фетиш | Фрейминг (848×1264) | 5K ONNX 3392×5056 |
|---|---:|---|---|---|---|
| `siren_01_open_knee_bralette_recline` | 125 | C: legs+camera edit из r108 | Стопы на крае подушки, колени в стороны, руки на подлокотниках | top 18.5%, sides 8.0% | v1 готов; halo-free пересчёт в staging |
| `siren_02_stirrup_soles_lens` | 126 | C: ankle/foot edit из r108 | Обе стременные подошвы и пальцы крупно в объективе, бронзовый градиент бёдер | top 16.1%, sides 8.0% | v1 готов; halo-free пересчёт в staging |
| `siren_03_aori_straddle_lean_back` | 114 | B: transfer из r111 + манекен | Низкий ракурс aori, опора на прямые руки позади бёдер | top 13.2%, sides 10.9% | v1 готов; halo-free пересчёт в staging |
| `siren_04_overhead_wrist_cross_underarm` | 111 | A: `hosted_compact` T2I | Скрещённые запястья над макушкой, все 10 пальцев, открытые подмышки | top 15.1%, sides 10.9% | v1 готов; halo-free пересчёт в staging |
| `siren_05_rear_kneel_lookback_back` | 124 | C: нейтральный rear 3/4 redraw из r108 | Открытая спина/лопатки, застёжка бюстье, разрез юбки с клипсами, стременные подошвы сзади, взгляд через плечо | top 20.9%, sides 8.0% | v1 готов; halo-free пересчёт в staging |
| `siren_08_kneel_forward_collarbone_tie` | 122 | B (115) → C (122) | Упор ладонями в подушку на коленях, свисающий галстук, **полумесяц под грудью**, поднятый подол, кольца+клипсы | top 18.2%, sides 10.9% | v1 готов; halo-free пересчёт в staging |
| `siren_10_finale_open_knee_max_heat` | 120 | C: costume+arch edit из r111 | Скрещённые запястья + **полумесяц под грудью** + глубокий прогиб + влажный блеск живота/ключиц | top 15.1%, sides 10.9% | v1 готов; halo-free пересчёт в staging |

## Очередь следующего хода (лимит 10 генераций/ход исчерпан на прогоне 126)

Точные тексты промптов и входные референсы сохранены в `prompts/transfers/manifest.json`:
- **run 127 — `siren_06_butterfly_fukan_tie_cleavage`:** одиночная правка ног/корпуса из r114 (сиденье «бабочка» + наклон вперёд, ладони на коленях).
- **run 128 — `siren_09_forearm_backrest_rear_scurve`:** одиночная правка рук/наклона из r124 (предплечья на верхней дуге спинки, подошвы чуть вверх).
- **run 129 — `siren_07_unclipped_suspender_stocking_peel`:** одиночная правка левых клипс/верха чулка из `siren_02` raw (две расстёгнутые подтяжки + скрученный валик 20-den ниже голой полосы бедра).
- **run 130+ — точечные апгрейды:** сердечные зрачки (только глаза) на `siren_10` / `siren_08` / `siren_05`; шире колени на `siren_01` и `siren_03`.

## Воспроизводимость пайплайна

1. `python3 scripts/reframe_green.py <raw.png> <out.png> --target-top-pct 15.0 --allow-bottom-trim --trim-hardware`
2. `python3 scripts/key_plate.py <out.png> <tmp_keyed.webp> --native`
3. `python3 scripts/fit_cutout.py <tmp_keyed.webp> keyed/<slug>.webp --top-pct 15.0 --side-pct 8.0 --bottom-pct 1.5`
4. `python3 scripts/ecchi_director.py audit keyed/<slug>.webp --framing pinup --json-out <audit.json>`
5. `python3 scripts/upscale_5k.py keyed/<slug>.webp --backend onnx --onnx-model .qa-out/models/RealESRGAN_ANIME_6B_512x512.onnx --onnx-batch 1 --master masters5k/<slug>_5k.webp --game game/<slug>_1024x1526.webp --report masters5k/<slug>_report.json`
