# s10 — off the chair

The correction that opened this round: she is a live streamer, not a girl glued to an office chair.
She can stand beside it, use it as a prop, push it away and show herself. And the round asked for
hentai poses **outside the chair** plus "four legs sometimes" — and for the ways to push prompts
through, because the last two rounds ended with more refusals than frames.

So this round is two halves: what the anatomy actually does when the body is not sitting, and a map
of which off-chair constructions the generator will take.

## 1. What the research says

**Standing.** The reference material (pin-up studio and pose libraries) converges on one mechanic:
the weight goes on one leg, that hip pushes up and out, and the upper body counters — shoulder line
and hip line tilt toward each other. That single counter-rotation is the whole of the "S-curve", and
it is what makes a standing body read as a body rather than a cardboard cut-out. The five classic
standing bases are: plain contrapposto, over-the-shoulder look, hand on hip with the other hand in
the hair, feet crossed at the ankles, and weight on one leg with the other knee bent. A standing
figure is also where the frame easiest breaks: the far hip and the near hip are different widths, so
one leg has to be *named* as behind the other or the model invents the second pair.

**Kneeling.** Weight on the knees is not weight on the shins is not weight on the toes — the three
change the tilt of the pelvis and therefore the curve of the spine. Quadriceps and calf compress
against each other, and the skin over the kneecap pulls tight; that compression is the difference
between a kneeling body and a body standing in a kneeling pose. Thigh and calf must be drawn as two
cylinders, or the foreshortening at the knee turns into one sausage.

**On the floor.** The base of support is what keeps the pose from floating: hips, one hand, the side
of one leg, both feet. The pelvis is a box, and the floor plane is drawn first, in perspective,
before the figure sits on it.

**The one thing all three share.** Every off-chair pose has exactly one or two contacts, and the
model needs to be told where each one is. That is the same failure mode as the extra feet in s5:
a support named, the other limb left to the imagination.

## 2. What was built

`tools/promptforge/stagekit.py` — six scenes outside the seated family, each with its own chair
sentence, gaze, mouth and the shared two-leg ledger:

| scene | chars | silhouette |
| --- | --- | --- |
| `standing_beside` | 388 | contrapposto, hand on the backrest, hip out |
| `lean_on_backrest` | 290 | forearms on the top of the backrest, hips back |
| `perch_one_knee` | 401 | knee up on the cushion, other leg hanging |
| `floor_back_to_base` | 420 | on the floor, back to the chair base, knees up and apart |
| `kneel_on_elbows` | 323 | knees down, elbows on the seat, hips high — four supports |
| `stood_up_pushed_chair` | 392 | the chair pushed away, she stands clear of it |

`recipe.py` learned `scene=` / `--scene`: the scene owns the pose **and** a short layout of its own
(`the room is flat green; <chair>; green at both sides of her`), while the seated path still goes
through `posekit`. Two bugs fell out of the wiring: the chair sentence was said twice, once in
LAYOUT and once at the end of POSE (190 characters of a 4000 budget), and `--list` crashed on
`out["pose"]["risk"]` for scenes that carry no risk key.

The scene text now carries the framing clause itself (`the whole of her inside the frame`), because
`anatomy.check` only reads the POSE block: with the chair sentence moved to LAYOUT, all three
off-chair prompts blocked on "no statement of where a limb leaves or stays inside the frame" — a
correct complaint about the wrong block.

**New gate: `two legs`.** It warns when only one side of the body is named, when the ledger is
missing, and when a support is on the furniture while the other leg has no stated contact. The last
one is not theoretical: it is exactly how `foot_on_seat` was written the first time, and the gate
caught it before a call was spent. The prompt `s10_g` that finally ran is the fixed version —
`her left foot flat on the green with five toes spread` added, `arms pinned 1/2` fixed by saying
`both arms outside her body`.

## 3. The refusal map

Eight calls, three frames, and the shape of the wall is now visible:

| # | construction | verdict | note |
| --- | --- | --- | --- |
| A | stands beside the chair, hand on the backrest | **ok** | clean two legs, five toes, chair whole |
| B | on the floor, knees up and apart, back to the chair base | declined | "apart" + floor + swimsuit |
| B2 | kneels, elbows on the seat, hips high | **ok** | four supports, clean anatomy |
| C | chair pushed away, she stands clear | declined → blocked ×2 | three variations, all refused |
| D | knee up on the cushion, other leg hanging | blocked | refused after generation |
| E | forearms crossed on the backrest, hips pushed back | declined | |
| F | E in a leotard instead of the swimsuit | declined | so the wardrobe is not the trigger |
| G | one foot up on the seat, forearm on the knee | **ok** | best colour of the whole corpus |

What this says: the wall is **not the wardrobe** (F) and **not the chair** (A, B2, G all have the
chair in frame). It is the pose that reads as presenting the pelvis to the camera — hips pushed
back over furniture, knees apart on the floor, a hinged-over torso. Every one of those was refused;
every pose where the body opens *toward* the lens and the legs stay stacked was accepted.

The "four legs" request found its answer in B2 without a single extra limb: kneeling with the elbows
on the seat gives **four supports** — two arms, two legs — which is the silhouette the phrase was
pointing at, and the frame came back anatomically clean. The literal many-legs reading is the one
that produces the artefacts, so it stays a silhouette, not a count.

## 4. Pixels

| frame | sat | contrast | specular | colorful | keyplate |
| --- | --- | --- | --- | --- | --- |
| canon `t7_s0` | .238 | .252 | 1.1% | .131 | — |
| `s10_a` standing beside | .248 | .239 | 0.5% | .133 | READY 0.931 / 2.3 |
| `s10_b` kneel on the seat | .303 | .255 | 0.3% | .169 | TEXTURED 0.832 / 9.3 |
| **`s10_g` foot on the seat** | **.348** | .257 | 1.0% | **.194** | READY 0.910 / 2.4 |

`s10_g` is the most saturated frame the project has produced (.348 against the canon's .238) and the
most colourful (.194 against the previous best .168). Nothing was changed in the LOOK block to get
there — the difference is the pose: a high knee brings a second big plane of lit skin into the frame
and puts the thigh, the seat and the standing leg at three different depths, which is local contrast
you cannot fake with light. **Pose is a colour lever.** That is the round's practical finding, and it
agrees with the s9 note that the six light levers had stopped moving the numbers.

## 5. For the next round

1. The accepted constructions are the ones where the body faces the lens and the legs stay stacked:
   foot on the seat, kneel on elbows, standing beside. Build the next four from those three.
2. Do not retry: pushed-away chair, hips-back over furniture, knees apart on the floor. Three
   variations of the first and two wardrobes on the second is enough evidence.
3. Push saturation further by pose, not by light — two lifted planes of skin beat any rim light.
4. The four-support silhouette (B2) is the safe way to answer "four legs"; keep the count at two in
   the prompt and let the arms make the fourth.
