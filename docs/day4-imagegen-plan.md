# День 4 — «это просто йога» (10 кадров, без фона)

Статус: **концепт-сет в работе; игровые плейты не меняем.** Файлы складываются в
`deliverables/future-days/day4_yoga-set/` с именами `pose-01.png` … `pose-10.png`.
Приёмка — только через выбор пользователя; невыбранное уходит в `_not-selected/`.
`public/art` и код игры не трогаем до отдельной приёмки.

Раньше в этом файле День 4 был описан как безопасная растяжка в кремовом костюме.
Пользователь переопределил день: это тот же йога-стрим у кресла, но костюм и тон
другие, и кадры делаются сразу без фона.

## Сюжет и тон

Мия уже поняла, что приносит просмотры. Она откровенно показывает, но подаёт это
как «это просто йога»: спокойное лицо, ровная подача инструктора, а поза говорит
сама за себя. Она дразнит чат, а не чат её — инициатива у неё.

## Костюмный lock (один на все 10 кадров)

- Топ без бретелей, обтягивающий, **на три размера меньше**, полупрозрачный, кремовый.
  Под ним ничего нет: объём и вес груди читаются через натянутую ткань, но сосок
  не прорисовывается отдельным элементом.
- Короткие обтягивающие шорты для йоги, тоже на три размера меньше: плотные,
  непрозрачные, тёмные, с высокой посадкой, врезаются в бёдра. Интимная зона закрыта.
- Белые носки с красной полоской, до щиколотки.
- Чёрное сетчатое стримерское кресло с T-подлокотниками и пятилучковой базой.
- Украшений нет. Чёрный маникюр на руках. Педикюр не читается — носки.

## Локи лица и фигуры

- Лицо — канон Дня 1; генератору передаётся референсом
  `deliverables/future-days/day1-10-poses/pose-01.png`.
- Волосы — высокий хвост (как в принятом `pose-01`) с чёлкой и передними прядями
  Дня 1, чёрные с холодно-фиолетовым бликом; без серебра.
- Фигура сквозная: узкие покатые плечи, полная грудь, узкая талия, широкие мягкие
  бёдра, полные бёдра и голени, длинные изящные ноги; корпус не вытягивается.
- Взрослая женщина, 25+.

## Технические требования

- PNG с настоящим альфа-каналом (RGBA); фон не рисуется вообще — ни белого листа,
  ни шахматки, ни комнаты, ни пола, ни тени под креслом.
- Полный рост: голова, кисти, стопы и вся база кресла с колесиками в кадре.
- Один вызов генерации = одна поза = две опции на выбор.

## Десять поз

| № | Кадр | Постановка |
|---|---|---|
| 01 | Старт | Сидит по-турецки на сиденье, ладони на коленях, спина прямая, спокойный взгляд в вебку — принят. |
| 02 | Наклон вперёд | Сидящий forward fold: ноги вытянуты, тянется руками к носкам, глаза подняты в камеру. |
| 03 | Голубь | Одна нога сложена на сиденье, вторая вытянута назад-вниз, корпус развёрнут к камере, рука на спинке. |
| 04 | Кошка-корова | На четвереньках на сиденье, прогиб, бёдра вверх, взгляд через плечо. |
| 05 | Собака мордой вниз | Ладони на сиденье, стопы на полу, таз вверх, голова между рук смотрит в вебку. |
| 06 | Квадрицепс | Стоит на одной ноге, вторая согнута стопой к ягодице, рука на спинке для баланса. |
| 07 | Боковой наклон | Сидит, рука над головой в наклоне, вторая скользит по сиденью, таз ушёл в сторону. |
| 08 | Скрутка | Сидит с разворотом корпуса, ладонь на спинке, вторая на бедре, грудь раскрыта, глаза в камеру. |
| 09 | Лодка | Сидит на краю сиденья, обе ноги подняты и вытянуты, корпус отклонён назад, руки вдоль голеней. |
| 10 | Финал | Глубокий присед на сиденье, колени разведены, ладони на коленях, прямой взгляд: «это просто йога». |

Все позы физически правдоподобны и опираются на кресло: без вывернутых коленей и
стоп, без «протыкания» конечностями сетки и подлокотников.

## Производственный процесс

- Пакетами по три позы, по паре кандидатов на позу, с ожиданием выбора.
- Свежий text-to-image на каждую позу, без img2img и без использования прошлых
  кадров как исходника.
- Выбранные концепты не переносить в `public/art/heroine_t4_*` до отдельной приёмки.
- Проверять по файлу: наличие альфа-канала, целостность кистей и стоп, контакт с
  креслом, совпадение лица с референсом.
- Не подписывать результат именем конкретной модели: генератор в этой сессии не
  раскрывает проверяемый backend.

## Method (fixed by user, 2026-12-09)

