# s18 — the set, and the far leg that is still open

Two goals, one round: prove the project can produce an **asset set** (not a single frame) that holds
an identity lock, and close the far-leg problem that has been first on the open list since s17.

One of them worked. The other one produced the most useful measurement of the round, which is that
**every number this project owns is blind to a fourth leg.**

---

## 1. What a set means here

A set is one shot plus cells that change **one** thing:

| cell | the one change | result |
|---|---|---|
| `base` | — | 848×1264, green 0.94, detail 12.1, foot 7.4, heat 44, tease 75 |
| `e1` | lips parted instead of mouth open | identical frame, mouth changed |
| `e2` | a wet line from the near eye, lower lip caught on a tooth | heat 47, identity held |
| `s1` | `hem_lifted` on the high-cut suit | identity held, **delta did not render** |
| `legs` | the control: soles to the lens instead of beside the hips | see §3 |

Identity lock, measured with `assets.py --manifest --lock`:

```
file                     size       alpha   top bottom    sat   con
s18_base.png             848x1264   False 0.022  0.999  0.262 0.241
s18_e1.png               848x1264   False 0.022  0.999  0.299 0.238
s18_e2.png               848x1264   False 0.022  0.999  0.278 0.240
s18_s1.png               848x1264   False 0.022  0.999  0.281 0.240
  ! saturation spreads 0.262-0.299 — the light or the palette moved between shots
```

`top` and `bottom` are **identical to three decimals** across all four cells: head height and feet
height did not move by a pixel. That is the first time the project has produced a set where that is
true — s15's "set" was a manifest pass over three unrelated frames.

What is still off is the **saturation**: 0.262 on the base against 0.299 on `e1`, a 0.037 spread
against a 0.03 tolerance, and `e1` differs from the base only in the mouth. So the lock is tighter on
geometry than on light, and the base frame is the one that came out darker. Fix for the next set:
build the base last, or build the cells and promote the middle one.

The `--except` flag was added because the control pose (`s18_legs`) is not a cell of the set and was
being reported as identity drift — a check that fires on the one frame that was correct by design
teaches the reviewer to ignore it.

## 2. The state cell failed differently than expected

`s1` was planned as the "cloth moved" cell. The first attempt used `cloth_state="shifted"` — neckline
off the left shoulder, armhole open — and the **image filter declined it**, which puts that phrasing
on the same wall as s16_a's `pulled_low` and s17_x2's implied pantyshot. Anything at the chest is
refused no matter how mild the wording; the wall is not about how much is shown.

The retry used `hem_lifted` (hip and thigh, not chest) and **rendered** — but the frame is
indistinguishable from the base in that region. The reason is visible in the wording: on a suit cut
high over the hip, "the hem sits high over her hip, bunched across the top of her thigh" is already
true, so the model had nothing to change. A state cell has to describe a **difference from the
garment's resting state**, and for a high-cut suit the hem is not where the difference can live.

Two rules out of this:

- a state cell must name a garment part that is *not already* in that position in the base;
- a state that exists only above the chest is a wall, not a cell (`pulled_low`, `shifted`, `aside`).

## 3. The far leg: four feet, and every gate passed it

The control frame put both soles to the lens from the kneeling pose — the configuration that produced
the best foot drawing the project has (`s15_b`, foot detail 14.4). It came back with **four feet**:
two bright soles in front, and two more feet, toes down, sitting behind her hips on the seat.

The prompt carried everything the project has built against this fault:

```
POSE: ... both feet flat on the cushion in front of her hips with the soles turned up toward the
      lens, five toes on each foot ...
TWO LEGS: exactly two legs, each named once — the right thigh, knee and foot, and the left thigh,
      knee and foot, both ending at her own foot of five toes set forward on the cushion; nothing
      between them, no leg behind the chair, no foot under the seat.
COUNT: two arms, two hands, two legs, two feet of five toes, five castors, no shoes, no second pair
      of feet.
```

And the frame passed **everything**:

| gate | value |
|---|---|
| `qc` | OK — 848×1264, green 1.00, detail 9.3 |
| `keyplate` | READY — share 0.960, sd 1.5 |
| `render` | clean — sat 0.312, contrast 0.299, specular 0.6 % |
| `feet --detail` (default band) | **1.0** — the soles were mid-frame, the tool measured the seat under them |
| `limbs` | 5 skin blobs — a map, not a verdict |
| `preflight` | all gates ok |

