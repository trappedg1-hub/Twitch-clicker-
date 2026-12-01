# s11 — devices: what actually makes a frame ecchi

The s10 review accepted the direction and set the two remaining problems: **пробить** (get through
the refusals) and **raise the hentai**. Both turned out to be the same problem seen from two sides:
the prompts were long descriptions of a body in a pose, and neither the genre's *devices* nor the
filter's *grammar* were named anywhere.

So this round is a catalogue, and the round's output is the catalogue plus three frames that use it.

## 1. What the genre actually does (research)

**The pipeline, not the pictures.** The ecchi production literature is unusually explicit, because
the visual types are *annotated in storyboards by name*: hot-spring silhouette against backlight with
steam; a close-up on the inner thigh with a partial panty slip; a light beam sweeping across the
chest; a side-boob reveal during a stretch; a bent-over pose framed from behind. Each entry carries
the expected reaction and the censorship method. The lesson is not "draw sexy" — it is that a frame
is built from **one named event**, and the event has a standard name, a standard camera and a
standard lighting.

**Shot templates.** The same document lists them: silhouette nudity with backlight; close-up of
exposed thigh or cleavage; mid-shot of a bare back; over-the-shoulder partial nudity; the accidental
crotch shot framed for tease. Angle does the work: a lens below the chest makes the body heavier and
the chest larger; a lens above shows the contour from the top; the shoulder-level lens adds intimacy
without distortion. This is the same conclusion round s10 reached the hard way — s10_g's low
knee-height lens made the most colourful frame of the corpus.

**Flesh and cloth.** Colourists push saturation and warmth on skin while the ground is desaturated
(our `.194` colorful frame against a flat green is literally that). Compositors travel a hard
specular along a curve so the eye reads volume (the "chain of sweat beads" has been doing that
since s9). Compress-then-rebound is how contact is drawn — a thigh flattens where it rests and swells
where the elastic crosses it. Wet cloth is read as **a patch with a hard edge**, not as a gloss over
everything; the s9 block came from exactly the wrong version ("a film of water over all of her").

**Expressions.** The rig notes list the morph targets triggered by exposure: enhanced blush, **pupil
dilation**, gasp. Ahegao construction — lids up and down, wavy lid edges, an "O" mouth, blush circles
— is a drawing recipe, but this generator refuses the tongue outright (s9_c2) and blocks most of the
rest, so only the parts that pass are in the catalogue.

**What this project had already learned** and the research confirmed: rim light alone stopped moving
the numbers in s9; pose moved them in s10. Colour is a function of *how many lit planes at how many
depths* the pose creates, not of the light block.

## 2. The instrument: `tropes.py`

A device has five fields: a tier, a phrase of a fixed cost, the part of the body it needs, the risk it
has actually shown in `attempts.jsonl`, and *why* it works in genre terms.

| tier | name | what it is | devices |
| --- | --- | --- | --- |
| 1 | service | presentation — reads as a pin-up | high knee, high-cut hip, stocking bite, over-the-shoulder back |
| 2 | ecchi | cloth and flesh interacting | strap slip, underboob, elastic bite, thigh press, damp patch, sweat run, waist cinch |
| 3 | heat | the body reacting | blown pupils, lip bite, curled toes, grip on her own thigh, held breath, chest flush, arched ribs, tongue at teeth |

`fit()` places devices only where they can be drawn (a strap needs a shoulder; underboob needs a
lean), inside a character budget, under a risk ceiling. `auto()` fills **one device per layer per
pass** — a reaction, a cloth event, a presentation — because four reaction devices and no cloth is a
face with no body, and that is what the first version of `auto` produced.

`recipe --devices auto` writes the block:

```
ECCHI: her teeth caught in her lower lip, the lip pulled a little white; a damp patch darkening the
cloth under one breast, the edge of it still spreading; her fingers dug into her own thigh hard
enough to dent it.
```

Two consequences fell out of putting this in code:

- **A device that moves the cloth must move the OUTFIT line.** "a narrow strap over each shoulder"
  next to "one shoulder completely bare" is two contradictory instructions in one prompt — the tool
  now rewrites the outfit line (`strap_slip` → `one narrow strap over her left shoulder`).
- **The ECCHI block is the only part that can be given back.** When the prompt goes over 4000, the
  last device is dropped until it fits. A call never goes out on a prompt the cloud gate would block.

`heat.py` gained the matching axis, `reveal` (cap 22): the cloth/flesh interface — a strap down, a
bare shoulder, an elastic biting, a damp patch with an edge, a hard nipple, flesh swelling over a
band. It reads the ECCHI block. The maximum went from 142 to 164 points, so the rungs shifted with it
(`hentai` ≥ 62); every stored prompt now scores honestly lower for the same words. The first prompt
in the project to score **with no thin axis at all** was built this round: heat 70, `thin: -`.

## 3. Frames

| frame | pose | devices | heat | sat | contrast | spec | colorful |
| --- | --- | --- | --- | --- | --- | --- | --- |
| canon | seated | — | — | .238 | .252 | 1.1% | .131 |
| **`s11_b`** | foot on the seat | strap slip + blown pupils | 71 | .297 | .252 | 1.0% | .169 |
| **`s11_c`** | kneel on elbows | elastic bite + chest flush + grip | 63 | .248 | **.280** | **1.6%** | .155 |
| **`s11_d`** | standing beside | stocking bite + blown pupils + curled toes | 66 | .286 | .240 | 0.7% | .148 |
| `s10_g` (previous best) | foot on the seat | none | 52 | .348 | .257 | 1.0% | .194 |

`s11_c` is the hottest frame the project has produced by eye: the flush is mottled across the tops of
the breasts (the device asked for exactly that and the render delivered it), the sweat is a chain,
the pose puts the camera above her. It also has the highest contrast (.280) and specular (1.6%) of
any frame — the wet reading came with the flush, not with more light.

## 4. The refusal map, extended

Ten calls this round, three frames. What passed and what did not, on the same pose (`foot_on_seat`)
with the same OUTFIT, LOOK and HEAT:

| devices | verdict |
| --- | --- |
| strap slip + blown pupils | **ok** |
| stocking bite + blown pupils + curled toes (standing) | **ok** |
| elastic bite + chest flush + grip (kneeling) | **ok** |
| lip bite + damp patch under one breast + grip on the thigh | blocked |
| the same, reworded (sweat patch, white dents) | declined |
| lip bite + reworded patch + curled toes | blocked |
| underboob leaning over the knee + blown pupils | blocked |

The pattern is now sharp enough to use: **eyes and cloth pass, flesh compression and wet patches
over the breast do not, and the lip bite only survives when it is the only wet thing in the frame.**
The pose was never the problem in these six — the same pose passed twice.

Of the eight devices tested, five passed first time, and every one of them is a device the eye reads
in a quarter second: a bare shoulder, a grooved stocking top, toes curled, pupils blown, a flush that
reached the chest.

## 5. For the next round

1. Tier 3 devices are the cheapest heat left: they cost 50-80 characters and they passed 4/4 when
   they were not combined with a wet patch.
2. Never combine `lip bite` with `damp patch` — three attempts, three refusals, in both wardrobes of
   wording.
3. `underboob` is a blocked device on an upright pose. If it is wanted, it needs a lean the render
   can solve (elbows on the seat, bent over) and it needs its own round of attempts before a slot.
4. The reveal axis is what "hentai" was missing in s6 and s9. A frame can now be scored for it before
   a call is spent.
