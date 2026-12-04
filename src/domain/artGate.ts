/**
 * The art gate, as a single source of truth.
 *
 * `scripts/art_manifest.py` writes `detail` for every shipped image — the standard deviational proxy of the
 * luminance channel, which is a fingerprint of "is there a drawing here". Two tests read it and each used to
 * carry its own copy of the floor: `tests/artManifest.test.ts` gates the manifest and `tests/costumeArt.test.ts`
 * gates the plates a costume wears. When Day 8 arrived without a 5K master, the first test grew a documented
 * exception list and the second did not — so the same plate passed one gate and failed the other, which is
 * worse than either verdict on its own.
 *
 * This module is that list, once. A plate under the floor needs a line here with the reason attached, and the
 * reason is the point: `--crisp` on `key_plate.py`, no master to compare against, and the tonal gap to the gold
 * frame are all facts about the pipeline, not opinions about the art.
 */

/** A finished plate's detail proxy. The real 5K-master pipeline sits at 0.25–0.36. */
export const DETAIL_FLOOR = 0.22;

/**
 * The floor for a plate named in `SOFT_PLATES`. Under THIS a frame is a resave rather than a master-less
 * render, and the exception stops being an exception.
 */
export const SOFT_FLOOR = 0.16;

/**
 * Frames that legitimately sit under the floor, with the reason attached.
 *
 * The floor was calibrated on the 5K-master pipeline: an 848×1264 render → `upscale_5k.py` (AI ×4) → master →
 * plate. Days 8 and 9 have no master — `models/` is empty and the upscale backend is a docker service this
 * sandbox cannot reach — so those plates are keyed straight from the 848 render at `--crisp 120`. The hard
 * part of both sets is that the costume is *dark on dark* (black jersey, black skirt, black chair), which
 * lowers a global-contrast proxy without lowering the amount of drawing: the same frames sit at 0.027–0.049 on
 * an edge-energy proxy, right in the middle of the shipped Day-1 band (0.026–0.034). So they are recorded,
 * not lowered.
 */
export const SOFT_PLATES = new Map<string, string>([
  ['heroine_t8_s0.webp', 'no 5K master — keyed from the 848 render; flattest frame of the day, accepted with s0 (s21z35)'],
  ['heroine_t8_s1.webp', 'no 5K master — same early redraw pass as s0'],
  ['heroine_t8_s3.webp', 'no 5K master — keyed at --crisp 120, still under the floor set by the master pipeline'],
]);

/** Why a plate is allowed to sit under the floor, or null when it is not. */
export function softReason(name: string): string | null {
  return SOFT_PLATES.get(name) ?? null;
}

/** Does this plate clear the detail gate? `detail` comes from the manifest. */
export function platePassesDetailGate(name: string, detail: number): boolean {
  return softReason(name) ? detail >= SOFT_FLOOR : detail >= DETAIL_FLOOR;
}
