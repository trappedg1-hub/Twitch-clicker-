# Hot assets — Miya pin-up set (5 plates)

Canon-locked pin-up illustrations of Miya (`miya_nyash`), generated against
`public/art/heroine_t1_s2.webp` (face/streamer look) and
`deliverables/test_bikini_breath_full.png` (body/render) per `docs/canon-lock.md`.

Content ceiling matches the shipped `public/art` plates (swimwear, lounge knit, athletic
wear, satin evening dress; barefoot framing and glossy skin highlights; no explicit nudity).

| # | File | Type | Size | Notes |
|---|---|---|---|---|
| 1 | `01_sunset_bikini_barefoot.png` | Scene CG | 848×1264 | Sunset beach lounger, pink side-tie bikini, crossed ankles, soles toward camera, gold anklet |
| 2 | `02_neon_room_knit_barefoot.png` | Chroma-key master | 848×1264 | Off-shoulder cream knit + grey lounge shorts, headset on neck, bare feet on solid black gaming chair |
| 2a | `02_neon_room_knit_barefoot_1024x1526.webp` | Keyed RGBA preview | 1024×1526 | Connected-component green matte + despill (clears the enclosed green pocket by the right armrest) |
| 3 | `03_midnight_pool_swimsuit.png` | Scene CG | 848×1264 | Rooftop neon pool, backless black one-piece, over-the-shoulder look, bare feet in water |
| 4 | `04_morning_stretch_barefoot.png` | Scene CG | 848×1264 | Day-4 bun variant, lavender crop top + mauve shorts, butterfly stretch, soles together in foreground |
| 5 | `05_balcony_crimson_dress.png` | Scene CG | 848×1264 | Blue-hour balcony, crimson satin sundress, holding heels, bare feet dangling from stool |

Hashes and byte sizes are recorded in `manifest.json`.

## Promotion notes (per `docs/asset-pipeline.md`)

- Scene CGs (01, 03, 04, 05) are gallery/reward illustrations, not drop-in `StreamStage` plates.
- `02` is a stage-pose candidate, but **not ready for `public/art` yet**:
  1. The generator clipped the front-most chair caster at the bottom edge — outpaint ~80 px at the bottom before keying a final plate (`tests/` reject cropped chair bases on shipped days).
  2. Run the 5K AI upscale (`scripts/upscale_5k.py --backend api|binary`) and pass the Laplacian detail gate (≥ 1.05) before copying into `public/art`.