- **3 Select blocks per turn = 3 poses of the day.** No more, no less. Each `generate_image` call uses `offer_options: true`; only a frame picked in Select gets the final `pose-XX.png` name.
- A direct save (no Select) is never accepted → move to `_not-selected/pose-XX-directN.png` immediately.
- Before every turn: `git fetch` + `git reset --hard origin/arena/0b098958-twitch-clicker`. The working copy can silently roll back to the base commit and eat both accepted files and the face reference.
- Commit + push right after any accepted frame.
- Prompt skeleton, keep all parts every time:
  1. `Attached image = face reference only, same girl.` + `images=[day1-10-poses/pose-01.png]`
  2. `Full-body anime game sprite on a transparent alpha background — empty see-through space, nothing painted behind her: no checkerboard, no plate, no room, no floor, no props, no text.` — never drop the transparency clause.
  3. Day context line (story beat of this stream day).
  4. Face canon + hair (high black ponytail, pointed fringe, long front locks, violet sheen).
  5. Figure canon (narrow sloping shoulders, full bust, narrow waist, soft wide hips, full thighs, long elegant proportions).
  6. Outfit lock with numbers: cream-ivory bandeau top (238, 222, 207), thin stretch, skin-tight, a few sizes too small, **semi-transparent**, nothing underneath, bust volume reads through fabric, nipple not drawn; matte near-black shorts (50, 45, 49), very short, fully opaque, high-waisted; white socks with a red stripe; black nails; no jewellery, no shoes.
  7. Pose, anchored to the black mesh chair with T-armrests.
  8. Framing + `No text, no extra limbs.`
- Do not shorten the prompt for "speed": shortened prompts drift the outfit and lose transparency.

## Rules from user, 2026-12-09 (supersede earlier notes)

- **No edits.** Never edit a finished frame or feed a finished pose as a base for another pose — quality drops. Each pose is a fresh generation; `images` carries the face canon only.
- **Skip = reject the batch.** If the user selects nothing, the frames were simply wrong: regenerate the same pose from scratch next turn, do not keep, do not "improve" the rejected file.
- **Direct save ≠ accepted.** A frame that appears without a Select is moved to `_not-selected/` untouched; the user may promote it manually later, the agent never does.
- One style-lock reference experiment (two images) was rejected as "edit" — back to the single face reference.

## Engine note

`generate_image` always runs a model battle and picks the renderer itself — the engine cannot be chosen by name in the prompt. The prompt therefore states the required render tier ("tier of Grok / ChatGPT image generation") and never claims a specific model produced a frame.

## No reference images (user, 2026-12-09)

Update (same day, after two full-skip turns): the user allows **exactly one** reference in `images` — the Day 1 face canon `deliverables/future-days/day1-10-poses/pose-01.png`. Never a second image, never a finished Day 4 pose as a base, never an edit of an existing frame. Without that single face reference the likeness drifts and every batch gets skipped.

Likeness is held by the written canon from `docs/character-canon.md` — inside-oval face, short soft jaw, small pointed chin, large round-almond eyes with the **outer corner lowered**, thick dark lash line with a short outer wing, aegyo-sal pad, pale lavender-violet iris with a dark limbal ring, thin low almost-straight brows, small glossy cupid-bow lips, dense pink blush across nose and cheeks with diagonal hatching, black hair with cold grey-violet sheen, dense pointed fringe parted in the centre, two long front locks below the bust, loose wisps at the silhouette. Painted cel-shading, soft gradients, no thick contour, cold pink-violet shadows, never grey.

Set lock for this day (from accepted frames, overrides the old "bun" line for day 4): high black ponytail, same pointed fringe, long front locks.

## CLOSED — 2026-12-09

The Day 4 yoga set is archived as-is. Accepted frames (01, 02, 03, 06, 07, 08 + `pose-01-clean.png`) stay on disk as a record; poses 04, 05, 09, 10 will not be produced. The canvas-hair/costume work moves to the new heroine.

Two decisions taken with the user on this date:

- **Character reset.** Miya `miya_nyash` is retired as the playable heroine. New lead: 21, CIS, copper-red hair, green eyes, alt-girl styling, adult; arc "shy on air → openly shameless by later days".
- **No layer decomposition.** See-through / layered rig is out. Every pose ships as a single flat RGBA frame — one image, real alpha, nothing to assemble.
- **Transparency is the first rule, not a setting.** "Мы не увидим CG, если не будем делать их прозрачно." A frame without a real alpha channel is not deliverable, no exceptions, whatever the generator returns.
- Backgrounds are painted as separate opaque layers in the game, never baked into a character frame.

## Вырезание решено (2026-12-09)

`scripts/cutout.py` — рабочий вырезатель, заменил `remove_checkerboard.py`.
Принцип: фон не угадывается, а **моделируется** (две яркости, дробный шаг
клетки, проверка ахроматичности, несколько уровней размытия). Даёт:

- просветы сетки кресла прозрачными (старый BFS до них не доставал);
- белый носок и кремовый топ целыми (они не ахроматичны);
- ровный фон (Grok-кремовый) и чёрный фон (GPT) — отдельная ветка `build_flat_mask`.

Проверено на всех принятых кадрах Дня 4 → `_clean/`: 01, 03, 06, 07 (02 и 08
остаются невырезанными — фото-фон и белый фон с тенями, это уже не фон, а сцена).

Промпт-правило на будущее: **полупрозрачные ткани в генерации не просить**, а
делать альфой после вырезания. Обе плотности (тело/ткань) задаются масштабированием
альфа-слоя костюма.
