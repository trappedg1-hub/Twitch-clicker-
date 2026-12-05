# v4.5 «10 горячих генераций» — статус на cutoff `ledger=89` (director **4.5.2**)

Ledger: **89 runs, 56 saved (62.9%)**. Контакт-лист: [`sheet_v44.png`](sheet_v44.png).
Методика и разбор фильтра: [`docs/ecchi-prompt-engineering.md`](../../docs/ecchi-prompt-engineering.md) §8.6–§9.

## Сводная таблица десятки `heat_22..heat_31`

| # | Slug | Лучший прогон | Статус | Что дальше (v4.5.2, `ledger=89`) |
|---|---|---|---|---|
| 1 | `heat_22_sole_lens_hoodie_bikini` | 85 (`input_declined`) | Queued | Рендер: `[heroine_t1_s2.webp, layouts/heat_22_..._layout.png]` (графит от `heat_29`), `save=76.2%`, `load=3/6` |
| 2 | `heat_23_rear_kneel_bow_pull` | **84 saved** (`drafts/`) | Фильтр PASS, `side_edge_clipped=true` | Пересъёмка с тем же графитовым манекеном `t5` при ширине **80%** (пальцы на Т-подлокотниках не коснутся краёв) |
| 3 | `heat_24_bow_untied_underboob_flash` | 82, 86 (`input_declined`) | Queued | Графит от `heat_26`, `rest_hip`, одна апертура под бюстом, без `completely bare` / `covered_navel_dip`, `save=52.4%` |
| 4 | `heat_25_idol_stocking_peel` | 83, 87 (`input_declined`) | Queued | Графит от `heat_26`, только контраст спущенного к икре чулка, без кольца/врезания/перечислений, `save=74.8%` |
| 5 | `heat_26_race_queen_unzipped_aori` | **76 saved** | **KEEPER** (`pinup_usable=true`, `top=77`) | Только 5K Real-ESRGAN upscale |
| 6 | `heat_27_bunny_underbust_squeeze` | **79 saved** | **KEEPER** (`pinup_usable=true`, `top=22`) | Только 5K Real-ESRGAN upscale |
| 7 | `heat_28_dancer_curtain_parted` | 88 (`input_declined`) | Queued | Графит растяжки от run 89, цельные чашки лифа, единственная апертура — тазовая занавеска, `save=78.6%`, `load=3/6` |
| 8 | `heat_29_qipao_unfastened_sole` | **80 saved** | **KEEPER** (`pinup_usable=true`, `top=75`) | Только 5K Real-ESRGAN upscale |
| 9 | `heat_30_shirt_button_stirrup_sole` | — (не рендерился) | Queued (1st render) | Графит от `heat_29`, `stirrup_cutin` расширяет кадр до стоп (колено + стремя в кадре), `save=47.3%` |
| 10 | `heat_31_racer_zip_stretch_seat` | **89 saved** (`drafts/`) | Фильтр PASS, `top=0` | Пересъёмка с графитовым манекеном растяжки из run 89 (запястья под 14% зелёной полосой) |

## Следующая волна (7 вызовов `generate_image`, лимит 10 на ход)

Порядок по ожидаемой вероятности успеха и ценности пересъёмки:
1. `heat_31_racer_zip_stretch_seat` (86.0%) — довести горячий run 89 до `pinup_usable=true`.
2. `heat_28_dancer_curtain_parted` (78.6%) — новый overhead-манекен + одна апертура.
3. `heat_22_sole_lens_hoodie_bikini` (76.2%) — `heat_29`-манекен, без `shorts_hem_bite`/`midriff_waist_window`.
4. `heat_25_idol_stocking_peel` (74.8%) — графит + де-энумерированный `stocking_peel_calf` rev 2.
5. `heat_24_bow_untied_underboob_flash` (52.4%) — графит + `rest_hip` + off-shoulder halter span.
6. `heat_30_shirt_button_stirrup_sole` (47.3%) — первый рендер, стремена теперь в кадре.
7. `heat_23_rear_kneel_bow_pull` — пересъёмка рамки 80% ширины (рецепт run 84 уже прошёл фильтр).

Для каждого вызова:
- ссылки: `[public/art/heroine_t1_s2.webp, deliverables/ecchi-heat-v44/layouts/<slug>_layout.png]` (**никогда не 3 изображения** из `plan.references`);
- `offer_options: false`;
- при `input_declined`: скопировать `<slug>.prompt.txt` (+ при изменении brief — архивный `plan.json`/`specs.json`) в `prompts/archive_run<N>_v452_attempt<K>/`, затем `record --outcome input_declined` **строго последовательно** (один `record` за раз, ~90–240 с из-за LOO-CV);
- при успехе: `key_plate.py` → `ecchi_director.py audit --framing pinup` → при `pinup_usable=true` и нетронутых пальцах/ушах/запястьях копировать в `{raw,keyed,previews}/`, обновить `audits.json`, `record --outcome saved` → пересобрать `sheet_v44.png` через `scripts/make_heat_sheet.py`.

## 5K-мастера

`scripts/upscale_5k.py` требует настоящий Real-ESRGAN (`api` или `realesrgan-ncnn-vulkan` с `realesrgan-x4plus-anime`) и `numpy`; чистый Lanczos не пройдёт гейт детализации `MIN_DETAIL_KEEP >= 1.05` и не используется для сдачи. В текущей песочнице этих зависимостей нет — апскейл всех KEEPER-кадров запускается на машине с Real-ESRGAN:

```bash
python3 scripts/upscale_5k.py deliverables/ecchi-heat-v44/keyed/<slug>.png \
  --backend binary --binary ./realesrgan-ncnn-vulkan --model realesrgan-x4plus-anime \
  --master deliverables/ecchi-heat-v44/masters5k/<slug>_5k.png \
  --game deliverables/ecchi-heat-v44/game/<slug>_1024x1526.webp
```
