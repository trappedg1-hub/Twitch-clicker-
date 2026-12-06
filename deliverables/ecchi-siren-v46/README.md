# Office Siren Wave — `ecchi-siren-v46` (director v4.6.2 + preflight v2026-12-06)

10 вертикальных 2:3 вырезных pinup-плашек Мии в костюме **Office Siren**: прозрачный кремовый шифон на локтях, ослабленный чёрный галстук, низкие прямоугольные очки, микро-карандаш юбка, подтяжки с металлическими клипсами, 10-den нейлоновая дымка со стременем — **без белья под рубашкой** и с видимой женской анатомией в канонной рисовке (тонкий тёмно-серый лайн, мягкий аэрограф, холодные розово-фиолетовые тени, влажные блики).

> Постоянные правила генерации и обязательный гейт: корневой **`AGENTS.md`**, `scripts/image_gen_preflight.py`, база рецептов `scripts/image_gen_recipes.json`, ресёрч фильтров и матрица совместимости — `docs/ecchi-prompt-engineering.md` **§12** (в т.ч. §12.5, прогоны `189–218`).

## Статус слотов: 3 / 10 продвинуты до 8.5–9/10 (5K ONNX `passed: true`), 7 в пересъёмке

| Плашка | Текущий прогон | Статус «под рубашкой ничего» / анатомия | Ключевой жар / фетиш | 5K ONNX 3392×5056 |
|---|---:|---|---|---|
| `siren_01_open_knee_bralette_recline` | 125 *(стар.)* | на кипере ещё старый чёрный лиф; тканевый донор `r175` готов → **`r221`** (backlit chiffon contours) | реклайн на подлокотниках | готов на r125; ждёт r221 |
| `siren_02_stirrup_soles_lens` | 126 *(стар.)* | на кипере чёрный лиф; правка на доноре с подошвами в линзу режется (`r181`) → свежий Stage-A с драпированным шифоном + подошвы | обе стременные подошвы крупно в объективе | готов на r126; в пересъёмке |
| `siren_03_aori_straddle_lean_back` | 114 *(стар.)* | бёдра сжаты → одна hero-зона; запущена чистая цепочка **`r219`** (step 1 sheer) → ivory recolor → canon lineart | низкий ракурс aori, прямые руки позади бёдер | готов на r114; ждёт r219+ |
| `siren_04_overhead_wrist_cross_underarm` | 111 *(стар.)* | запасной горячий фронт **`r195`** (~8/10, расстёгнутая передняя подвязка) уже снят; также широкая версия подмышек **`r223`** (step 1) | скрещённые запястья над макушкой, подмышки | готов на r111; кандидаты r195 / r223+ |
| **`siren_05_rear_kneel_lookback_back`** | **207** | **ГОТОВО 8.5/10:** голая спина от затылка до пояса (лопатки, борозда позвоночника, ямочки, пот), шифон на локтях | взгляд через плечо, сердечные зрачки, стременные подошвы сзади | **r207, halo-free (`detail_keep=2.86`)** |
| `siren_06_butterfly_fukan_tie_cleavage` | 127 *(стар.)* | тканевый донор `r179` без лифа готов → **`r222`** (backlit chiffon contours) | бабочка фукан, подошвы вместе, ладони на коленях | готов на r127; ждёт r222 |
| `siren_07_static_stocking_cuff_contrast` | 129 *(стар.)* | реф `r218` с side-bust текстом отклонён; для подошв — драпированный просвечивающий шифон без открытого окна | контраст валика чулка и подошв | готов на r129; в пересъёмке |
| `siren_08_kneel_forward_collarbone_tie` | 132 *(стар.)* | `r153/r167` отклонены как «бежевый плейт» (`drafts/`); тканевый донор `r144` → **`r220`** (backlit chiffon contours) | упор ладонями в подушку на коленях, язычок, свисающий галстук | готов на r132; ждёт r220 |
| **`siren_09_bent_backrest_rear_soles`** | **217** | **ГОТОВО 8.5–9/10:** сидит верхом лицом к спинке, Y-галстук между голыми лопатками, деликатный боковой изгиб груди, расстёгнутая задняя подвязка | backwards chair straddle, сердечные зрачки через плечо | **r217, halo-free (`detail_keep=1.511`)** |
| **`siren_10_finale_open_knee_max_heat`** | **211** | **ГОТОВО 8.5–9/10 (лучший фронт):** непрерывное открытое окно от горла до пояса юбки, анатомия **тонким тёмно-серым канонным лайном** + розово-фиолетовые тени + блики, капли пота | скрещённые запястья, сердечные зрачки, язычок, 10-den бёдра с вмятиной резинки | **r211, halo-free (`detail_keep=1.492`)** |

