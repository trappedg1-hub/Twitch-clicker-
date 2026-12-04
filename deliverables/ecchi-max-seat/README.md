# Ecchi-max stream seat — Miya calibrated chair set (7 keeper plates)

Seven **full-body stream-stage chair plates** of Miya (`miya_nyash`, adult 18+) on a **solid
opaque black PU-leather gaming chair** over `#00FF00` chroma key, compiled by
`scripts/ecchi_director.py` (taxonomy **v4.1.1**) from `public/art/heroine_t1_s2.webp` under
`docs/canon-lock.md` and `docs/ecchi-direction.md`.

Open **`preview_duo.jpg`** for the latest calibrated pair (**`max_11` + `max_12`**, compiled
live from `prompts/duo/plan.json`) or **`preview_sheet.jpg`** for all seven keepers side by side.

Every plate below passed **both** gates in `audit_keepers.json`:

- **Moderation:** saved on generation (non-explicit manga/manhwa fanservice: no exposed
  nipples/genitalia, no sex acts).
- **Stage usability:** `stage_usable = true` — complete 5-spoke star base and **all five
  caster wheels inside the frame**, no side-edge clipping, **0.0% leftover chroma green**
  inside the keyed RGBA subject.

| # | Stem | Outfit & seat pose | Ecchi levers | Index / load | Margins (top / bottom px) | `torsoKind` |
|---|---|---|---|---|---|---|
| 02 | `max_02_zettai_lounge_overhead_stretch` | White ribbed crop camisole (strap slipped), black dolphin shorts, white over-knee socks, overhead stretch, legs together | zettai 4:1:2.5, skindentation, crop ride-up, midriff window, lip-bite, wink | 71.8 / 4 | 33 / 13 | `covered` |
| 03 | `max_03_cosplay_bodice_crossed_leg_pose` | Witch hat, strapless black satin bodice with violet front lacing, pleated mini skirt, black thigh-highs + heeled boots, legs crossed | corset taut-bust ripple, zettai band, skindentation, wink + lip-bite | 67.6 / 4 | 10 / 6 | `chest` |
| 06 | `max_06_qipao_slit_crossed_leg_pose` | Crimson satin sleeveless qipao, high side slit over opaque shorts, barefoot, legs crossed | side-slit thigh reveal, crossed-thigh press, forward lean collarbones, bare black-lacquered toes | 61.7 / 4 | 60 / 14 | `covered` |
| 08 | `max_08_race_queen_crossed_leg_pose` | Violet-white cropped race-queen jacket, black hotpants, single thigh-high + o-ring thigh strap, white heeled boots | zettai ratio, skindentation, shorts-hem bite, thumb at waistband, low-rise V, wink + lip-bite | **73.8** / 5 | 157 / 11 | `covered` |
| 09 | `max_09_zettai_lounge_overhead_stretch` | White ribbed crop camisole, black dolphin shorts, white ribbed over-knee socks, wrists crossed overhead, knees together + ankles crossed | **underarm hollows**, full taut-bust rib ripple, crop ride-up, midriff + navel, zettai skindentation, wink + lip-bite | **72.6** / 4 | 23 / 12 | `covered` |
| **11** | `max_11_cosplay_bodice_crossed_leg_pose` | Witch hat, strapless black satin bodice with violet criss-cross lacing, pleated mini skirt, sheer-look opaque black thigh-highs + o-ring thigh strap, heeled ankle boots | **hand hooked under thighhigh elastic band tugging it into soft thigh**, zettai 4:1:2.5, skindentation, taut laced bodice, bare shoulders, wink + lip-bite | **73.3** / 4 | 11 / 13 | `chest` |
| **12** | `max_12_athletic_stretch_overhead_stretch` | Pastel-pink off-shoulder cropped tee, high-cut black cotton shorts with o-ring thigh straps, barefoot, wrists crossed overhead + ankles crossed | **underarm stretch**, crop ride-up over full waist + glossy navel, taut ripples, shorts-hem bite, heart choker, wink + lip-bite | **72.0** / 4 | 30 / 7 | `covered` |

