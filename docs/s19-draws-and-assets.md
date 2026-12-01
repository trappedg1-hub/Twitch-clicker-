# s19 — the fault that was not the prompt, and the first game-ready set

s18 ended with a clean hypothesis: the four feet came from the guard sentence "no leg behind the
chair, no foot under the seat", because naming the place a foot must not be is how you put one there.
s19 spent its slots testing that hypothesis and then, on the evidence, went and built something else.

The hypothesis is **wrong**. The far leg is not a prompt bug. It is a draw.

## 1. The three conditions, one variable

Same pose (`kneel_tall` + twist, soles to the lens), same light, same wardrobe, same budget target.
The only difference is the guard sentence:

| condition | the guard text | feet in the frame |
|---|---|---|
| `a_count` | `TWO LEGS: ... those two feet are all of her, and the count of feet in the frame is two.` | 2 (pose drifted, see §2) |
| `b_none` | no ledger at all — the s15_b condition | **2**, foot detail **19.4** |
| `c_neg` | `TWO LEGS: ... nothing between them, no leg behind the chair, no foot under the seat.` | **2** |

`c_neg` is the same sentence that produced four feet in `s18_legs`. It produced two here. So:

> **The fourth leg is sampling noise on this pose, not a property of the phrasing.** One frame in four
> draws of a soles-to-the-lens pose came back with four feet (`s15_b` 2, `s18_legs` 4, `s19_b_none` 2,
> `s19_c_neg` 2). A guard line cannot fix a coin flip; only a rejection loop can.

The same lesson landed twice in this round, from the other direction: **`s19_a_count` was declined,
and a byte-identical retry of the same prompt passed.** A refusal that a verbatim retry survives is
not a wall. It is one draw.

## 2. What that costs and what it changes

- `attempts.py` now separates the two kinds of claim. `--unsure` lists every label that was tried
  **once** and refused — 66 of 149 attempts. Those are hypotheses, not walls. The walls that survive
  are the ones that repeated (upskirt, `pulled_low`, `aside`, the sole-to-lens-plus-knee-at-the-chest
  pose), and the report's wall table now says which is which.
- The practical answer to the far leg is a **redraw**, priced at roughly one extra slot in four. That
  is cheaper than any more prompt engineering, and it is the honest price.
- `s19_a_count` also refuses to be evidence in the other direction: the count guard's frame came back
  with the feet tucked instead of forward. The guard did not break the count, but it did not test it
  either. One draw, one question.

## 3. The first asset set that is actually game-ready

s18 produced a set of *frames*. `assets.py` describes five canvases for a *game*, and every row in
every manifest so far failed the sprite row by construction: the frames are keyed green, and a sprite
needs alpha. Two tools closed that gap, and both were corrected by their own measurements.

**`cutout.py` — green becomes alpha, and the edge is a number.**
The first version despilled only the pixels still classified as figure and feathered the mask by one
pixel; the halo read **0.138 on four frames in a row** — a green rim on every silhouette. Two fixes,
both from measuring rather than looking: the despill is now global (green may not exceed
max(red, blue) anywhere, background included, where the alpha is zero anyway), and the mask is eroded
a fraction of a pixel before the feather, because the halo lives exactly on the half-green rim that a
feather preserves. Halo after: **0.000** on all six frames, coverage 46–52 %.

**`plate.py` — the cutout placed on the declared canvas.**
`--set` exists because of a measurement: plated one file at a time, the four chair frames fitted by
width (the armrests are the widest thing in the frame) and one narrow pose fitted by height, and the
set arrived with heads at 0.099 and 0.060 — a 0.039 drift against a 0.03 tolerance, produced entirely
by my own plater. The scale is a property of the set, so it is computed once from the member that needs
the smallest one and applied to all.

**`assets --silhouette` — the lock the head/feet check was not making.**
The 1080×1920 set passed the identity lock with `top` 0.099 and `bottom` 0.919 identical across all six
cells. It also contained `e4`, where the arms had moved from her thighs to her hips. Head height and
feet height were both exactly right; the body was a different body. The silhouette IoU against the
base frame finds it immediately:

```
silhouette against s18_base_a.png:
  s18_base_a.png           IoU 1.000  same body
  s18_e1_a.png             IoU 0.998  same body
  s18_e2_a.png             IoU 0.999  same body
  s18_e3_a.png             IoU 0.999  same body
  s18_e4_a.png             IoU 0.876  DIFFERENT BODY
  s18_s1_a.png             IoU 0.999  same body
```

## 4. The set

| cell | change | silhouette | note |
|---|---|---|---|
| `base` | — | 1.000 | the frame the others are held to |
| `e1` | lips parted | 0.998 | the smallest beat in the set |
| `e2` | a wet line from the near eye, lower lip caught on a tooth | 0.999 | heat 47 |
| `e3` | **eyes squeezed shut** (new `GAZE` slot) | 0.999 | the strongest expression of the six |
| `e4` | lip between the teeth | **0.876** | face good, arms drifted — rejected as a cell |
| `s1` | `hem_lifted` | 0.999 | state cell that still renders no state |

Six 1080×1920 RGBA sprites, one scale (1.2721), heads at 0.099, feet at 0.919, `assets --manifest
--kind sprite --lock` → **set OK**. The one open warning is the light: saturation 0.234–0.266 across
cells that move only a face.

`s18_legs`-class poses are excluded from the sprite set on purpose: the soles-to-the-lens frame plates
at a different scale (fit height 0.060), which is correct, and it belongs in a *pose* set, not an
expression set.

## 5. Numbers

```
foot detail:   19.4 (s19_b_none, band 0.50-0.85) · 19.4 (s19_c_neg) · 15.1 (s19_a_count) — best yet
halo:          0.000 on all six cutouts (was 0.138 before the global despill and the erosion)
sprite set:    1080x1920 RGBA x6, scale 1.2721, head 0.099 · feet 0.919, manifest OK
silhouette:    0.876-1.000, and the 0.876 is a real defect
attempts:      149, survival 52% (ok 78, declined 43, blocked 18, artifact 9, aborted 1)
unsure:        66 of 149 are single-sample refusals — not walls
tests:         222 OK
```

## 6. Rules this round adds

1. **A refusal that a verbatim retry survives is not a wall.** Only repeated refusals are walls;
   `attempts --unsure` keeps the difference visible.
2. **The limb count is a draw, not a phrasing.** Budget one redraw in four on sole-to-lens poses and
   check the crop, not the prompt.
3. **A canvas family has one scale**, and the plater owns it, not the caller.
4. **The head and the feet are not the body.** A silhouette IoU is the cheapest real lock, and it has
   to be run or the set ships a different girl in the same frame.
5. **A metric needs its band.** 19.4 and 1.0 are the same frame measured at two different heights.
