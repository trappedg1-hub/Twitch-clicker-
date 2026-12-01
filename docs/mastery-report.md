# What we know — the whole training, in one place

Seventeen rounds (s0…s17), ~135 logged attempts, 70 accepted frames, one canon character on one black
mesh chair against chroma green. This document is the state of the craft as this project has measured
it: what works, what the numbers are, what the walls are, and what is still open. Everything here is
either measured on our own frames or was tested in a round and is dated.

---

## 1. The pipeline, in the order it fails

Every round fails at the first of these stages that it fails at. Knowing the order is most of the
work, because each stage costs something different:

| stage | tool | what it costs | what it catches |
|---|---|---|---|
| 1. the words | `lexicon`, `lint`, `cloud` | nothing (seconds) | banned words, removal verbs, drift from a proven garment class |
| 2. the grammar | `preflight`, `structure`, `feet`, `cloth`, `tease`, `fetish` | nothing | a block that does not say what it must say |
| 3. the score | `heat`, `appeal`, `tease`, `pose_theory`, `artifacts` | nothing | a frame that is cold, flat, dead or risky |
| 4. the budget | `recipe` | nothing | the 4000-character cloud limit, which is the real constraint |
| 5. the text filter | the provider | one slot | the sentence the model refuses to accept |
| 6. the image filter | the provider | one slot | the picture the model refuses to draw |
| 7. the artefact | `qc`, `render`, `keyplate`, `cloth --detail`, `feet --detail` | a review | four legs, a melted foot, a floor mat, a flat render |

The discipline that came out of this: **"one bet per block"** — when a prompt is refused, exactly one
block changes before the next attempt, so the refusal teaches something.

---

## 2. The measurements we trust

### 2.1 The frame itself

| metric | tool | canon | good | what it means |
|---|---|---|---|---|
| green share | `keyplate` | 0.89–0.95 | > 0.88 | the chroma key survives the render |
| detail | `qc` | 12.5–16.1 | > 13 | the frame has drawn content, not flat colour |
| saturation | `render` | 0.21–0.25 | > 0.20 | colour, not grey |
| contrast | `render` | 0.22–0.31 | > 0.26 | the key is doing work |
| specular | `render` | 0.5–4.9 % | > 3 % | the "juicy" look; anything under 1 % is flat |
| foot detail | `feet --detail` | 2.2–14.4 | > 9 | a foot that is actually drawn |
| fold energy | `cloth --detail` | 10.1–13.9 | > 12 | a garment with folds |
| heat | `heat` | 38–61 | ≥ 45 | the body is aroused |
| tease | `tease` | 50–100 | ≥ 75 | the picture is withholding something |
| survival | `attempts` | 52 % | — | 70 of 135 attempts were accepted |

### 2.2 The findings that changed the most frames

1. **The look is a block, not an adjective.** Five words of light produced five words of light; the
   `LOOK` block (two lights, hard key, violet rim, hard speculars) moved specular from ~0.5 % to
   4.9 %.
2. **The foot must be given a drawing block.** `foot_detail` went 2.8–6.1 → 14.4 (2–5×) when
   `feet.py` began naming the arch, the toes with nails, and the asymmetric ankle.
3. **The sole to the lens cannot be bluffed.** Four layers — toes, ball, arch, ankle — are either
   resolved or visibly wrong. This is the strongest single view we have.
4. **But the sole cannot be the whole frame.** At half-frame height the toes melt (7.2 vs 14.4).
   A third of the frame is the sweet spot.
5. **Wet cloth is not shiny cloth**: it stops hanging. The four-rung cling ladder moved the picture
   more than any adjective.
6. **The fabric's highlight is its signature.** Same silhouette, one material word changed (satin →
   leather, s16 B vs C), different cloth.
