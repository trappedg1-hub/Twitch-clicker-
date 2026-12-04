# Stream seat assets — Miya ecchi chair set (5 plates)

All five plates are **stream-stage chair poses** of Miya (`miya_nyash`) on a solid opaque
black leather gaming chair against `#00FF00` chroma key, generated from
`public/art/heroine_t1_s2.webp` + `deliverables/test_bikini_breath_full.png` under
`docs/canon-lock.md`. Content level: swimwear / cosplay / off-shoulder & crop-top fanservice,
non-explicit.

Open `preview_sheet.jpg` to see all five keyed side by side on dark background.

| # | Stem | Outfit & seat pose | Full 5-wheel base | Suggested `torsoKind` |
|---|---|---|---|---|
| 01 | `seat_01_open_hoodie_bikini` | Grey zip hoodie unzipped off shoulders over pink string bikini, tailor-sit, bare feet, headset on | ❌ front caster clipped | `chest` |
| 02 | `seat_02_witch_cosplay_seat` | Witch hat, black satin violet-laced bodice, pleated mini skirt, black thigh-highs + heeled ankle boots, legs crossed, tipping hat brim | ✅ | `chest` |
| 03 | `seat_03_camisole_kneesocks` | White ribbed crop camisole (one strap off shoulder), black dolphin shorts, white over-knee socks, elbows on knees / chin in hands on seat edge | ✅ | `chest` |
| 04 | `seat_04_lookback_swim_shirt` | Kneeling on cushion facing backrest, looking back over shoulder; black/crimson string bikini + open white shirt slipped off back, bare soles | ❌ front caster clipped | `back` |
| 05 | `seat_05_overhead_stretch_crop` | Pink off-shoulder crop tee riding up in overhead arm stretch, black high-cut shorts, wink, bare soles crossed toward camera | ✅ | `covered` |

## Files

Each plate has two versions:

- `seat_XX_<name>.png` — raw 848×1264 chroma-key master.
- `keyed/seat_XX_<name>_1024x1526.webp` — 1024×1526 RGBA WebP, quality 92, `VP8X` alpha.
  Matte clears **all** green connected regions ≥ 40 px (not just corner flood fill), so
  enclosed green between the 5-star chair spokes, armrest frames and hair/arm gaps is
  removed too, followed by `key_plate.despill` and premultiplied Lanczos resize.

`manifest.json` records SHA-256 hashes, byte sizes, opaque bounding boxes on the 1024×1526
canvas, and starting `PoseAnatomy` regions (`torso`, `leg`, `torsoKind`) in plate coordinates
for `src/heroine/poseAnatomy.ts`.

## Before promoting into `public/art`

1. **Detail gate:** these keyed WebPs are Lanczos-resized previews. Run
   `scripts/upscale_5k.py` with Real-ESRGAN (`api` or `binary` backend) so the Laplacian
   detail ratio is ≥ 1.05 (`docs/asset-pipeline.md`). Plain resize is rejected by the gate.
2. **Chair base:** `seat_01` and `seat_04` clip the front-most caster at the bottom edge
   (opaque bbox reaches row 1526). Outpaint ~70 px of green below the base and re-key, or
   accept a column-cropped stage plate like Day 1.
3. **Face patches & anchors:** each pose has a different head row (witch hat at y≈11 on 02,
   raised arms at y≈20 on 05, head at y≈81 on 03). Blink/emotion patches
   (`patch_<slot>_blink.webp`, etc.) and `faceAnchors.ts` must be authored per slot, and the
   `suggestedAnatomy` regions verified against the final aligned plate.