Three findings, in order of how much they change the work:

1. **The numeric gates cannot see a limb count.** Every metric here is an average. A fourth leg adds
   pixels and slightly raises detail; nothing in the suite contradicts it. This is the first fault in
   the project that is *invisible in numbers*, and it arrived on a frame that had a guard line written
   specifically to prevent it.
2. **The fixed foot band is a broken instrument.** `feet --detail` scored the best toes of the round
   at 1.0 because the soles were at 0.5–0.8 of the frame and the tool looks at 0.72–1.0. The band is
   now an argument (`feet.detail(path, lo, hi)`) and the docstring says the number means nothing
   without the band. Measured on the band the pose actually uses: **15.8**, the best foot drawing of
   any round, better than s15_b's 14.4. The toes are fine. The count is not.
3. **The negation may be the cause.** `s15_b` — the same pose, no ledger, no guard line — drew two
   feet. `s18_legs` — the same pose with "nothing between them, no leg behind the chair, no foot under
   the seat" — drew four. This is the classic pink-elephant failure: naming the place where a foot
   must not be puts a foot in the model's attention at exactly that place. It is a hypothesis, not a
   result, and the next generation slot is owed to testing it: a **count** phrasing instead of a
   negation ("her two legs are the only legs in the frame, both of them in front of her hips, soles to
   the lens") and nothing that mentions where a foot is not.

## 4. The instruments added

- **`limbs.py`** — the tool that admits it cannot count. It crops the band where feet live, blows it
  up, and boxes the warm-coloured blobs so the eye is pointed at candidates instead of sweeping a
  1264-pixel frame. Its docstring states the limit in the sharpest form available: `s18_legs` returns
  three blobs and has four feet, so if the tool ever claims to count legs it has started lying.
- **`feet.detail(lo, hi)`** — the measurement band is now an argument, because a metric with a hidden
  framing assumption silently reports 1.0 on the best frame of the round.
- **`assets.manifest(--except)`** — a control pose can be left out of the identity lock.
- **`recipe --leg-ledger` / `set_ref`** — the ledger is a block with its contact read from
  `posekit.FEET_PLACE` (so three foot placements give three different sentences, tested), and a set
  cell cites the base frame as reference 2.

Two older faults were found and fixed on the way, both of the same shape — a silent drop:

- `brief=True` replaced the whole `FACE` line and took `face_extra` with it, so `e1` and `e2` would
  have shipped with the *same* face and been called a range. Brief mode now appends the expression beat.
- the `shifted` cloth state was 161 characters long and silently ate the ECCHI device at the
  4000-character limit, so the cell that differed in cloth also differed in the device. It is 104
  characters now and the device survives in all four cells (tested).

## 5. Numbers for the round

```
prompt budget:  base 3764 · e1 3841 · e2 3920 · s1 3971 · legs 3884   (limit 4000, device kept in all)
heat:           44 · 44 · 47 · 44 · 44
tease:          75 across the set (ecchi: the 'withheld' axis is the one it lacks)
foot detail:    7.4 · 6.3 · 7.0 · 6.8 · 15.8 (legs, measured at 0.50–0.80)
folds:          10.0 (base) · 10.4 (legs)
attempts:       143, survival 52 % (ok 74, declined 42, blocked 18, artifact 8, aborted 1)
tests:          203 OK
```

`kneel_tall` is now 19/25 — the most reliable pose in the ledger, and the one the whole set is built
on.

## 6. What this round establishes

- A set with a **measured** identity lock is producible: geometry exact to three decimals across four
  cells, one variable per cell.
- The lock is weaker on light than on geometry — saturation is the axis to watch next.
- A state cell must be a *visible* difference, still below the chest; `shifted` is a wall and
  `hem_lifted` on a high-cut suit is a no-op.
- The far leg is **not closed**, and the reason is now exact: the failure lives in the image, the
  suite is blind to it, and the guard line intended to prevent it is the prime suspect.
- The project gained an instrument that is honest about its own blindness (`limbs.py`) and lost one
  that was quietly wrong (`feet --detail` at a fixed band).