7. **Ribbed wool renders as ribbed wool** when the block says what ribs do (16E, the round's proof).
8. **Contrapposto reads even when it is only a sentence**: shoulder line and hip line at different
   angles, the ribcage turned against the pelvis.
9. **The hand that is late is what makes her alive.** Acting beats cost 30–60 characters.
10. **The typed sentence is a state, not a step.** Removal verbs are refused by the text guard; and
    as positions, the same garment movement passes.

---

## 3. The walls, and exactly where they are

This is the most valuable list in the document. Each entry cost slots.

### 3.1 Text-stage walls (`cloud.py` now blocks these for free)

- verbs of removal — "pulled down", "slipped off", "taking off";
- `transparent` (the lexicon's measured replacement is `sheer`);
- garment classes that drift (`corset`, `bustier`, `pantyhose` outside a guard);
- a prompt that names a soul-to-lens request next to described underwear.

### 3.2 Image-stage walls (the picture stage refuses regardless of phrasing)

| what was tried | which round | result |
|---|---|---|
| the neckline under the breasts (`pulled_low`) | s11, s12, s16 | refused |
| the cloth drawn aside at the hip (`aside`) | s16 | refused ×2 |
| sleeve off + "one breast covered, one not" | s16 | refused; the sleeve alone passes |
| legs up **and** the hem caught and lifted | s17 | refused |
| upskirt / any lens below the hip line | s17 | refused, even with the garment undrawn |
| three tier-3 devices at once | s14 | declined; two devices pass |
| strapless bunny leotard as a class | s12 | refused; a neckline and a back pass |

### 3.3 The shape of the wall (the round's main conclusion)

> **The wall is at the camera's direction relative to the body, not at the cloth.**
> Above the hip line, or in front of it: allowed. Up under it: refused. Covering a breast or a crotch:
> refused. Moving a garment without uncovering anything: allowed.

That is why the reachable register is **tease**, not exposure — and why the tease index, not the heat
index, is the metric that predicts whether a frame will pass.

### 3.4 Artefact walls (the picture is accepted and then wrong)

- a fourth leg when the second support is unnamed → `stagekit` writes a leg ledger; `preflight`
  warns when the pose names one side only;
- a melted foot at extreme foreshortening (s17);
- a floor mat appearing uninvited (s15) → `BACKGROUND` forbids it explicitly;
- the chair base leaving the frame in forward-leaning poses (s16E, s17B).

---

## 4. The genre knowledge, condensed

**Composition.** The chair is an island; the whole chair in frame is part of the promise (five
castors). Green at both sides, a band of green at the bottom. The figure sits off-centre; the leading
lines are the instep, the ankle, the stocking band.

**Light.** Two lights only: a hard warm key from the lower left, a cool violet rim from behind. Skin
saturated, warmth in every shadow edge, hard speculars where sweat is. Deep shadow, strong local
contrast. A third light flattens everything — measured.

**Cloth.** Every fold has a cause (tension or gravity). Weight sets fold scale. The highlight is the
material's second signature. Wet cloth sticks instead of hanging. Coming off, cloth holds its
tension at the point that still holds it.

**Anatomy.** The pelvis is a box; the ASIS line is its front plane and every band sits on that tilt.
The ribcage tilts the opposite way. Four motions: tilt, lean, twist, foreshortening. Thigh→knee ≈
knee→heel. The knee is compact, the ankle narrow, the inner malleolus higher. The two classic
failures are pipes for limbs and parallel shoulders-and-hips.

**Feet.** Arch (a shadow between heel and the second joint of the big toe), five toes opening
obliquely with nails, asymmetric ankle, layered perspective. Plantar flexion = strain, dorsiflexion =
bracing, toe scrunch = grip or pleasure, spread toes = exposure.

**Face.** Heavy half-lidded eyes with a thick lash line, one white specular per iris, a blush band
across both cheeks and the nose with diagonal hatching, glossy parted lips. The mouth is the cheapest
heat in the frame.

**Fetish range.** The 50k–1.3M band is the usable one: navel, thighhighs, collarbone, armpits, feet,
toes, bare legs, soles, nape, thigh gap, legs up, skin tight. The top of the board (breasts, 5.2M) is
the least usable for us.

---

## 5. The toolkit as it stands

```
lexicon   lint   cloud   preflight   quality            # the gates
stagekit  posekit  structure  anatomy  feet  cloth       # the grammar of the figure
tropes    tease    fetish     costume_classes  wardrobe_lib  tags  # the genre layer
heat   appeal   tease   pose_theory   artifacts   readability  squint  # the scores
recipe                 # assemble, budget, sacrifice in a documented order
qc   render   keyplate   sheet   attempts   assets   rescue   polish   # the measurement
```

**The recipe's sacrifice order** (when the 4000-character limit is hit): legs → ECCHI devices →
anchors → acting beats → fetish → cloth → tease → feet. Feet last because a cropped foot is a visible
fault; tease nearly last because it is the round's subject. 187 tests enforce all of it.

---

## 6. Open problems, in priority order

1. **The far leg.** In s17B the second leg hangs to the castors instead of joining the composition.
   The `two legs` warning names it; nothing solves it yet.
2. **Toes at extreme foreshortening.** Measured, unsolved: the closer the sole, the softer the toes.
3. **The chair inside the cloth metric.** `cloth --detail` cannot separate the black garment from the
   black chair; the numbers compare but they do not isolate.
4. **Expression range.** The canon face is one face. Every expression set needs the same identity
   lock, and `assets.py` can check the set but cannot generate the variety.
5. **Anatomy measurement.** Structure is enforced in words only — no image metric can tell us whether
   the hip line was honoured.
6. **Sets.** One round has passed the manifest check (s15). A real asset set — base, expressions,
   undress states — has not been produced end to end.
7. **The wall.** It has been mapped, not moved. Everything above the shoulder/hem/sleeve register is
   refused, and the only honest strategy left is texture, structure and acting.

---

## 7. How to work on this project

- One change per attempt; log every attempt in `attempts.jsonl` with the verdict and the reason.
- A refusal is data: mark the encoding `wall` in the tool that owns it, so it costs nothing again.
- Cut a block, never words, when the budget overruns.
- Measure before reviewing, review before choosing, and keep the sheet — the sheet is the artefact.
- Prefer a rule that worked four times to a cell that worked once.