Indices above are frozen at render time (`ecchiIndexAtRender` in `manifest.json`); recompiling
against a newer ledger re-estimates probabilities without changing the shipped pixels.

## Files

- `<stem>.png` — raw 848×1264 chroma-key master of the exact accepted render.
- `keyed/<stem>_1024x1526.webp` — 1024×1526 RGBA WebP (quality 92, `VP8X` alpha), BFS matte
  over all chroma components (border + enclosed pockets ≥ 24 px with a pure-green seed),
  1 px erode + 0.6 px Gaussian feather, despill, premultiplied Lanczos resize.
- `previews/<stem>.png` — flattened dark-background preview.
- `preview_duo.jpg` — large side-by-side sheet of the latest calibrated duo (`11` + `12`).
- `prompts/<stem>.prompt.txt` — exact prompt text that produced keepers `02`–`09`.
- `prompts/duo/` — `plan.json` (lossless `asdict` briefs + frozen `ledger_runs_at_compile`
  snapshots + current-ledger estimates) and exact prompts for `max_11` and `max_12`. All seven
  keeper prompt SHA-256 hashes match `scripts/ecchi_runs.jsonl` byte for byte.
- `prompts/plan_v6.json` + `prompts/candidates/` — historical v6/v6b batch plan and the two
  non-keeper candidates (`max_07` racer one-piece: 0/4 full-frame on `bare_leg_cutout`; `max_10`
  backless lookback kneel: unrendered, model estimates only 25.1% stage-usable).
- `audit_keepers.json` — full pixel audits of raw and keyed plates.
- `manifest.json` — SHA-256 hashes, ledger indices, selected modules, margins, anatomy boxes,
  retouch notes.

## Before promoting into `public/art`

1. **Detail gate (`docs/asset-pipeline.md`):** keyed WebPs here are Lanczos-resized stage
   previews. Run `scripts/upscale_5k.py` (Real-ESRGAN `x4plus-anime`) so the Laplacian detail
   ratio is **≥ 1.05**; plain resize scores ≤ 1.00 and is rejected.
2. **`max_08` iris drift (older plate only):** her open (left) eye rendered teal-blue instead of
   canon lavender-violet. Hue-shift that iris toward ~`#B9A7E8` before shipping. Newer plates
   `11` and `12` already include `(never teal or cyan-blue)` in `docs/canon-lock.md` and kept
   the lavender iris without retouch.
3. **Tight margins on `03` and `12`:** `03` has 10 px headroom and 6 px bottom margin; `12` has
   7 px below the front caster. Nothing is clipped, but if a slot needs extra room for drop shadow or
   face-patch registration, place the post-5K RGBA layer at scale ~`0.94` inside the same
   1024×1526 canvas during slot assembly (do not resample the pre-upscale preview).
4. **Face patches & anchors:** head rows differ per pose (`top_margin_px` 10–157). Author
   blink/emotion patches (`patch_<slot>_blink.webp`, etc.) and `faceAnchors.ts` per slot, then
   verify `suggestedAnatomy` regions against the aligned 1024×1526 plate.

## Reproduce / extend

```bash
python3 scripts/ecchi_director.py explain --family race_queen --pose crossed_leg_pose \
  --level max --fetish legwear,hip_waist --format markdown
python3 scripts/ecchi_director.py batch --count 4 --level max --out-dir /tmp/seat_batch
PYTHONPATH=.qa-out/pylib python3 scripts/ecchi_director.py record \
  --plan /tmp/seat_batch/plan.json --slug <slug> --outcome saved --image /tmp/seat_batch/<slug>.png
PYTHONPATH=.qa-out/pylib python3 scripts/ecchi_director.py stats
```
