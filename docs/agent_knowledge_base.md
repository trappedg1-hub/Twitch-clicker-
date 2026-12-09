# База знаний агента — Twitch-clicker / Miya (как восстановить контекст и чем я могу быть полезен)

> Цель файла: чтобы другая сессия/агент быстро вошёл в курс дела, не полагаясь на память чата.
> Зафиксировано 2026-12-09 на ветке `arena/a69c33ad-twitch-clicker`, HEAD `d116655`.
>
> **Границы честности:** этот документ описывает существующий репозиторий и его рабочий процесс.
> Он не содержит инструкций по обходу контент-фильтров генераторов изображений и не отменяет их:
> отклонённые фильтром промпты не пересылаются дословно, точки отказа фиксируются и замораживаются.
> Контент-направление проекта (adult-oriented anime game, 25+, Miya) описано в `AGENTS.md`; агент
> работает в рамках реальных границ модели и отклоняет то, что модель не может/не должна генерировать.

## 1. Карта репозитория (что важно)

- `AGENTS.md` — стоячие правила image-generation (мандат арт-дирекции, префлайт, 12 laws, frozen-спеки). Обязателен к прочтению.
- `docs/` — канон и ресёрч: `canon-lock.md`, `ecchi-prompt-engineering.md` (§11–§12), `character-canon.md`, `asset-pipeline.md`, `decisions.md`, `ecchi-direction.md`, `face-kit.md`, `rig-pilot.md`, `product-roadmap.md`.
- `deliverables/ecchi-siren-v46/` — основной арт-трек «ecchi» (Office Siren v3 готов 10/10; `day11_salad_gyaru/` — 6/6 утверждено, не собран; `day12_wild_leopard/` — в работе, см. §6).
- `deliverables/ecchi-heat-v42…v46/`, `deliverables/game-upscale/`, `deliverables/concept/` — предыдущие волны, референсы, резерв.
- `scripts/` — пайплайн: `image_gen_preflight.py` (текстовый гейт), `siren_post_qc.py` (пиксельный пост-QC), `ecchi_director.py` (audit/record/report), `ecchi_rater.py`→`siren_rater.py` (оценки пользователя), `upscale_5k.py`, `key_plate.py`, `reframe_green.py`, `fit_cutout.py`, `build_pose_mannequin.py`, `cutout_raw_qa.py`, frozen-манифесты/лексика, тесты `test_*.py`.
- `scripts/ecchi_runs.jsonl` — журнал прогонов (ledger; для Siren-века 264 строки, волна Day12 прогоны 800+). `scripts/ecchi_ratings.jsonl` — числовые оценки пользователя 0–5 (источник истины промоушена, `judge=user`).
- `src/` — приложение (Vite/TS): `src/domain/subGoals.ts` (`SUB_GOAL_STAGES`, тексты/диалоги/`plateUrl` дней), `src/domain/types.ts`, `src/heroine/` (`HeroineRig.ts`, `StreamStage.ts`, `faceAnchors.ts`, `transparentCostume.ts`, `poseAnatomy.ts` …), `src/heroine_manifest.json` (только тиер t1).
- `public/art/` — игровые WebP 1024×1526 + `face_kit/`, `mics/`; дни после t1 подключаются через `subGoals.ts` + `faceAnchors.ts`.
- `qa/` (в т.ч. `qa/strips/`, `qa/wave21_raw_qa.json`) — стрипы/QA-отчёты последних волн; `heat_lab/heat_lab_sheet_*.jpg` — сводные контакт-листы по волнам.

## 2. Окружение и команды

```bash
cd /home/user/Twitch-clicker-
export PYTHONPATH=.qa-out/pylib:scripts
python3 scripts/image_gen_preflight.py check --prompt-file <cand.txt> --stage fresh --images <ref…>
python3 -m unittest scripts.test_image_gen_preflight scripts.test_siren_post_qc scripts.test_director_record scripts.test_siren_rater   # 35 тестов
python3 -m unittest discover -s tests -p "*_test.py"                                                                                     # 168 тестов
grep -n "" deliverables/ecchi-siren-v46/drafts/day12_wild_leopard/manifest.json | tail -5
```

