# Wild Leopard — следующий день после Salad Gyaru (условно День 12 / будущий `t12`)

> **Порядок дней:** **Office Siren** (уже в игре) → **Salad Gyaru День 11** (`s0–s5` собран, `s5=R533`, в `drafts/day11_salad_gyaru/`) → **Wild Leopard** (этот сет, сейчас `drafts/day12_wild_leopard/`).
>
> **Сборка отложена:** в игру, `public/art/`, `src/`, `keyed/`, `game/`, `masters5k/` и 5K ONNX ничего не переносим до общей сборки новых дней. Архитектура приложения, 10-концептный workflow, pairwise compare UI и `selectDisplayedSubStage` не меняются. PR не создаётся.

## Статус
- **Wave 1: `R620–R629`** — 10 самостоятельных полноцветных full-body концептов `2:3` на `#00FF00` с чёрным креслом стримера (один референс `public/art/heroine_t1_s2.webp`, без очков, без манекенов).
- **Preflight:** `10/10 PASS` и в `heat_lab`, и в `office_siren`; `0` блоков / `0` предупреждений; `negations=0`; `6/6` heat-осей; `8,538–8,890B`; `ecchi_index 60.3–67.4` (mean `64.22`, между `r309=49.0`→`3.4` и `r396=69.1`→`3.9`).
- **Слоты `s0–s5`:** открыты, выбираются **только вручную пользователем** через compare / Select (и оценки `0–5`, если даёшь числа).

## Что залочено в каждом кадре
- Очень короткое облегающее клубное мини-платье из плотного леопардового стрейч-атласа; тонкая чёрная окантовка и золотые детали (O-ring у выреза, золотой бегунок молнии на спине, цепочка по талии, золотые бар-таки).
- **Две различимые ткани на вставках:** фактурная чёрная шестиугольная сетка с узелками нитей **под отдельной** кристально-прозрачной плёнкой органзы-винила со своими скользящими бликами — на глубоком V-вороте/верхней части груди над непрозрачным лифом и на обеих боковых панелях талии/рёбер.
- Леопардовые чулки до верха бедра с широкими чёрными кружевными валиками; **oversize леопардовая меховая шубка** на плечах / спущенная к локтям / накидкой; глянцевые чёрные платформы на шпильке с золотыми пряжками; многослойные золотые цепи и колье; чёрный декоративный чокер с золотым O-ring и сердечком; крупные серьги-кольца и золотые кольца; длинные чёрные ногти с золотом.
- Объёмные layered гяру-причёски с разными силуэтами, чёлками и раскладками **леопардовых + золотых заколок**.
- Максимально выразительная adult-аниме мимика: огромные розовые **heart-pupils** и концентрические heart-catchlights в обоих открытых глазах, длинные ресницы, тяжёлый гяру-лайнер, блестящие губы, плотный малиновый штрихованный румянец от ушей до груди, `brimming lower waterline`, язычок / прикушенная губа / смех — при осознанном уверенном контакте с камерой. Интимная анатомия закрыта (не-явный потолок движка; слова `hentai / mindbreak / nymph` в генератор не передаются).

## Матрица 10 концептов Wave 1
| № | Run | Ракурс | Причёска | Заколки | Мимика | Gate (`ecchi` · оси · оба профиля) |
|---|---|---|---|---|---|---|
| `#1` | `R620` | front | High half-up crown pouf + side-swept pointed bangs + flipped ends | Right: 3 leopard bow/barrettes · Left: gold X bobby pins + gold star | Wide upward fukan heart gaze + lower-lip catch & tiny tongue peek | `66.2` · 6/6 · PASS |
| `#2` | `R621` | three_quarter | Extra-voluminous cascading layered mane + choppy feathered bangs | Left: 3-clip leopard ladder · Right: gold safety-pin + star barrettes | Half-closed knowing bliss hearts down into low aori + gasp-grin tongue tip | `66.4` · 6/6 · PASS |
| `#3` | `R622` | three_quarter | Towering half-up fountain ponytail over right shoulder + blunt-feathered bangs | Ponytail base: leopard ribbon + 2 mini clips · Left: 3-pin gold fan | Over-right-shoulder open lookback laugh + curled tongue tip | `63.9` · 6/6 · PASS |
| `#4` | `R623` | back | High right side-tail with fluffy teased base + straight pointed bang clumps | Left crown: mini leopard claw + bow cluster · Right: gold X + crescent | Cheeky over-rail V-sign heart gaze + tongue tip at upper-lip corner | `64.0` · 6/6 · PASS |
| `#5` | `R624` | three_quarter | Brushed-out glam waves + deep asymmetric side-part bang swoop | Right swept side: leopard bow barrettes · Left: 2 parallel gold bars | Languid half-closed heart gaze + plump lower-lip catch & tiny tongue tip | `67.4` · 6/6 · PASS |
| `#6` | `R625` | back | Teased crown + spiky gyaru flipped back lengths + curled tendrils | Right crown: leopard heart/star/rect constellation · Left: gold chain + needle pins | Over-left-shoulder magnetic lookback + radiant gasp-laugh tongue tip | `64.7` · 6/6 · PASS |
| `#7` | `R626` | side | High wrapped half-updo + dynamically flying layered lengths | Behind right ear: vertical leopard barrettes · Half-updo: gold needle + chain pins | Joyful mid-turn tilt + wide sparkling heart laugh-grin | `62.1` · 6/6 · PASS |
| `#8` | `R627` | three_quarter | Heavy left-swept cascading mane + puffed crown + thick fringe clumps | 2 leopard bows left + 1 long barrette right + gold crescents & cross-pins | Down-into-aori overhead bliss gaze + thrilled gasp-grin tongue tip | `63.6` · 6/6 · PASS |
| `#9` | `R628` | front | Voluminous crimped-texture layers + mixed pointed/feathered bangs | Right: 4-pin diagonal leopard ladder · Left: gold triangle + bar clips | Tilted feline mischief + one brow raised + parted pout-grin tongue tip | `60.3` · 6/6 · PASS |
| `#10` | `R629` | three_quarter | Maximal high-crown gyaru mane + sweeping bangs + flying ends | Left: oversized leopard bow-barrette + 2 minis · Right: leopard hearts + gold pin fan | Finale direct heart-pupil lock + inward shoulder roll + radiant gasp-laugh | `63.6` · 6/6 · PASS |

Подробная механика поз, игра шубки и свет каждого кадра — в `manifest.json → waves.wave1.candidates`.
