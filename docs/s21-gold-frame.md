# s21 — золотой кадр: `os20_a_kneel_booty_framed`

Дата: 2026-11-26. Ветка `arena/e7a5eaad-twitch-clicker`.
Пользователь утвердил кадр как **s3** и назвал его прорывом и эталоном горячего. Это разбор: что именно
сработало, чем заплатили и как повторять.

| | |
|---|---|
| кадр | `deliverables/day9/lab/os20_a_kneel_booty_framed.png` (848×1264) |
| промпт | `deliverables/day9/prompts/os20_a.txt` (3985 симв.) |
| наряд / поза / тело | `office_siren_off2` / `kneel_over_seat_rock` / **`booty`** |
| heat текста | **82** (`hentai`) |
| рама / qc | **0.000 clean** / OK (green 1.00, base span 0.6, detail 13.1) |
| генератор | **не записан** — см. «Чем сделан» |

## 1. Чем сделан

Инструмент генерации не пишет модель в файл: PNG приходит без EXIF и без текстовых чанков (проверено
питоном), а пара `select` — это баттл нескольких движков, и сохраняется только выбранный кадр. Поэтому
**имя модели для этого кадра восстановить нельзя**. Единственная модель, известная по имени, — та, что
пользователь назвал сам: `ideogram-4.5` сделала s2 (`os4_a`). Никаких догадок в отчёт не вписываю.

## 2. Шесть строк, которые сделали кадр

Каждая проверена на картинке: строка либо даёт геометрию, либо нет.

| строка | что даёт | откуда взялась |
|---|---|---|
| `BODY:` **`booty`** — «the pelvis tipped forward, the seat full and heavy behind her with a fold under each buttock, the thighs widest under the pelvis; the lower back arched» | тело канона бути: масса, складка, ширина под тазом | день 7, канон тела; `booty_tight` (287) даёт только силуэт, `booty` (437) даёт вес |
| `POSE:` **`kneel_over_seat_rock`** — колени на сиденье, бёдра отведены назад на пятки, спинка между бёдрами | геометрия «подана назад», а не «сидит» | словарь «стул как объект», §13 |
| `the seat turned three-quarter to the lens so the two masses read apart` | фан-сервис **разворотом корпуса**, не новой позой: поза не рассыпается | вывод этого раунда |
| `LAYOUT:` **`the camera pulled back so the whole chair sits inside the frame with green above and below … a hand's width of green under the base`** | чистая рама при крупном корпусе | `os19_a` резал базу на 0.165 ровно из-за отсутствия этой строки |
| `ECCHI:` **`the wet silk clinging to her forearm, see-through where it is wet`** + `a damp patch darkening the seat cushion under her hips` | мокрая нота **в ECCHI**, а не в OUTFIT | в OUTFIT мокрая распахнутая блузка = 3 отказа подряд |
| `ANATOMY:`/`STYLE:` **`no doll joints, no porcelain skin, no glassy eyes, no doll face`** | анти-кукольный страж; в STYLE он не вытесняет устройства | требование «никаких кукольных черт» |

## 3. Чего в золотом промпте НЕТ — и это важно

- нет слова **`soaked`/`drenched`** и нет **«open down her front»** у блузки — это стена (3 отказа);
- нет **«soles to the lens»** как единственного ракурса стопы: ступня читается **в три четверти**, а
  подошва только «glancing» — иначе ступня становится длинной лопатой;
- нет **«head tipped back / throat to the lens»** — прогиб через спинку отказан 3 раза;
- нет **«off both arms, hanging from the collar»** — рендер читает это как обычную расстёгнутую блузку и
  теряет позу; работает только **«off her right side … hanging by the left sleeve»**;
- нет упоминания обуви вообще, только `Zero shoes, zero socks, zero boots, zero footwear.`

## 4. Как повторять

1. Тело — `--body booty`, если нужен вес и масса; `booty_tight`, если не влезает бюджет.
2. Поза — из «стула как объекта», но **не** прогиб через спинку и **не** страддл спиной с прижатыми к
   спинке бёдрами: оба отказаны.
3. Фан-сервис — **разворот корпуса** одной строкой в POSE (`turned three-quarter … the two masses read
   apart`), а не переписывание позы.
