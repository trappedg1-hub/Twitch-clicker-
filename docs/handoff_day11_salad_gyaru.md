# Handoff: День 11 «Salad Gyaru» — что где лежит и как вшить в игру

> Адресовано следующему агенту/сессии. Состояние на 2026-12-09, ветка `arena/a69c33ad-twitch-clicker`, HEAD `d116655`.
> **Статус дня: арты 6/6 утверждены пользователем, но сборка/вшивание НЕ выполнено.** `public/art`, `src/`, `keyed/`, `game/`, `masters5k/` не тронуты. Не начинать сборку, пока пользователь не даст добро — по README дня: *«Сохраняй его потом соберём когда сделаем ещё пару ассетов для других дней»*.

## 1. Где лежат утверждённые арты (lossless PNG, 848×1264, #00FF00)

Каталог: `deliverables/ecchi-siren-v46/drafts/day11_salad_gyaru/`

| Слот | Прогон | Файл | SHA-256 | subj. |
|---|---:|---|---|---:|
| s0 | R481 | `salad_gyaru_day11_s0_run481.png` | `cf94ce8c112ea7450761f3026e82c1080a299f4b2008b5b3d4aeed8f8e382a98` | 0.572 |
| s1 | R488 | `salad_gyaru_day11_s1_run488.png` | `575e369f6e0b25d9b7d0fe9155cc46ccff9f5bd4445c83449628fc04971e21f6` | 0.515 |
| s2 | R484 | `salad_gyaru_day11_s2_run484.png` | `a17c1681644299df4d60f1b72d127d6fe1b324624e2ec381f1009417b43b3444` | 0.499 |
| s3 | R503 | `salad_gyaru_day11_s3_run503.png` | `3ac1e115397eca912661bc2dc1fef31c4c01cffb8bf868ffe2779bd86633292e` | 0.521 |
| s4 | R542 | `salad_gyaru_day11_s4_run542.png` | `954b8bd50ca1868962e6b6a402ed51ef928c2f455110ba86cef26ddae6278e8c` | 0.577 |
| s5 | R533 | `salad_gyaru_day11_s5_run533.png` | `83ee9057a935e39a99b0fc2e35f9b5e5ebc51a581c1fda5ee718ed2f385708ac` | 0.569 |

Проверено побайтово (`sha256sum` == `manifest.json → lossless_verified`) на 2026-12-09.

- Сводный лист: `approved_s0_s1_s2_s3_s4_s5.jpg` (6/6 в одном файле).
- Машиночитаемый манифест: `manifest.json` → `set_completion.complete == true`, слот-карта `{s0:481, s1:488, s2:484, s3:503, s4:542, s5:533}`, прогрессия + гейт порядка в `progression_and_integration_gate`.
- `README.md` дня — таблица слотов с заметками 15r + чеклист будущей сборки (см. §2).
- Все файлы закоммичены и запушены в `arena/a69c33ad-twitch-clicker`; рабочее дерево чистое.

## 2. Порядок вшивания (когда пользователь скажет «делаем»)

Жёсткая пометка пользователя: день идёт **строго ПОСЛЕ Office Siren** (`ecchi-siren-v46` v3). Архитектуру приложения, 10-концептный workflow, compare UI и `selectDisplayedSubStage` НЕ менять. Коммит/push напрямую в рабочую ветку, без PR.

1. **Кейинг #00FF00** каждого слота с сохранением тонкой салатовой сетки и цепочек:
   `python3 scripts/reframe_green.py <raw.png> <out.png> --target-top-pct 15.0 --allow-bottom-trim --trim-hardware`
   `python3 scripts/key_plate.py <out.png> <tmp_keyed.webp> --native`
   `python3 scripts/fit_cutout.py <tmp_keyed.webp> keyed/saladgyaru_<sN>_keyed.webp --top-pct 15.0 --side-pct 8.0 --bottom-pct 1.5`
   Учтите: у R533 центральная стойка доходит до нижнего края (боковые поля чистые, `green_border 0.975`); у R484 база с роликами — учесть при чистке/маске.