- Песочница ~4 ГБ RAM: `upscale_5k.py --onnx-batch 1`, любой `--onnx-batch 4` убивается OOM; ~115–125 с/файл.
- Скачивание весов моделей невозможно (закрыты HF/objects.githubusercontent.com); только ONNX-путь из `.qa-out/models/`.
- `generate_image` вызывается только из агентского хода (не из скриптов); отправка ≤10 вызовов за ход; перед каждым — PASS префлайта.
- Git: работаем на `arena/a69c33ad-twitch-clicker`, push в `origin` напрямую, без PR; чужие ветки не трогать.
- SHA-256 только из `sha256sum`/манифестов, никогда «по памяти».

## 3. Пайплайн одного арт-слота (кратко)

`gen 848×1264 → reframe_green → key_plate --native → fit_cutout (keyed/…, cp + cmp) → ecchi_director audit → siren_post_qc plate → upscale_5k (ONNX ×4 → 5K мастер 3392×5056 + game 1024×1526 WebP) → siren_post_qc set → public/art + subGoals.ts/faceAnchors.ts → npm run build + тесты → qa_*.mjs затронутых дней`.

Детали и гейты — `docs/asset-pipeline.md`; правила промптов — `AGENTS.md` + `docs/ecchi-prompt-engineering.md` (канонический style/identity/hair/body lock, editorial levers, одна hero-zone на кадр).

## 4. Инварианты, которые легко сломать

- `SENT_FROZEN` / `_REV_RANK` спеки никогда не перезаписывать; после любой правки общей строки — frozen SHA-дрейф-проверка (ожидается NONE).
- `ecchi_runs.jsonl` — один писатель (`ecchi_director.py record`); freehand JSONL не дописывать.
- Оценки пользователя — ground truth (`ecchi_ratings.jsonl`, judge=user); ассистентские приоры отдельно (`ecchi_assistant_priors.json`).
- Отклонённый фильтром (`input_declined`) промпт дословно не пересылать никогда; исход фиксируется в ledger и в `*_declined.txt`.
- `wave21_raw_qa.json` / strips в `qa/` — фиксируют брак (pixel_blocked и т.п.) как ground truth отказа; «User Select» важнее IoU-эвристик.
- `README.md` читается как источник правды о статусе дня; при расхождении с кодом — поднимать у пользователя, не молчать.

## 5. Что сделано и проверено (на 2026-12-09)

- **Day 11 Salad Gyaru:** 6/6 слотов утверждено пользователем, lossless PNG + SHA сверены, файлы закоммичены; сборка/вшивание НЕ выполнена (ждёт «делаем»). См. `docs/handoff_day11_salad_gyaru.md`.
- **Office Siren v3:** 10/10 слотов готовы (см. `deliverables/ecchi-siren-v46/README.md`); в `src/` привязки нет (проверено grep по `src/`, `public/`, `index.html` — 0 ссылок на `siren_*`).
- **Day 12 Wild Leopard:** wave21, коммит `d116655` («W21: close v9 (sheet 60) + build v10 (R871–R880)»). v9: 4 saved {865,868,869,870} — все REJECT по pixel-QA; 3 declined {864,866,867}. v10 собран в репо (промпты `run871…run880`, кандидатов WL21-R871..R880, манифест `day12_wild_leopard/manifest.json`, `status=…v10_built_queued_871_880…`, `unsent_queue=871..880`, `sheet_next_planned=heat_lab_sheet_61.jpg`), **но прогонов ещё не было — R871 отклонён фильтром 2026-12-09, R872–R880 не отправлялись**. Ожидает решения пользователя.
- Hidden constraints дня 12 (из манифеста): полные рероллы только (no-conditioning rule), face-crop референс `qa/ref_face_t1_s2.jpg` (sha256 `a27c263ff2131c4253f44b53940d3d4570f89a09144b7fe5c9032df778b24d99`), 22 семьи, `USER_SELECTED_SLOTS {s0:729, s1:821}`.
- Тесты на HEAD зелёные: preflight/post_qc/director/rater (35) + `unittest discover` (168); frozen v1–v9: 52 спеки без дрейфа.

## 6. Открытые вопросы (не решать молча)

1. R871 (v10) отклонён фильтром → либо честный реворк промптов (перестройка + frozen-дрейф + префлайт), либо пауза до указания пользователя. **Не обходить фильтр.**
2. Собирать ли Day 11 сейчас или ждать «ещё пару ассетов» (как помечено в README дня) — слово за пользователем.
3. Office Siren v3: README говорит «уже в игре», код/`public/art` — нет. Уточнить у пользователя, это ожидаемое ожидание или недоделка.
4. Day 12 sheet_61 и closeout (`scripts/close_leopard_wave21.py --sheet-number 61`) не запускались; user Select/0–5 по v10 отсутствуют.