4. Камера — строка в LAYOUT **до** упоминания кресла, иначе крупный кадр режет колёса.
5. Мокрое — только ECCHI; в OUTFIT мокрое + распахнутое = отказ.
6. Стопы — три четверти, свод, пять пальцев, тонкие лодыжки; подошва к объективу только «боком».
7. Сначала текст доводится до `heat ≥ 60` (лучше 80) и `≤ 4000` симв., и только потом клик.

## 5. Голос кадра (что видно глазами)

Колени на сиденье, бёдра отведены назад и на пятки, задница подана — сиденье читается как две массы с
тенью между ними; торс довернут в три четверти к объективу, грудь открыта и мокрая, блузка сползла с
плеч и висит на локтях; юбка сползла на бёдра и висит по переду; сетка на одной ноге, вторая голая;
обе ступни босые, в кадре, в три четверти; язык между зубов, пот, тёмное мокрое пятно на сиденье,
зелёный ровный фон и **всё кресло целиком**.

## 6. Промпт целиком (эталон)

```
One polished full-body illustration, manga colour page quality. Reference 1 is the canon of body, face, hair, lineart and palette.

FORMAT: vertical portrait, exactly 848x1264.

STYLE: reference 1's rendering — thin lineart, airbrushed skin under a glossy sheen, its palette; no cel patches, no 3D gloss.

LAYOUT: she is on a black mesh office chair on flat chroma-key green, the camera pulled back so the whole chair sits inside the frame with green above and below — back, both armrests, seat, cylinder, five-star base, all five castors — a hand's width of green under the base and either side, nothing cut by the frame; nothing else on the floor.

BODY: below the ribs the genre's build — a small ribcage over a waist no wider than one thigh, hips wide past the ribs, the pelvis tipped forward, the seat full and heavy behind her with a fold under each buttock and the skin tight over the top of it, the thighs widest under the pelvis; the lower back arched. No balloon shapes, no doll joints.

FACE: the face of reference 1 — slim oval face, small pointed chin; heavy half-lidded eyes with a thick dark lash line and long lower lashes, pale violet irises; the blush band across both cheeks and the bridge of her nose; glossy parted lips; straight jet-black hair; black over-ear headphones; her mouth open on a long breath with a glimpse of her tongue just behind her teeth, her heavy lids looking up through her lashes into the lens, her cheeks flushed.


OUTFIT: the white silk blouse off her right side entirely and hanging by the left sleeve from her left forearm, her right shoulder and the top curve of her right breast bare, the silk twisted at the elbow; the black pencil skirt unzipped down the front and pushed low on her hips, its sides rucked up over her hip bones, the front panel fallen straight down between her thighs onto the seat — a pencil skirt, not shorts; thin-rimmed glasses; black fishnet on her left leg only, rolled to the shin, her right leg bare from hip to foot. Zero shoes, zero socks, zero boots, zero footwear.
POSE: she kneels over the seat with both knees on the cushion and her hips down and rocked back onto her heels, the backrest between her thighs, her chest low over the front edge of it; her lower back arched and the inside of both thighs turned to the key, the fold under each buttock drawn; her hands behind her on the cushion, the knuckles pale; both bare feet up behind her, each sole turned to the lens, the toes curled, the arches lifted; her cheek on the backrest, her eyes into the lens, her mouth open; the seat turned three-quarter to the lens so the two masses read apart; both feet and both hands inside the frame.

LOOK: one hard warm key from the lower left, a cool violet rim from behind tracing her shoulder, hip and calf; the skin saturated and flushed; sweat catching the key as hard speculars on her collarbones, chest and thigh.

ECCHI: the flush come down off her face onto her chest, mottled along her collarbones; the band of the stocking pressing a shallow groove into the top of her thigh, the elastic biting into the flesh; the wet silk clinging to her forearm, see-through where it is wet; a damp patch darkening the seat cushion under her hips.

ANATOMY: one head, one neck, two arms, two legs, two feet of five toes each, nothing missing, nothing extra, no third limb; no doll joints, no porcelain skin, no glassy eyes, no doll face.

COUNT: one head, two arms, two hands, two separate legs — a visible gap between the two shins, two ankles, two feet of five toes each, five castors, no shoes, no third leg.

BACKGROUND: one flat chroma-key green, exactly #3CB821, corner to corner — no texture, no gradient, no vignette, no ground shadow, no floor mat, no rug, nothing laid on the green.

HEAT: a bead of sweat at her temple and one running from her collarbone to her throat; her chest flushed pink to the collarbones; her mouth open, her breath ragged and audible; her knees trembling where they hold her up.
```