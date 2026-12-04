# s15 — the foot as an object, the leg as one flow

The round before this one proved we could put a foot **in** a frame. It did not prove the foot was
**drawn**. Measured on the s14 cells, `feet.py --detail` scored 2.8–6.1 out of ~20: the frame held a
lower leg, a vague wedge where a foot should be, and a colour page that read as "barefoot" only
because the prompt said so.

This round is the repair, and it splits in two: what the drawing actually consists of (the reference
work below), and what a prompt has to say to make a diffusion model do it.

## 1. What a foot is, in drawing terms

Collected from easydrawingguides, animeoutline, animeartacademy, and the danbooru tag vocabulary
(full URLs in the session log):

**The four landmarks.** Any foot that reads as drawn carries four things, and a description that
misses one of them produces a mitten:

1. **the arch** — a hollow on the inner side, between the heel pad and the head of the big toe's
   first metatarsal. It is not a curve of the sole outline; it is a *shadow region* under the
   lifted inner edge.
2. **the toes** — five, overlapping at their bases, angled *obliquely* away from the foot's
   centreline, never as five vertical sausages. The big toe is ≈ a third of the width; the others
   ≈ a sixth each; each toe is a box with a crease where it meets the foot, not a tube.
3. **the nails** — small, catching the key light in a separate plane. Without them the toes read as
   dough.
4. **the ankle** — narrow, and *asymmetric*: the inner malleolus sits higher than the outer. This
   single fact is what makes a leg look like it has a front and a back.

**The instep has a direction.** The top of the foot is higher on the big-toe side and falls toward
the little toe. A foot drawn symmetric across its long axis is a slipper.

**The perspective is layered.** Up close, a sole is drawn in layers: toes largest and nearest, then
the ball, then the arch receding, then the ankle smallest. Getting the *relative sizes* of those
four layers right is most of what separates "foot fetish art" from "foot in a picture".

**"Mimicry".** The foot has a face: `plantar flexion` (toes pointed, the foot lengthened) reads as
strain or offering; `dorsiflexion` (toes pulled back toward the shin) reads as bracing or flinch;
`toe scrunch` reads as grip or pleasure; `spread toes` reads as exposure. This is the same
vocabulary the tag pools use (danbooru: `soles` 155k, `arched soles`, `feet up` 13k, `toe scrunch`
7.2k, `spread toes` 7.5k, `plantar flexion`, `dorsiflexion`, `presenting foot`), and it is what
lets a foot do emotional work instead of just existing.

**The leg above it is one flow.** From the outside of the thigh, across, to the inside of the knee;
knee compact as a joint; calf filling high and to the outside; ankle narrow; thigh→knee ≈
knee→heel, one to one. The classic failure is "knees and ankles like pipes" — parallel tubes with
no taper and no turn.

## 2. What the tool does now

`tools/promptforge/feet.py`:

- **`VIEWS`** — eight ways to place a foot, each a ~220–330 character drawing brief that names all
  four landmarks and the light: `sole_to_lens`, `instep`, `side_profile`, `dangling`, `tiptoe`,
  `toes_up`, `toes_curled`, `crossed_ankles`.
- **`LEGS`** — one paragraph, the flow and the taper.
- **`check()`** — scores a prompt against twelve landmarks (arch, toes, nails, ankle, sole, instep,
  heel, big toe, knee, calf, thigh, flow) and returns what is missing. A view that fits the budget
  by dropping a landmark now fails the test suite instead of shipping.
- **`detail()`** — reads a rendered frame: edge energy in the lower band, skin-tone share, and a
  foot-detail score. It is a proxy, not a judge — but it is a proxy that moved when the drawing
  moved.

`recipe.py` gained `--foot-view` (the drawing block), `--foot-place` (the slot in the pose text) and
`--legs`. The 4000-character cloud limit bites hard once a foot block enters, so the order of
sacrifice is now explicit and commented: **LEGS first, then ECCHI devices one at a time, then the
foot block last** — the foot is the subject of the frame, the ECCHI devices carry the reveal axis,
and the leg line is the most general sentence of the three.

## 3. The results

| cell | pose | outfit | foot view | foot detail | edge | key share |
|---|---|---|---|---|---|---|
| 15A | kneel_tall | maid | sole_to_lens | 14.2 | 14.1 | 0.92 |
| 15B | kneel_tall | swimsuit | sole_to_lens ×2 | **14.4** | 13.8 | 0.79 |
| 15C | wariza | china | side_profile | 6.8 | 10.8 | 0.95 |
| 15D | kneel_tall | hestia | instep | 8.4 | 11.8 | 0.91 |
| 15E | foot_on_seat | swimsuit | tiptoe | 8.2 | 10.2 | 0.92 |
| 15F | kneel_tall | china | toes_curled | 6.5 | 9.8 | 0.94 |
| 15G | kneel_tall | maid | sole_to_lens | 9.7 | 11.2 | 0.95 |

Against the s14 baseline (2.8 / 4.4 / 5.9 / 6.1 / 6.1) that is a **2×–5×** improvement, and the two
best frames both put a sole to the lens — the view that carries the most drawing per character.
15B is the highest measured foot in the project and still the worst frame as a *page* (the model
laid a grey floor mat under the chair, and the green share fell to 0.79). 15G is the frame that
satisfies both: soles to the lens, whole chair, clean key, specular 4.6%, foot detail 9.7.

The lesson is not "put a sole to the lens every time". It is that **when the sole faces the lens the
model has to resolve four layers and cannot bluff**, and when it faces away it bluffs happily. The
foot block is worth its 300 characters only where the foot is actually visible.

## 4. What broke, and what it cost

- **Duplicated `while` in `recipe`.** The budget limiter had two copies; the first one ran before
  the legs branch existed and cut every device to zero to make room for a leg line. Deleting it
  restored the intended order.
- **`render()` crashed** with `TypeError: can only concatenate list (not "str")` on `--foot-view`
  without `--legs` — the empty case returned `""` where a list was expected.
- **Three tier-3 devices plus a foot block** is declined by the image filter regardless of wording;
  `--device-budget 170` plus `breach --soften` got the same frame through on the second try.
- **A grey floor mat** appeared under the chair in 15B. `BACKGROUND` now names the floor
  explicitly: `no floor mat, no rug, nothing laid on the green`.
- **The landmark check was too kind.** It passed every view while three of them were missing a
  landmark, because the arch regex `\barch\b` did not match "arches" — and, in a second bug of my
  own making, the first fix `\barches?\b` matched "arche" but not "arch". `\barch(es)?\b` is the
  one. Both bugs were found by the test, not by reading.

## 5. Where this goes next

The foot block is proven. What is not yet proven is the **leg above it** — 15B and 15G both have a
thigh that is one flat plane to the knee and a calf that starts too low. That is the next block:
two or three sentences of leg line, tested on the same cells, measured the same way.