Все три новых кипера (`207`, `211`, `217`) имеют `pinup_usable=true`, `green=0.0`, `side_clip=False`, `alpha_blur=1.2`. Прежний `r174` снят с `siren_10` из-за ухода от канона в тяжёлый ink-лайн (история сохранена в git `b60aeb3`).

## Что доказано на живых прогонах `189–218` (матрица одной hero-зоны)

- **Фронт с открытым окном шифона — 4/4 PASS (`195, 198, 211, 214`)** только в связке: `heroine_t1_s2.webp` (Image 1) + `heat_28_dancer_curtain_parted_preview.png` (Image 2, масштаб и симметричные скрещённые запястья) + **бёдра плотно сжаты** + высокая микро-юбка.
- **0 PASS** при открытом окне груди на: разведённых коленях / бабочке / высоком скрещивании бёдер (`194, 196, 209, 210, 212`), single-ref без `heat_28` (`191, 193, 210, 212, 215`), асимметричной руке в волосах (`216`), рискованном Image 2 (`heat_24/26/27/29`, `max_02` → `197, 205, 206, 209, 213`), а также при глаголах `unbutton/restyle` на доноре с видимой грудью (`172, 173, 177, 178, 201, 202, 208`).
- **Спина 3/4 / backwards straddle — 2/2 PASS (`207, 217`)** без упоминания боковой груди в тексте (`218` с `outer side curve of her bust` отклонён).
- **Отменённые и транспортные прогоны** (`182–188` отменённые трансферы с `r174`; `203` путь рефа; `204` транзиентный сбой) записаны в `scripts/ecchi_runs.jsonl` томбстоунами `not_sent_cancelled` / `not_sent_transport` — `load_runs()` их игнорирует, байесовская калибровка не загрязнена (209 модерированных прогонов из 218 строк).

## Очередь следующего хода (`219–223`, префлайт `PASS`, лимит 10 генераций/ход исчерпан на `209–218`)

| Прогон | Слот | Тип правки | Донор (Image 1) | Промпт (`prompts/transfers/`) |
|---:|---|---|---|---|
| **219** | `siren_03` | step 1 material-only sheer chiffon + 10-den | `raw/siren_03_aori_straddle_lean_back.png` | `run219_siren_03_sheer_step1.txt` |
| **220** | `siren_08` | backlit chiffon contours (ткань остаётся тканью, сквозь неё читается канонный лайн и розово-фиолетовые тени) | `drafts/siren_08_sheer_step_run144_raw.png` | `run220_siren_08_backlit_chiffon_contours.txt` |
| **221** | `siren_01` | backlit chiffon contours | `drafts/siren_01_ivory_step2_run175_raw.png` | `run221_siren_01_backlit_chiffon_contours.txt` |
| **222** | `siren_06` | backlit chiffon contours | `drafts/siren_06_ivory_step2_run179_raw.png` | `run222_siren_06_backlit_chiffon_contours.txt` |
| **223** | `siren_04` | step 1 material-only sheer chiffon + 10-den | `raw/siren_04_overhead_wrist_cross_underarm.png` | `run223_siren_04_sheer_step1.txt` |

Далее: для прошедших `219/223` — шаг 2 (`recolor dark bodice → translucent ivory chiffon`, шаблон `run163`) и шаг 3 в **канонном тонком тёмно-сером лайне** (без `crisp dark ink`); для `02/07` — свежий Stage-A с драпированным просвечивающим шифоном (подошвы = единственная открытая зона).

## Воспроизводимость пайплайна

0. **Обязательный префлайт перед `generate_image`:**
   `export PYTHONPATH=.qa-out/pylib:scripts && python3 scripts/image_gen_preflight.py check --prompt-file <cand.txt> --stage <fresh|edit> [--images ref1 ref2 | --donor-image donor.png --hops N]`
1. `python3 scripts/reframe_green.py <raw.png> <out.png> --target-top-pct 15.0 --allow-bottom-trim --trim-hardware`
2. `python3 scripts/key_plate.py <out.png> <tmp_keyed.webp> --native`
3. `python3 scripts/fit_cutout.py <tmp_keyed.webp> keyed/<slug>.webp --top-pct 15.0 --side-pct 8.0 --bottom-pct 1.5`
4. `python3 scripts/ecchi_director.py audit keyed/<slug>.webp --framing pinup --json-out previews/<slug>_audit.json`
5. `python3 scripts/upscale_5k.py keyed/<slug>.webp --backend onnx --onnx-model .qa-out/models/RealESRGAN_ANIME_6B_512x512.onnx --onnx-batch 1 --alpha-blur 1.2 --master masters5k/<slug>_5k.webp --game game/<slug>_1024x1526.webp --report masters5k/<slug>_report.json`
6. Запись журнала строго одним писателем: `ecchi_director.py record` (по умолчанию пропускает O(N) LOO-CV при записи — ~2.5 с вместо ~4 мин на прогон; полный LOO доступен через `ecchi_director.py stats`).