2. **Пост-QC + аудит позы:** `scripts/ecchi_director.py audit ... --framing pinup`, `scripts/siren_post_qc.py plate ... --view <front|rear> --against-set keyed/...` — и визуальный контроль костюма (салатовый V, канареечная сетка, золотые цепочки, без очков, без бомбера).
3. **5K ONNX + игровой WebP** (песочница: 4 ГБ RAM ⇒ `--onnx-batch 1`, ~115–125 с на файл, таймаут ≥ 200 с; сначала `cp` в `keyed/` + `cmp`, потом 5K, чтобы сбой не оставил несогласованную пару):
   `python3 scripts/upscale_5k.py keyed/saladgyaru_<sN>_keyed.webp --backend onnx --onnx-model .qa-out/models/RealESRGAN_ANIME_6B_512x512.onnx --onnx-batch 1 --alpha-blur 1.2 --master masters5k/saladgyaru_<sN>_5k.webp --game game/saladgyaru_<sN>_1024x1526.webp --report masters5k/saladgyaru_<sN>_report.json`
   (все пути — относительно `deliverables/ecchi-siren-v46/`).
4. **В `public/art/`**: скопировать игровые `1024×1526` RGBA WebP как `heroine_saladgyaru_s0..s5.webp` (или согласованный с пользователем namespace дня; по README дня — «в собственном namespace дня Salad Gyaru»).
5. **Привязка к стадиям в коде** (паттерн как у остальных дней):
   - `src/domain/subGoals.ts` — `SUB_GOAL_STAGES: SubGoalStageDef[]`, у каждого этапа `plateUrl` и опционально `day2PlateUrl`; добавить `day11PlateUrl` (или аналог) + описания/диалоги образа Salad Gyaru (прозрачный канареечный net-халтер на цепочках, непрозрачный `#C8FF00` V, салатовая ромб-сетка на тёплой персиковой коже; **без очков** и **без бомбера**; на s4–s5 шортики просто висят на одном пальце).
   - `src/heroine/faceAnchors.ts` — замерить бокс лица на каждом из 6 плейтов и добавить в `FACE_ANCHORS`; если плашка рисует собственное лицо (как Day 3/4), добавить её в покрытые плейты и подобрать эмоциональные патчи, иначе канонические патчи Дня 1 лягут мимо.
   - Типы в `src/domain/types.ts` (`SubGoalStageDef`) расширить под новое поле, если добавляется `day11PlateUrl`.
6. **Текстуры/стадии дня и предызагрузка** — по образцу существующих дней (t2…t6: `src/domain/subGoals.ts` + `public/art/` + `faceAnchors.ts`).
7. **Проверки:** `npm run build`, `python3 -m unittest scripts.test_image_gen_preflight scripts.test_siren_post_qc scripts.test_director_record scripts.test_siren_rater` и `python3 -m unittest discover -s tests -p "*_test.py"`, плюс `qa_*.mjs` для затронутых дней.
8. **Ledger:** `python3 scripts/ecchi_director.py record --slug <slug> --outcome saved --family salad_gyaru ...` — только после реального сохранения; ratings пользователя (`>=4` промоут) — ground truth, `scripts/ecchi_ratings.jsonl` с `judge=user`.

## 3. Важные предупреждения для исполнителя

- **Не выдумывать SHA/числа** — брать из `manifest.json` и пересчитывать `sha256sum`.
- R533 утверждён пользователем as-is (мелочь: сердечки в глазах средние — то же minor, что у R542); оценку 0–5 ему не выставлять, в `ecchi_ratings.jsonl` остаётся 127 уникальных числовых оценок.
- День **не собран**: попытка «найти и вшить» Shade Gyaru-плейты в `public/art` без этих шагов даст мыло/дырявую альфу; гейт `upscale_5k.py` (lap-var ratio ≥ 1.05) должен пройти до релиза.
- Office Siren v3 арты (`keyed/siren_*.webp`, `masters5k/siren_*_5k.webp`, `game/siren_*_1024x1526.webp`) в `src/` **не референсятся** на момент HEAD — README дня Office Siren утверждает, что день «уже в игре», но в коде привязки нет; если требуется, поднимать это у пользователя отдельно, не молча.
- SENT_FROZEN / манифесты: никогда не перезаписывать зафиксированные (`SENT_FROZEN`, `_REV_RANK`) тексты промптов; после любой правки общей строки — повторная проверка frozen SHA-дрейфа (54 спеки, ожидаемый "NONE drifted", R870 `1c3e1fd5…`).
