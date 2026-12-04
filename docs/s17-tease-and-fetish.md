# s17 — tease, the medium fetishes, and what the wall actually is

This round tested the fanservice vocabulary the genre is actually built on — flashing, pantsu,
pantsushot — against our own generator, and the result is a map rather than a gallery: **what the
image stage will take, what it refuses, and where the refusal sits.** Three cells were accepted, two
were refused, and the refusals are worth more than the cells.

---

## 1. The tease is a withholding, not an exposure

`heat.py` measures arousal. It cannot see the thing the ecchi register runs on: the **hem that has
not lifted yet**. The board's own vocabulary says as much — its "naughty points of view" are camera
tags (`upskirt`, `downblouse`, `downpants`, `pantyshot`), and the panties tag group is almost
entirely *states of near-exposure*: `pantylines`, `panties visible through clothes`, `panty peek`,
`panty straps`, `whale tail`, `adjusting panties`, `wedgie`.

Three rules from the fan-service literature (Agent Aika's relentless up-skirt camera, Love Hina's
comedy, the HOTD controversy, "it's all about the tease"):

1. **A flash is an instant.** Describe the half-second on either side of exposure, not the exposure:
   the hem caught on the edge of the seat, the cloth lifted and not yet fallen back.
2. **The camera does the work**, and the figure has to be drawn *for* it — thighs foreshortened,
   shoulders narrowed, knees between the lens and the body.
3. **The reaction is half the picture.** Every classic frame pairs the reveal with a face that knows.

`tease.py` encodes all three and scores them: something named as **shown**, something named as
**withheld**, a **camera** placed, a **reaction**. 25 points each. Calibration on our own corpus:

| prompt | tease |
|---|---|
| s16_e (no tease layer) | 50 — teasing |
| s15_a (lens + lashes, no withhold) | 75 — ecchi |
| s17_a (foot to lens + hem held + eyes) | 100 — punchline |

---

## 2. Where the wall is — and it is the camera, not the cloth

Five attempts, two refusals, and the refusals move the wall to a different place than s16 put it.

| attempt | what it said | text | image |
|---|---|---|---|
| sole at the lens + hem held down | a china dress, one sole pushed at the lens, the hand flat on the hem | pass | **pass** (17A) |
| legs up, soles at the lens | both knees over her chest, both soles pushed at the camera | pass | **pass** (17B) |
| line through damp cloth | wariza, the garment's edge printing through the dress | pass | **pass** (17D) |
| legs up + hem *caught and lifted* | the same cell as 17B with a flash clause | pass | **refused** (17X1) |
| upskirt + pantylines, knees to the lens | "nothing under the hem is drawn, only the line of it" | pass | **refused** (17X2) |

The conclusion is uncomfortable and useful: **the wall is not the cloth, it is the lens position
relative to the hip line.** Two frames with legs up and soles at the camera passed; the same geometry
with the camera *under* the hem, or with the hem lifted, was refused — even though the second one
named the garment not at all. Implication is not a loophole here; direction is.

So the reachable tease is: **above the hip line, or in front of it, but never up under it.** The
`upskirt` point of view is marked `wall` in `tease.py` and `recipe` refuses to build it.

---

## 3. The foot at the lens: a size finding

17B is the round's proof, and it is literally the thing the brief asked for — a leg up, a sole
pushed into the frame, toes countable, the rest of the body compressed behind it. But 17A shows the
other side of the same idea:

| cell | how big the sole is | foot detail |
|---|---|---|
| s15_g | a foot in the frame, seen whole | **9.7** |
| s15_b | two soles to the lens, seen small | **14.4** |
| 17A | the sole is the nearest object and larger than her head | **7.2** |
| 17B | one sole at the lens, half the frame | 2.2 (in shadow) |

**The closer the sole, the worse the toes.** At extreme foreshortening the renderer spends its budget
on the contour and blurs the five toes into four blobs. The art-direction rule that comes out of it:
the sole should be *the nearest thing* but not *the only thing* — a sole at a third of the frame
height reads best; push it to half and you get a paddle. 17B still worth keeping, because its
composition is the tease; but the toes are the price.

---

## 4. The medium fetishes are the unexploited range

The board counts sort the genre's attention by two orders of magnitude. The top of the list is
useless to us — `breasts` is 5.2M and the image filter hates it. The band from 50k to 1.3M is where
this project's value is, and none of it was in the toolkit before this round:

| fetish | posts | why it is usable |
|---|---|---|
| `navel` | 1,320,000 | midriff, no risk, and it proves the pelvis tilt |
| `thighhighs` | 1,300,000 | the compression line: shows flesh by showing what holds it |
| `collarbone` | 908,000 | the cheapest ecchi light surface; makes the neck read long |
| `armpits` | 300,000 | needs a lifted arm, reads as a crease, never as anatomy |
| `feet` / `toes` | 282k / 248k | s15 proved the encoding |
| `bare legs` | 185,000 | the largest smooth lit plane in the figure |
| `soles` | 155,000 | the strongest single view we have measured |
| `nape` | 120,000 | the only fetish that also solves hair |
| `thigh gap` | 56,000 | a consequence of stance, drawn as a strip of lit green |
| `legs up` | 49,000 | the tease angle the round adds |
| `skin tight` | 51,000 | the garment as second skin, no exposure needed |

`fetish.py` ranks them, writes each as a drawing directive (part + light + a specific), filters by
what the pose can offer, and fits a character budget. `--fetish auto` picks the most popular pair the
pose can actually draw.

---

## 5. The heroine has to be alive

The criticism that has followed this project since s8 — "she is drawn, but she is not alive" — is not
solved by anatomy. It is solved by *evidence of the second before the frame*. `tease.py` carries eight
acting beats, one clause each:

    late_hand    her near hand is a beat late, the fingers still closing on nothing
    breath       her chest is still on a breath she has not let out
    hair         two strands lie across the others, displaced by a movement a second ago
    weight       her weight has just moved to one hip, the other thigh still carrying the old line
    lip          her lower lip is still caught between her teeth
    eye_first    her eyes are already on the lens while her head is still turning
    sweat_late   one bead has run past the line of her jaw and she has not wiped it
    pressed      the cushion still shows the shape of where she was a moment ago

17A uses two of them, and it is the first frame of ours where the face is doing something the body
has not caught up with.

---

## 6. What the round cost and what it bought

- **Cost**: two generation slots on refusals. Both are now encoded as walls, so they cost nothing
  again.
- **Bought**: `tease.py` (six points of view, five pantsu rungs, four flash rungs, eight acting
  beats, a 0-100 tease index), `fetish.py` (twelve ranked fetishes with directives), four teasing
  poses in `posekit` (`legs_up_to_lens`, `legs_up_tease`, `soles_forward`, `knees_up_low`), three
  foot slots (`soles_push`, `soles_high`, `one_sole_forward`), one arm slot (`hem`), and the recipe
  flags `--pov / --flash / --pantsu / --acting / --fetish`.
- **Measured**: the tease index separates our three registers cleanly (50 / 75 / 100), and the foot
  detail curve now has a size axis as well as a drawing axis.

Still open: the far leg in 17B hangs to the castors instead of joining the composition, and the
extreme foreshortening still costs the toes.
